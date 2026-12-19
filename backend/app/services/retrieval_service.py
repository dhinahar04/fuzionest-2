from typing import List

from app.core.config import settings
from app.models.schemas import RetrievedChunk
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorStore


class RetrievalService:
    """Semantic retrieval engine restricted to the active policy document."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
    ) -> None:
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    def retrieve(
        self,
        question: str,
        document_id: str,
        top_k: int | None = None,
    ) -> List[RetrievedChunk]:
        cleaned = question.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty.")
        if len(cleaned) > settings.MAX_QUESTION_LENGTH:
            raise ValueError(
                f"Question exceeds maximum length of {settings.MAX_QUESTION_LENGTH} characters."
            )

        k = top_k or settings.TOP_K
        query_embedding = self.embedding_service.embed_query(cleaned)
        raw_results = self.vector_store.query_document(
            query_embedding=query_embedding,
            document_id=document_id,
            top_k=k,
        )
        return [RetrievedChunk(**item) for item in raw_results]
