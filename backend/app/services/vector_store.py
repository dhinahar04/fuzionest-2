from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings
from app.services.chunker import TextChunk


class VectorStore:
    """Persistent ChromaDB vector store for policy document chunks."""

    COLLECTION_NAME = "vericlause_policies"

    def __init__(self, persist_dir: Optional[str] = None) -> None:
        self.persist_dir = persist_dir or settings.CHROMA_DB_PATH
        Path(self.persist_dir).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=self.persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        chunks: List[TextChunk],
        embeddings: List[List[float]],
        content_hash: str,
    ) -> None:
        if not chunks:
            return
        ids = [c.chunk_id for c in chunks]
        documents = [c.text for c in chunks]
        metadatas = [
            {
                "document_id": c.document_id,
                "document_name": c.document_name,
                "page_number": c.page_number,
                "section_name": c.section_name or "",
                "chunk_index": c.chunk_index,
                "token_count": c.token_count,
                "content_hash": content_hash,
            }
            for c in chunks
        ]
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def query_document(
        self,
        query_embedding: List[float],
        document_id: str,
        top_k: int = 3,
    ) -> List[Dict[str, Any]]:
        count_res = self.collection.get(where={"document_id": document_id}, include=[])
        available_count = len(count_res.get("ids", []))
        if available_count == 0:
            return []

        n_results = min(top_k, available_count)
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where={"document_id": document_id},
            include=["documents", "metadatas", "distances"],
        )

        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        items: List[Dict[str, Any]] = []
        for cid, text, meta, dist in zip(ids, docs, metas, dists):
            items.append(
                {
                    "chunk_id": cid,
                    "document_id": meta.get("document_id", document_id),
                    "document_name": meta.get("document_name", ""),
                    "page_number": int(meta.get("page_number", 1)),
                    "section_name": meta.get("section_name") or None,
                    "chunk_index": int(meta.get("chunk_index", 0)),
                    "text": text,
                    "distance": round(float(dist), 4),
                }
            )
        return items

    def get_document_chunks(self, document_id: str) -> List[Dict[str, Any]]:
        res = self.collection.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"],
        )
        ids = res.get("ids", [])
        docs = res.get("documents", [])
        metas = res.get("metadatas", [])
        items: List[Dict[str, Any]] = []
        for cid, text, meta in zip(ids, docs, metas):
            items.append(
                {
                    "chunk_id": cid,
                    "document_id": meta.get("document_id", document_id),
                    "document_name": meta.get("document_name", ""),
                    "page_number": int(meta.get("page_number", 1)),
                    "section_name": meta.get("section_name") or None,
                    "chunk_index": int(meta.get("chunk_index", 0)),
                    "token_count": int(meta.get("token_count", 0)),
                    "text": text,
                }
            )
        items.sort(key=lambda x: x["chunk_index"])
        return items

    def delete_document_chunks(self, document_id: str) -> None:
        self.collection.delete(where={"document_id": document_id})
