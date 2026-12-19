import time
from datetime import datetime, timezone
from typing import List, Optional

from app.agents.answerer import AnswererAgent
from app.agents.checker import CheckerAgent
from app.core.config import settings
from app.models.schemas import (
    AgentMessage,
    AnswererOutput,
    AskResponse,
    CheckerOutput,
    ClaimCheck,
    RetrievedChunk,
    SourceCitation,
    TimelineEvent,
)
from app.services.citation_validator import validate_citations
from app.services.llm_service import LLMServiceError
from app.services.retrieval_service import RetrievalService

UNAVAILABLE_MESSAGE = "This information is not available in the provided policy document."


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat()


def _print_agent_banner(title: str) -> None:
    print(f"\n{'=' * 72}")
    print(f"  {title}")
    print(f"{'=' * 72}")


def _print_agent_turn(agent: str, round_num: int, text: str, verdict: Optional[str] = None) -> None:
    v_str = f" | Verdict: {verdict}" if verdict else ""
    print(f"\n[{agent} | Round {round_num}{v_str}]")
    print(text)
    print("-" * 72)


class TwoAgentOrchestrator:
    """
    Coordinates the Answerer and Checker agents with a maximum of 2 revision rounds.
    """

    def __init__(
        self,
        retrieval_service: RetrievalService,
        answerer: AnswererAgent,
        checker: CheckerAgent,
        max_revision_rounds: Optional[int] = None,
    ) -> None:
        self.retrieval_service = retrieval_service
        self.answerer = answerer
        self.checker = checker
        self.max_revision_rounds = (
            max_revision_rounds
            if max_revision_rounds is not None
            else settings.MAX_REVISION_ROUNDS
        )

    def run(
        self,
        question: str,
        document_id: str,
        document_name: str,
        conversation_id: str,
        message_id: str,
    ) -> AskResponse:
        start_time = time.perf_counter()
        timeline: List[TimelineEvent] = []
        agent_conversation: List[AgentMessage] = []

        _print_agent_banner(f"VERICLAUSE AI — QUESTION: {question}")
        timeline.append(
            TimelineEvent(
                stage="Question received",
                status="completed",
                detail=f"Document: {document_name}",
                timestamp=_ts(),
            )
        )

        # 1. Retrieve evidence once
        try:
            evidence: List[RetrievedChunk] = self.retrieval_service.retrieve(
                question=question,
                document_id=document_id,
                top_k=settings.TOP_K,
            )
        except Exception as exc:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            return AskResponse(
                message_id=message_id,
                conversation_id=conversation_id,
                question=question,
                document_id=document_id,
                document_name=document_name,
                final_answer="Unable to retrieve policy evidence due to a system error.",
                answerability_status="ERROR",
                verification_status="ERROR",
                processing_duration_ms=duration_ms,
                timeline=timeline,
                error=str(exc),
            )

        timeline.append(
            TimelineEvent(
                stage="Evidence retrieved",
                status="completed",
                detail=f"Retrieved {len(evidence)} chunk(s) from {document_name}",
                timestamp=_ts(),
            )
        )

        if not evidence:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            return AskResponse(
                message_id=message_id,
                conversation_id=conversation_id,
                question=question,
                document_id=document_id,
                document_name=document_name,
                final_answer=UNAVAILABLE_MESSAGE,
                answerability_status="UNAVAILABLE",
                verification_status="ABSTAINED",
                retrieved_evidence=[],
                processing_duration_ms=duration_ms,
                timeline=timeline,
            )

        # 2. Two-agent loop (1 initial + up to max_revision_rounds revisions)
        revision_count = 0
        checker_feedback: Optional[str] = None
        previous_answer: Optional[str] = None
        last_answerer_out: Optional[AnswererOutput] = None
        last_checker_out: Optional[CheckerOutput] = None
        valid_citations: List[SourceCitation] = []

        for round_idx in range(self.max_revision_rounds + 1):
            is_revision = round_idx > 0
            if is_revision:
                revision_count = round_idx

            # Answerer turn
            try:
                answerer_out = self.answerer.generate(
                    question=question,
                    evidence=evidence,
                    checker_feedback=checker_feedback,
                    previous_answer=previous_answer,
                )
            except (LLMServiceError, Exception) as exc:
                duration_ms = int((time.perf_counter() - start_time) * 1000)
                return AskResponse(
                    message_id=message_id,
                    conversation_id=conversation_id,
                    question=question,
                    document_id=document_id,
                    document_name=document_name,
                    final_answer="The Answerer Agent encountered an error while generating a response.",
                    answerability_status="ERROR",
                    verification_status="ERROR",
                    retrieved_evidence=evidence,
                    agent_conversation=agent_conversation,
                    revision_count=revision_count,
                    processing_duration_ms=duration_ms,
                    timeline=timeline,
                    error=str(exc),
                )

            last_answerer_out = answerer_out
            role_label = "Revised Answer" if is_revision else "Initial Draft"
            _print_agent_turn("Answerer Agent", round_idx, answerer_out.answer)
            agent_conversation.append(
                AgentMessage(
                    round_number=round_idx,
                    agent="Answerer",
                    role=role_label,
                    content=answerer_out.answer,
                    timestamp=_ts(),
                )
            )
            timeline.append(
                TimelineEvent(
                    stage="Answer revised" if is_revision else "Answer generated",
                    status="completed",
                    detail=f"Round {round_idx}: {len(answerer_out.claims)} claim(s)",
                    timestamp=_ts(),
                )
            )

            # Deterministic citation check
            invalid_cites, valid_citations = validate_citations(answerer_out, evidence)

            # Checker turn
            try:
                checker_out = self.checker.verify(
                    question=question,
                    answerer_output=answerer_out,
                    evidence=evidence,
                )
            except (LLMServiceError, Exception) as exc:
                duration_ms = int((time.perf_counter() - start_time) * 1000)
                return AskResponse(
                    message_id=message_id,
                    conversation_id=conversation_id,
                    question=question,
                    document_id=document_id,
                    document_name=document_name,
                    final_answer="The Checker Agent encountered an error during verification. Unverified answers are withheld.",
                    answerability_status="ERROR",
                    verification_status="ERROR",
                    retrieved_evidence=evidence,
                    agent_conversation=agent_conversation,
                    revision_count=revision_count,
                    processing_duration_ms=duration_ms,
                    timeline=timeline,
                    error=str(exc),
                )

            last_checker_out = checker_out

            # Merge deterministic invalid citations into Checker findings
            if invalid_cites and checker_out.verdict == "APPROVED":
                checker_out.verdict = "REVISE"
                checker_out.invalid_citations.extend(invalid_cites)
                checker_out.feedback = (
                    f"{checker_out.feedback} Invalid citations detected: {'; '.join(invalid_cites)}."
                ).strip()

            # Deterministic safeguard: never approve factual answers with empty or non-SUPPORTED claims
            if checker_out.verdict == "APPROVED" and answerer_out.answerable:
                if not checker_out.claim_checks:
                    checker_out.verdict = "REVISE"
                    checker_out.feedback = (
                        "Checker returned APPROVED with empty claim checks. "
                        "Every factual claim must be individually verified."
                    )
                elif any(c.status != "SUPPORTED" for c in checker_out.claim_checks):
                    checker_out.verdict = "REVISE"
                    checker_out.feedback = (
                        f"{checker_out.feedback} All claims must be SUPPORTED before approval."
                    ).strip()

            _print_agent_turn(
                "Checker Agent",
                round_idx,
                checker_out.feedback or "Verification complete.",
                verdict=checker_out.verdict,
            )
            agent_conversation.append(
                AgentMessage(
                    round_number=round_idx,
                    agent="Checker",
                    role="Evidence Verification",
                    content=checker_out.feedback or f"Verdict: {checker_out.verdict}",
                    verdict=checker_out.verdict,
                    feedback=checker_out.feedback,
                    timestamp=_ts(),
                )
            )
            timeline.append(
                TimelineEvent(
                    stage="Verification completed",
                    status="completed",
                    detail=f"Round {round_idx}: {checker_out.verdict}",
                    timestamp=_ts(),
                )
            )

            if checker_out.verdict == "APPROVED":
                duration_ms = int((time.perf_counter() - start_time) * 1000)
                has_partial = any(
                    c.status == "PARTIALLY_SUPPORTED" for c in checker_out.claim_checks
                )
                ans_status = (
                    "UNAVAILABLE"
                    if not answerer_out.answerable
                    else ("PARTIALLY_SUPPORTED" if has_partial else "SUPPORTED")
                )
                ver_status = "ABSTAINED" if not answerer_out.answerable else "VERIFIED"
                timeline.append(
                    TimelineEvent(
                        stage="Final response ready",
                        status="completed",
                        detail=f"Status: {ver_status}",
                        timestamp=_ts(),
                    )
                )
                return AskResponse(
                    message_id=message_id,
                    conversation_id=conversation_id,
                    question=question,
                    document_id=document_id,
                    document_name=document_name,
                    final_answer=answerer_out.answer,
                    answerability_status=ans_status,
                    verification_status=ver_status,
                    retrieved_evidence=evidence,
                    source_citations=valid_citations,
                    agent_conversation=agent_conversation,
                    claim_checks=checker_out.claim_checks,
                    revision_count=revision_count,
                    processing_duration_ms=duration_ms,
                    timeline=timeline,
                )

            if checker_out.verdict == "INSUFFICIENT_EVIDENCE":
                duration_ms = int((time.perf_counter() - start_time) * 1000)
                timeline.append(
                    TimelineEvent(
                        stage="Final response ready",
                        status="completed",
                        detail="Abstained due to insufficient evidence",
                        timestamp=_ts(),
                    )
                )
                return AskResponse(
                    message_id=message_id,
                    conversation_id=conversation_id,
                    question=question,
                    document_id=document_id,
                    document_name=document_name,
                    final_answer=UNAVAILABLE_MESSAGE,
                    answerability_status="UNAVAILABLE",
                    verification_status="ABSTAINED",
                    retrieved_evidence=evidence,
                    source_citations=[],
                    agent_conversation=agent_conversation,
                    claim_checks=checker_out.claim_checks,
                    revision_count=revision_count,
                    processing_duration_ms=duration_ms,
                    timeline=timeline,
                )

            # Verdict is REVISE
            if round_idx < self.max_revision_rounds:
                timeline.append(
                    TimelineEvent(
                        stage="Revision requested",
                        status="completed",
                        detail=checker_out.feedback or "Unsupported claims detected",
                        timestamp=_ts(),
                    )
                )
                checker_feedback = checker_out.feedback
                previous_answer = answerer_out.answer

        # Exhausted maximum revision rounds without approval
        duration_ms = int((time.perf_counter() - start_time) * 1000)
        timeline.append(
            TimelineEvent(
                stage="Final response ready",
                status="completed",
                detail="Max revision rounds reached without full verification",
                timestamp=_ts(),
            )
        )
        safe_fallback = (
            "The available policy evidence is insufficient to provide a fully verified answer "
            "after maximum revision rounds. Please inspect the retrieved evidence chunks directly."
        )
        return AskResponse(
            message_id=message_id,
            conversation_id=conversation_id,
            question=question,
            document_id=document_id,
            document_name=document_name,
            final_answer=safe_fallback,
            answerability_status="PARTIALLY_SUPPORTED",
            verification_status="UNVERIFIED",
            retrieved_evidence=evidence,
            source_citations=valid_citations,
            agent_conversation=agent_conversation,
            claim_checks=last_checker_out.claim_checks if last_checker_out else [],
            revision_count=revision_count,
            processing_duration_ms=duration_ms,
            timeline=timeline,
        )
