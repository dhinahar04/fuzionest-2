import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app.core.config import settings
from app.core.dependencies import (
    get_db,
    get_embedding_service,
    get_llm_service,
    get_orchestrator,
    get_question_generator,
    get_vector_store,
)
from app.database.db import utc_now_iso
from app.models.schemas import (
    AskRequest,
    AskResponse,
    ChunkPreview,
    ConversationRenameRequest,
    ConversationSummary,
    DocumentInfo,
    FeedbackRequest,
    SuggestedQuestionsResponse,
    SystemStatus,
)
from app.services.question_generator import GENERATOR_VERSION
from app.services.chunker import chunk_pages
from app.services.pdf_processor import (
    PDFValidationError,
    extract_and_validate_pdf,
    sanitize_filename,
)

router = APIRouter()


@router.get("/health")
def health_check() -> dict:
    return {"status": "ok", "service": "VeriClause AI"}


@router.get("/status", response_model=SystemStatus)
def system_status(force: bool = Query(default=False)) -> SystemStatus:
    db = get_db()
    emb = get_embedding_service()
    vs = get_vector_store()
    llm = get_llm_service()
    active_doc = db.get_active_document()

    vector_ready = False
    try:
        vs.collection.count()
        vector_ready = True
    except Exception:
        vector_ready = False

    llm_status, llm_status_message = llm.check_health(force=force)

    return SystemStatus(
        backend_connected=True,
        embedding_model_ready=emb.is_loaded,
        embedding_model_name=emb.model_name,
        vector_db_ready=vector_ready,
        llm_configured=llm_status == "connected",
        llm_status=llm_status,
        llm_status_message=llm_status_message,
        llm_model=llm.model,
        active_document=DocumentInfo(**active_doc) if active_doc else None,
    )


@router.post("/documents/upload", response_model=DocumentInfo)
async def upload_document(
    file: UploadFile = File(...),
    source_url: Optional[str] = Form(default=None),
) -> DocumentInfo:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_bytes = await file.read()
    try:
        processed = extract_and_validate_pdf(file_bytes)
    except PDFValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    db = get_db()
    existing = db.get_document_by_hash(processed.content_hash)
    if existing:
        db.set_active_document(existing["id"])
        existing["is_active"] = True
        return DocumentInfo(**existing)

    doc_id = f"doc_{uuid.uuid4().hex[:12]}"
    safe_name = sanitize_filename(file.filename)
    stored_filename = f"{doc_id}_{safe_name}"
    upload_path = Path(settings.UPLOAD_DIR) / stored_filename
    upload_path.parent.mkdir(parents=True, exist_ok=True)
    upload_path.write_bytes(file_bytes)

    emb = get_embedding_service()
    vs = get_vector_store()

    chunks = chunk_pages(
        pages=processed.pages,
        document_id=doc_id,
        document_name=safe_name,
        tokenizer=emb.tokenizer,
    )
    if not chunks:
        upload_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="No text chunks could be created from the PDF.")

    embeddings = emb.embed_texts([c.text for c in chunks])
    vs.add_chunks(chunks, embeddings, processed.content_hash)

    doc_record = {
        "id": doc_id,
        "filename": stored_filename,
        "original_filename": safe_name,
        "file_size": len(file_bytes),
        "page_count": processed.page_count,
        "chunk_count": len(chunks),
        "content_hash": processed.content_hash,
        "source_url": source_url.strip() if source_url else None,
        "embedding_model": emb.model_name,
        "status": "indexed",
        "is_active": True,
        "uploaded_at": utc_now_iso(),
    }
    db.insert_document(doc_record)
    return DocumentInfo(**doc_record)


@router.get("/documents", response_model=List[DocumentInfo])
def list_documents() -> List[DocumentInfo]:
    db = get_db()
    return [DocumentInfo(**d) for d in db.list_documents()]


@router.get("/documents/{document_id}", response_model=DocumentInfo)
def get_document(document_id: str) -> DocumentInfo:
    db = get_db()
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return DocumentInfo(**doc)


@router.post("/documents/{document_id}/activate", response_model=DocumentInfo)
def activate_document(document_id: str) -> DocumentInfo:
    db = get_db()
    if not db.set_active_document(document_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    doc = db.get_document(document_id)
    return DocumentInfo(**doc)


@router.get("/documents/{document_id}/preview")
def preview_document(document_id: str) -> FileResponse:
    db = get_db()
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    file_path = (Path(settings.UPLOAD_DIR) / doc["filename"]).resolve()
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    if not str(file_path).startswith(str(upload_root)) or not file_path.exists():
        raise HTTPException(status_code=404, detail="PDF file not found on disk.")
    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=doc["original_filename"],
    )


