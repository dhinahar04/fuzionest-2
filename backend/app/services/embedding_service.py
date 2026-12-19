from typing import Any, List, Optional

from sentence_transformers import SentenceTransformer

from app.core.config import settings


class EmbeddingService:
    """Singleton-style wrapper around sentence-transformers/all-MiniLM-L6-v2."""

    def __init__(self, model_name: Optional[str] = None) -> None:
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._model: Optional[SentenceTransformer] = None

    def load_model(self) -> SentenceTransformer:
        if self._model is None:
            # CPU-compatible by default so it runs reliably on macOS without NVIDIA GPU
            self._model = SentenceTransformer(self.model_name, device="cpu")
        return self._model

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def tokenizer(self) -> Any:
        return self.load_model().tokenizer

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        model = self.load_model()
        embeddings = model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        return self.embed_texts([query])[0]
