import fitz
import pytest

from app.agents.answerer import AnswererAgent
from app.agents.checker import CheckerAgent
from app.agents.orchestrator import TwoAgentOrchestrator, UNAVAILABLE_MESSAGE
from app.models.schemas import RetrievedChunk
from app.services.chunker import chunk_pages
from app.services.llm_service import LLMServiceError
from app.services.pdf_processor import PDFValidationError, extract_and_validate_pdf


def _make_pdf_bytes(pages_text: list[str]) -> bytes:
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


class DummyTokenizer:
    model_max_length = 256

    def encode(self, text: str, add_special_tokens: bool = False) -> list[int]:
        return list(range(len(text.split())))


class MockLLMService:
    def __init__(self, responses: list[dict]):
        self.responses = list(responses)
        self.calls = 0

    def generate_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> dict:
        if self.calls >= len(self.responses):
            raise LLMServiceError("No more mock responses")
        item = self.responses[self.calls]
        self.calls += 1
        if isinstance(item, Exception):
            raise item
        return item


class MockRetrievalService:
    def __init__(self, chunks: list[RetrievedChunk]):
        self.chunks = chunks

    def retrieve(self, question: str, document_id: str, top_k: int = 3) -> list[RetrievedChunk]:
        return [c for c in self.chunks if c.document_id == document_id][:top_k]


def test_pdf_validation_valid_and_invalid():
    valid_bytes = _make_pdf_bytes([
        "1. Annual Leave\nFull-time employees receive 20 days of paid annual leave per year.",
        "2. Sick Leave\nEmployees are entitled to 10 days of paid sick leave annually.",
        "3. Approval\nAll leave requests must be submitted in the HR portal 5 days in advance.",
    ])
    processed = extract_and_validate_pdf(valid_bytes, min_pages=3, max_pages=5)
    assert processed.page_count == 3
    assert len(processed.pages) == 3
    assert processed.pages[0].page_number == 1

    with pytest.raises(PDFValidationError):
        extract_and_validate_pdf(b"not a pdf")

    two_page_bytes = _make_pdf_bytes(["Page one text enough chars.", "Page two text enough chars."])
    with pytest.raises(PDFValidationError):
        extract_and_validate_pdf(two_page_bytes, min_pages=3, max_pages=5)

    empty_bytes = _make_pdf_bytes(["", "", ""])
    with pytest.raises(PDFValidationError):
        extract_and_validate_pdf(empty_bytes, min_pages=3, max_pages=5)


def test_chunker_respects_page_boundaries_and_limits():
    valid_bytes = _make_pdf_bytes([
        "1. Purpose\n" + " ".join(["Policy sentence number one."] * 20),
        "2. Scope\n" + " ".join(["Policy sentence number two."] * 20),
        "3. Leave\n" + " ".join(["Policy sentence number three."] * 20),
    ])
    processed = extract_and_validate_pdf(valid_bytes)
    chunks = chunk_pages(
        pages=processed.pages,
        document_id="doc_test",
        document_name="policy.pdf",
        tokenizer=DummyTokenizer(),
        chunk_size=40,
        chunk_overlap=10,
    )
    assert len(chunks) >= 3
    assert all(c.token_count <= 40 for c in chunks)
    assert all(c.page_number in (1, 2, 3) for c in chunks)


def _sample_chunks() -> list[RetrievedChunk]:
    return [
        RetrievedChunk(
            chunk_id="doc_1_p1_c0",
            document_id="doc_1",
            document_name="leave.pdf",
            page_number=1,
            section_name="1. Annual Leave",
            chunk_index=0,
            text="Full-time employees receive 20 days of paid annual leave per calendar year.",
            distance=0.12,
        ),
        RetrievedChunk(
            chunk_id="doc_1_p2_c1",
            document_id="doc_1",
            document_name="leave.pdf",
            page_number=2,
            section_name="2. Sick Leave",
            chunk_index=1,
            text="Employees are entitled to 10 days of paid sick leave with a medical certificate after 2 consecutive days.",
            distance=0.25,
        ),
        RetrievedChunk(
            chunk_id="doc_1_p3_c2",
            document_id="doc_1",
            document_name="leave.pdf",
            page_number=3,
            section_name="3. Approval",
            chunk_index=2,
            text="Leave requests require manager approval at least 5 working days in advance.",
            distance=0.31,
        ),
    ]


