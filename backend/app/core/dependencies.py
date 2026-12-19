from functools import lru_cache

from app.agents.answerer import AnswererAgent
from app.agents.checker import CheckerAgent
from app.agents.orchestrator import TwoAgentOrchestrator
from app.core.config import settings
from app.database.db import Database
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService
from app.services.question_generator import QuestionGeneratorService
from app.services.retrieval_service import RetrievalService
from app.services.vector_store import VectorStore


@lru_cache(maxsize=1)
def get_db() -> Database:
    settings.ensure_directories()
    return Database(settings.SQLITE_DB_PATH)


@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService(settings.EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def get_vector_store() -> VectorStore:
    settings.ensure_directories()
    return VectorStore(settings.CHROMA_DB_PATH)


@lru_cache(maxsize=1)
def get_llm_service() -> LLMService:
    return LLMService(api_key=settings.GROQ_API_KEY, model=settings.GROQ_MODEL)


def get_retrieval_service() -> RetrievalService:
    return RetrievalService(
        embedding_service=get_embedding_service(),
        vector_store=get_vector_store(),
    )


def get_orchestrator() -> TwoAgentOrchestrator:
    llm = get_llm_service()
    return TwoAgentOrchestrator(
        retrieval_service=get_retrieval_service(),
        answerer=AnswererAgent(llm),
        checker=CheckerAgent(llm),
        max_revision_rounds=settings.MAX_REVISION_ROUNDS,
    )


def get_question_generator() -> QuestionGeneratorService:
    return QuestionGeneratorService(
        llm_service=get_llm_service(),
        vector_store=get_vector_store(),
        retrieval_service=get_retrieval_service(),
    )
