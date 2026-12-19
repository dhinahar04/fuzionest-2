import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from app.core.config import settings


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or settings.SQLITE_DB_PATH
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    @contextmanager
    def get_conn(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        with self.get_conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    original_filename TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    page_count INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    content_hash TEXT NOT NULL UNIQUE,
                    source_url TEXT,
                    embedding_model TEXT NOT NULL,
                    status TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 0,
                    uploaded_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    document_id TEXT,
                    document_name TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    final_answer TEXT NOT NULL,
                    answerability_status TEXT NOT NULL,
                    verification_status TEXT NOT NULL,
                    revision_count INTEGER NOT NULL DEFAULT 0,
                    processing_duration_ms INTEGER NOT NULL DEFAULT 0,
                    retrieved_evidence_json TEXT NOT NULL,
                    source_citations_json TEXT NOT NULL,
                    agent_conversation_json TEXT NOT NULL,
                    claim_checks_json TEXT NOT NULL,
                    timeline_json TEXT NOT NULL,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id TEXT NOT NULL,
                    rating TEXT NOT NULL,
                    comment TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS suggested_questions (
                    document_id TEXT PRIMARY KEY,
                    content_hash TEXT NOT NULL,
                    generator_version TEXT NOT NULL,
                    questions_json TEXT NOT NULL,
                    generated_at TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
                );
                """
            )

    # --- Document operations ---
    def insert_document(self, doc: Dict[str, Any]) -> None:
        with self.get_conn() as conn:
            if doc.get("is_active"):
                conn.execute("UPDATE documents SET is_active = 0")
            conn.execute(
                """
                INSERT INTO documents (
                    id, filename, original_filename, file_size, page_count,
                    chunk_count, content_hash, source_url, embedding_model,
                    status, is_active, uploaded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc["id"],
                    doc["filename"],
                    doc["original_filename"],
                    doc["file_size"],
                    doc["page_count"],
                    doc["chunk_count"],
                    doc["content_hash"],
                    doc.get("source_url"),
                    doc["embedding_model"],
                    doc["status"],
                    1 if doc.get("is_active") else 0,
                    doc["uploaded_at"],
                ),
            )

    def get_document_by_hash(self, content_hash: str) -> Optional[Dict[str, Any]]:
        with self.get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE content_hash = ?", (content_hash,)
            ).fetchone()
            return self._row_to_doc(row) if row else None

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        with self.get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
            return self._row_to_doc(row) if row else None

    def get_active_document(self) -> Optional[Dict[str, Any]]:
        with self.get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE is_active = 1 LIMIT 1"
            ).fetchone()
            return self._row_to_doc(row) if row else None

    def list_documents(self) -> List[Dict[str, Any]]:
        with self.get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM documents ORDER BY uploaded_at DESC"
            ).fetchall()
            return [self._row_to_doc(r) for r in rows]

    def set_active_document(self, document_id: str) -> bool:
        with self.get_conn() as conn:
            exists = conn.execute(
                "SELECT id FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
            if not exists:
                return False
            conn.execute("UPDATE documents SET is_active = 0")
            conn.execute(
                "UPDATE documents SET is_active = 1 WHERE id = ?", (document_id,)
            )
            return True

    def update_document_chunks(self, document_id: str, chunk_count: int, status: str) -> None:
        with self.get_conn() as conn:
            conn.execute(
                "UPDATE documents SET chunk_count = ?, status = ? WHERE id = ?",
                (chunk_count, status, document_id),
            )

    def delete_document(self, document_id: str) -> bool:
        with self.get_conn() as conn:
            cur = conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
            return cur.rowcount > 0

    @staticmethod
    def _row_to_doc(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["is_active"] = bool(d["is_active"])
        return d

    # --- Conversation & Message operations ---
    def create_conversation(
        self, conv_id: str, title: str, document_id: Optional[str], document_name: Optional[str]
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        with self.get_conn() as conn:
            conn.execute(
                """
                INSERT INTO conversations (id, title, document_id, document_name, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (conv_id, title, document_id, document_name, now, now),
            )
        return {
            "id": conv_id,
            "title": title,
            "document_id": document_id,
            "document_name": document_name,
            "created_at": now,
            "updated_at": now,
            "message_count": 0,
        }

    def get_conversation(self, conv_id: str) -> Optional[Dict[str, Any]]:
        with self.get_conn() as conn:
            row = conn.execute(
                """
                SELECT c.*, COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                WHERE c.id = ?
                GROUP BY c.id
                """,
                (conv_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_conversations(self, search: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.get_conn() as conn:
            if search:
                pattern = f"%{search}%"
                rows = conn.execute(
                    """
                    SELECT c.*, COUNT(m.id) AS message_count
                    FROM conversations c
                    LEFT JOIN messages m ON m.conversation_id = c.id
                    WHERE c.title LIKE ? OR m.question LIKE ? OR m.final_answer LIKE ?
                    GROUP BY c.id
                    ORDER BY c.updated_at DESC
                    """,
                    (pattern, pattern, pattern),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT c.*, COUNT(m.id) AS message_count
                    FROM conversations c
                    LEFT JOIN messages m ON m.conversation_id = c.id
                    GROUP BY c.id
                    ORDER BY c.updated_at DESC
                    """
                ).fetchall()
            return [dict(r) for r in rows]

    def rename_conversation(self, conv_id: str, title: str) -> bool:
        now = utc_now_iso()
        with self.get_conn() as conn:
            cur = conn.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, now, conv_id),
            )
            return cur.rowcount > 0

    def delete_conversation(self, conv_id: str) -> bool:
        with self.get_conn() as conn:
            cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
            return cur.rowcount > 0

    def save_message(self, msg: Dict[str, Any]) -> None:
        now = utc_now_iso()
        with self.get_conn() as conn:
            conn.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, document_id, question, final_answer,
                    answerability_status, verification_status, revision_count,
                    processing_duration_ms, retrieved_evidence_json,
                    source_citations_json, agent_conversation_json,
                    claim_checks_json, timeline_json, error, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    msg["message_id"],
                    msg["conversation_id"],
                    msg["document_id"],
                    msg["question"],
                    msg["final_answer"],
                    msg["answerability_status"],
                    msg["verification_status"],
                    msg["revision_count"],
                    msg["processing_duration_ms"],
                    json.dumps(msg["retrieved_evidence"]),
                    json.dumps(msg["source_citations"]),
                    json.dumps(msg["agent_conversation"]),
                    json.dumps(msg["claim_checks"]),
                    json.dumps(msg["timeline"]),
                    msg.get("error"),
                    now,
                ),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, msg["conversation_id"]),
            )

    def get_conversation_messages(self, conv_id: str) -> List[Dict[str, Any]]:
        with self.get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
                (conv_id,),
            ).fetchall()
            return [self._row_to_message(r) for r in rows]

    def get_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        with self.get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM messages WHERE id = ?", (message_id,)
            ).fetchone()
            return self._row_to_message(row) if row else None

    @staticmethod
    def _row_to_message(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        return {
            "message_id": d["id"],
            "conversation_id": d["conversation_id"],
            "document_id": d["document_id"],
            "question": d["question"],
            "final_answer": d["final_answer"],
            "answerability_status": d["answerability_status"],
            "verification_status": d["verification_status"],
            "revision_count": d["revision_count"],
            "processing_duration_ms": d["processing_duration_ms"],
            "retrieved_evidence": json.loads(d["retrieved_evidence_json"]),
            "source_citations": json.loads(d["source_citations_json"]),
            "agent_conversation": json.loads(d["agent_conversation_json"]),
            "claim_checks": json.loads(d["claim_checks_json"]),
            "timeline": json.loads(d["timeline_json"]),
            "error": d["error"],
            "created_at": d["created_at"],
        }

    def save_feedback(self, message_id: str, rating: str, comment: Optional[str] = None) -> None:
        with self.get_conn() as conn:
            conn.execute(
                "INSERT INTO feedback (message_id, rating, comment, created_at) VALUES (?, ?, ?, ?)",
                (message_id, rating, comment, utc_now_iso()),
            )

    def get_suggested_questions(
        self, document_id: str, content_hash: str, generator_version: str
    ) -> Optional[Dict[str, Any]]:
        with self.get_conn() as conn:
            row = conn.execute(
                """
                SELECT * FROM suggested_questions
                WHERE document_id = ? AND content_hash = ? AND generator_version = ?
                """,
                (document_id, content_hash, generator_version),
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            return {
                "document_id": d["document_id"],
                "content_hash": d["content_hash"],
                "generator_version": d["generator_version"],
                "generated_at": d["generated_at"],
                "questions": json.loads(d["questions_json"]),
            }

    def save_suggested_questions(
        self,
        document_id: str,
        content_hash: str,
        generator_version: str,
        questions: List[Dict[str, Any]],
        generated_at: str,
    ) -> None:
        with self.get_conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO suggested_questions
                (document_id, content_hash, generator_version, questions_json, generated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    document_id,
                    content_hash,
                    generator_version,
                    json.dumps(questions),
                    generated_at,
                ),
            )

    def delete_suggested_questions(self, document_id: str) -> None:
        with self.get_conn() as conn:
            conn.execute("DELETE FROM suggested_questions WHERE document_id = ?", (document_id,))