def test_orchestrator_approved_round_zero():
    chunks = _sample_chunks()
    mock_llm = MockLLMService([
        {
            "answer": "Full-time employees receive 20 days of paid annual leave per calendar year (Page 1).",
            "answerable": True,
            "claims": ["Full-time employees receive 20 days of paid annual leave per calendar year (Page 1)."],
            "supporting_chunk_ids": ["doc_1_p1_c0"],
            "cited_pages": [1],
        },
        {
            "verdict": "APPROVED",
            "claim_checks": [
                {
                    "claim": "Full-time employees receive 20 days of paid annual leave per calendar year.",
                    "status": "SUPPORTED",
                    "reason": "Matches Page 1 chunk.",
                    "supporting_chunk_ids": ["doc_1_p1_c0"],
                }
            ],
            "supported_claims": ["Full-time employees receive 20 days of paid annual leave per calendar year."],
            "unsupported_claims": [],
            "invalid_citations": [],
            "missing_conditions": [],
            "feedback": "All claims verified.",
            "evidence_chunk_ids": ["doc_1_p1_c0"],
        },
    ])
    orch = TwoAgentOrchestrator(
        retrieval_service=MockRetrievalService(chunks),
        answerer=AnswererAgent(mock_llm),
        checker=CheckerAgent(mock_llm),
        max_revision_rounds=2,
    )
    res = orch.run("How many annual leave days?", "doc_1", "leave.pdf", "conv_1", "msg_1")
    assert res.verification_status == "VERIFIED"
    assert res.revision_count == 0
    assert len(res.source_citations) == 1


def test_orchestrator_revision_and_approval():
    chunks = _sample_chunks()
    mock_llm = MockLLMService([
        # Round 0 Answerer (wrong number 25)
        {
            "answer": "Employees receive 25 days of annual leave (Page 1).",
            "answerable": True,
            "claims": ["Employees receive 25 days of annual leave (Page 1)."],
            "supporting_chunk_ids": ["doc_1_p1_c0"],
            "cited_pages": [1],
        },
        # Round 0 Checker (REVISE)
        {
            "verdict": "REVISE",
            "claim_checks": [
                {
                    "claim": "Employees receive 25 days of annual leave.",
                    "status": "UNSUPPORTED",
                    "reason": "Page 1 states 20 days, not 25.",
                    "supporting_chunk_ids": ["doc_1_p1_c0"],
                }
            ],
            "supported_claims": [],
            "unsupported_claims": ["Employees receive 25 days of annual leave."],
            "invalid_citations": [],
            "missing_conditions": [],
            "feedback": "Correct 25 days to 20 days per Page 1.",
            "evidence_chunk_ids": ["doc_1_p1_c0"],
        },
        # Round 1 Answerer (revised)
        {
            "answer": "Full-time employees receive 20 days of paid annual leave (Page 1).",
            "answerable": True,
            "claims": ["Full-time employees receive 20 days of paid annual leave (Page 1)."],
            "supporting_chunk_ids": ["doc_1_p1_c0"],
            "cited_pages": [1],
        },
        # Round 1 Checker (APPROVED)
        {
            "verdict": "APPROVED",
            "claim_checks": [
                {
                    "claim": "Full-time employees receive 20 days of paid annual leave.",
                    "status": "SUPPORTED",
                    "reason": "Supported by Page 1.",
                    "supporting_chunk_ids": ["doc_1_p1_c0"],
                }
            ],
            "supported_claims": ["Full-time employees receive 20 days of paid annual leave."],
            "unsupported_claims": [],
            "invalid_citations": [],
            "missing_conditions": [],
            "feedback": "Verified.",
            "evidence_chunk_ids": ["doc_1_p1_c0"],
        },
    ])
    orch = TwoAgentOrchestrator(
        retrieval_service=MockRetrievalService(chunks),
        answerer=AnswererAgent(mock_llm),
        checker=CheckerAgent(mock_llm),
        max_revision_rounds=2,
    )
    res = orch.run("How many annual leave days?", "doc_1", "leave.pdf", "conv_1", "msg_2")
    assert res.verification_status == "VERIFIED"
    assert res.revision_count == 1
    assert "20 days" in res.final_answer


