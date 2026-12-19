from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class DocumentInfo(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_size: int
    page_count: int
    chunk_count: int
    content_hash: str
    source_url: Optional[str] = None
    embedding_model: str
    status: Literal["processing", "indexed", "failed"]
    is_active: bool = False
    uploaded_at: str


class ChunkPreview(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    section_name: Optional[str] = None
    chunk_index: int
    text: str
    token_count: Optional[int] = None


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    section_name: Optional[str] = None
    chunk_index: int
    text: str
    distance: float


class ClaimCheck(BaseModel):
    claim: str
    status: Literal["SUPPORTED", "UNSUPPORTED", "PARTIALLY_SUPPORTED"]
    reason: str
    supporting_chunk_ids: List[str] = Field(default_factory=list)


class AgentMessage(BaseModel):
    round_number: int
    agent: Literal["Answerer", "Checker", "Orchestrator"]
    role: str
    content: str
    verdict: Optional[Literal["APPROVED", "REVISE", "INSUFFICIENT_EVIDENCE"]] = None
    feedback: Optional[str] = None
    timestamp: str


class AnswererOutput(BaseModel):
    answer: str
    answerable: bool
    claims: List[str] = Field(default_factory=list)
    supporting_chunk_ids: List[str] = Field(default_factory=list)
    cited_pages: List[int] = Field(default_factory=list)


class CheckerOutput(BaseModel):
    verdict: Literal["APPROVED", "REVISE", "INSUFFICIENT_EVIDENCE"]
    claim_checks: List[ClaimCheck] = Field(default_factory=list)
    supported_claims: List[str] = Field(default_factory=list)
    unsupported_claims: List[str] = Field(default_factory=list)
    invalid_citations: List[str] = Field(default_factory=list)
    missing_conditions: List[str] = Field(default_factory=list)
    feedback: str = ""
    evidence_chunk_ids: List[str] = Field(default_factory=list)


class SourceCitation(BaseModel):
    page_number: int
    section_name: Optional[str] = None
    chunk_id: str
    excerpt: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)
    document_id: Optional[str] = None
    conversation_id: Optional[str] = None


class TimelineEvent(BaseModel):
    stage: str
    status: Literal["completed", "skipped", "failed"]
    detail: str
    timestamp: str


class AskResponse(BaseModel):
    message_id: str
    conversation_id: str
    question: str
    document_id: str
    document_name: str
    final_answer: str
    answerability_status: Literal["SUPPORTED", "PARTIALLY_SUPPORTED", "UNAVAILABLE", "ERROR"]
    verification_status: Literal["VERIFIED", "UNVERIFIED", "ABSTAINED", "ERROR"]
    retrieved_evidence: List[RetrievedChunk] = Field(default_factory=list)
    source_citations: List[SourceCitation] = Field(default_factory=list)
    agent_conversation: List[AgentMessage] = Field(default_factory=list)
    claim_checks: List[ClaimCheck] = Field(default_factory=list)
    revision_count: int = 0
    processing_duration_ms: int = 0
    timeline: List[TimelineEvent] = Field(default_factory=list)
    error: Optional[str] = None


class ConversationSummary(BaseModel):
    id: str
    title: str
    document_id: Optional[str] = None
    document_name: Optional[str] = None
    created_at: str
    updated_at: str
    message_count: int = 0


class ConversationRenameRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)


class FeedbackRequest(BaseModel):
    message_id: str
    rating: Literal["helpful", "unhelpful"]
    comment: Optional[str] = Field(default=None, max_length=500)


class SystemStatus(BaseModel):
    backend_connected: bool
    embedding_model_ready: bool
    embedding_model_name: str
    vector_db_ready: bool
    llm_configured: bool
    llm_status: str
    llm_status_message: str
    llm_model: str
    active_document: Optional[DocumentInfo] = None


class SuggestedQuestionItem(BaseModel):
    question: str
    supporting_chunk_ids: List[str] = Field(default_factory=list)
    supporting_pages: List[int] = Field(default_factory=list)
    supporting_excerpt: str = ""
    validation_status: Literal["VALIDATED"] = "VALIDATED"


class SuggestedQuestionsResponse(BaseModel):
    document_id: str
    content_hash: str
    generator_version: str
    generated_at: str
    questions: List[SuggestedQuestionItem] = Field(default_factory=list)