@router.get("/documents/{document_id}/chunks", response_model=List[ChunkPreview])
def get_document_chunks(document_id: str) -> List[ChunkPreview]:
    db = get_db()
    if not db.get_document(document_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    vs = get_vector_store()
    return [ChunkPreview(**c) for c in vs.get_document_chunks(document_id)]


@router.post("/documents/{document_id}/reindex", response_model=DocumentInfo)
def reindex_document(document_id: str) -> DocumentInfo:
    db = get_db()
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    file_path = Path(settings.UPLOAD_DIR) / doc["filename"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Source PDF file not found on disk.")

    processed = extract_and_validate_pdf(file_path.read_bytes())
    emb = get_embedding_service()
    vs = get_vector_store()
    vs.delete_document_chunks(document_id)

    chunks = chunk_pages(
        pages=processed.pages,
        document_id=document_id,
        document_name=doc["original_filename"],
        tokenizer=emb.tokenizer,
    )
    embeddings = emb.embed_texts([c.text for c in chunks])
    vs.add_chunks(chunks, embeddings, processed.content_hash)
    db.update_document_chunks(document_id, len(chunks), "indexed")
    db.delete_suggested_questions(document_id)
    updated = db.get_document(document_id)
    return DocumentInfo(**updated)


@router.get("/documents/{document_id}/suggested-questions", response_model=SuggestedQuestionsResponse)
def get_suggested_questions(
    document_id: str,
    refresh: bool = Query(default=False),
) -> SuggestedQuestionsResponse:
    db = get_db()
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if doc["status"] != "indexed":
        raise HTTPException(status_code=400, detail="Document is not yet indexed.")

    if not refresh:
        cached = db.get_suggested_questions(
            document_id=document_id,
            content_hash=doc["content_hash"],
            generator_version=GENERATOR_VERSION,
        )
        if cached and cached.get("questions"):
            return SuggestedQuestionsResponse(**cached)

    generator = get_question_generator()
    result = generator.generate_for_document(
        document_id=document_id,
        document_name=doc["original_filename"],
        content_hash=doc["content_hash"],
    )
    if result.questions:
        db.save_suggested_questions(
            document_id=document_id,
            content_hash=doc["content_hash"],
            generator_version=GENERATOR_VERSION,
            questions=[q.model_dump() for q in result.questions],
            generated_at=result.generated_at,
        )
    return result


@router.delete("/documents/{document_id}")
def delete_document(document_id: str) -> dict:
    db = get_db()
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    vs = get_vector_store()
    vs.delete_document_chunks(document_id)
    file_path = Path(settings.UPLOAD_DIR) / doc["filename"]
    file_path.unlink(missing_ok=True)
    db.delete_document(document_id)
    return {"deleted": True, "document_id": document_id}


@router.post("/chat/ask", response_model=AskResponse)
def ask_question(payload: AskRequest) -> AskResponse:
    db = get_db()
    doc = (
        db.get_document(payload.document_id)
        if payload.document_id
        else db.get_active_document()
    )
    if not doc:
        raise HTTPException(
            status_code=400,
            detail="No active policy document selected. Please upload and select a policy PDF first.",
        )
    if doc["status"] != "indexed":
        raise HTTPException(
            status_code=400,
            detail="The selected policy document is not yet indexed.",
        )

    conv_id = payload.conversation_id or f"conv_{uuid.uuid4().hex[:12]}"
    existing_conv = db.get_conversation(conv_id) if payload.conversation_id else None
    if existing_conv and existing_conv["document_id"] != doc["id"]:
        raise HTTPException(
            status_code=409,
            detail="Conversation belongs to a different policy document.",
        )

    message_id = f"msg_{uuid.uuid4().hex[:12]}"
    orchestrator = get_orchestrator()
    result = orchestrator.run(
        question=payload.question.strip(),
        document_id=doc["id"],
        document_name=doc["original_filename"],
        conversation_id=conv_id,
        message_id=message_id,
    )

    if result.verification_status != "ERROR" and result.answerability_status != "ERROR":
        if not existing_conv:
            title = payload.question.strip()[:60]
            db.create_conversation(
                conv_id=conv_id,
                title=title,
                document_id=doc["id"],
                document_name=doc["original_filename"],
            )
        db.save_message(result.model_dump(mode="json"))

    return result


@router.get("/conversations", response_model=List[ConversationSummary])
def list_conversations(search: Optional[str] = Query(default=None)) -> List[ConversationSummary]:
    db = get_db()
    return [ConversationSummary(**c) for c in db.list_conversations(search=search)]


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str) -> dict:
    db = get_db()
    conv = db.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    messages = db.get_conversation_messages(conversation_id)
    return {"conversation": conv, "messages": messages}


@router.patch("/conversations/{conversation_id}")
def rename_conversation(conversation_id: str, payload: ConversationRenameRequest) -> dict:
    db = get_db()
    if not db.rename_conversation(conversation_id, payload.title.strip()):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"updated": True, "conversation_id": conversation_id, "title": payload.title.strip()}


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str) -> dict:
    db = get_db()
    if not db.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True, "conversation_id": conversation_id}


@router.post("/feedback")
def submit_feedback(payload: FeedbackRequest) -> dict:
    db = get_db()
    if not db.get_message(payload.message_id):
        raise HTTPException(status_code=404, detail="Message not found.")
    db.save_feedback(payload.message_id, payload.rating, payload.comment)
    return {"saved": True}


@router.get("/verification/{message_id}")
def get_verification(message_id: str) -> dict:
    db = get_db()
    msg = db.get_message(message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Verification record not found.")
    return msg