def test_orchestrator_insufficient_evidence_abstains():
    chunks = _sample_chunks()
    mock_llm = MockLLMService([
        {
            "answer": UNAVAILABLE_MESSAGE,
            "answerable": False,
            "claims": [],
            "supporting_chunk_ids": [],
            "cited_pages": [],
        },
        {
            "verdict": "INSUFFICIENT_EVIDENCE",
            "claim_checks": [],
            "supported_claims": [],
            "unsupported_claims": [],
            "invalid_citations": [],
            "missing_conditions": [],
            "feedback": "Topic not covered in policy.",
            "evidence_chunk_ids": [],
        },
    ])
    orch = TwoAgentOrchestrator(
        retrieval_service=MockRetrievalService(chunks),
        answerer=AnswererAgent(mock_llm),
        checker=CheckerAgent(mock_llm),
        max_revision_rounds=2,
    )
    res = orch.run("Are crypto bonuses provided?", "doc_1", "leave.pdf", "conv_1", "msg_3")
    assert res.verification_status == "ABSTAINED"
    assert res.answerability_status == "UNAVAILABLE"
    assert res.final_answer == UNAVAILABLE_MESSAGE


def test_orchestrator_checker_api_failure():
    chunks = _sample_chunks()
    mock_llm = MockLLMService([
        {
            "answer": "Employees receive 20 days of annual leave (Page 1).",
            "answerable": True,
            "claims": ["Employees receive 20 days of annual leave (Page 1)."],
            "supporting_chunk_ids": ["doc_1_p1_c0"],
            "cited_pages": [1],
        },
        LLMServiceError("Groq API timeout"),
    ])
    orch = TwoAgentOrchestrator(
        retrieval_service=MockRetrievalService(chunks),
        answerer=AnswererAgent(mock_llm),
        checker=CheckerAgent(mock_llm),
        max_revision_rounds=2,
    )
    res = orch.run("How many annual leave days?", "doc_1", "leave.pdf", "conv_1", "msg_4")
    assert res.verification_status == "ERROR"
    assert res.answerability_status == "ERROR"
    assert "Groq API timeout" in (res.error or "")


def test_checker_approved_with_empty_claims_is_rejected():
    """Checker returning APPROVED with empty claim_checks on a factual answer must trigger REVISE."""
    from unittest.mock import MagicMock
    from app.agents.orchestrator import TwoAgentOrchestrator
    from app.models.schemas import AnswererOutput, CheckerOutput, RetrievedChunk

    chunk = RetrievedChunk(
        chunk_id="c1",
        document_id="doc1",
        document_name="policy.pdf",
        page_number=1,
        section_name="Leave",
        text="Full-time staff earn 18 hours per month.",
        chunk_index=0,
        distance=0.1,
        similarity_score=0.9,
    )
    retrieval = MagicMock()
    retrieval.retrieve.return_value = [chunk]

    answerer = MagicMock()
    answerer.generate.return_value = AnswererOutput(
        answer="Full-time staff earn 18 hours per month (Page 1).",
        answerable=True,
        claims=["Full-time staff earn 18 hours per month (Page 1)."],
        supporting_chunk_ids=["c1"],
        cited_pages=[1],
    )

    checker = MagicMock()
    checker.verify.return_value = CheckerOutput(
        verdict="APPROVED",
        claim_checks=[],
        feedback="Looks good.",
    )

    orch = TwoAgentOrchestrator(
        retrieval_service=retrieval,
        answerer=answerer,
        checker=checker,
        max_revision_rounds=1,
    )
    res = orch.run(
        question="How many hours?",
        document_id="doc1",
        document_name="policy.pdf",
        conversation_id="conv1",
        message_id="msg1",
    )
    assert res.verification_status != "VERIFIED"
    assert answerer.generate.call_count == 2
