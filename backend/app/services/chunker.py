import re
from dataclasses import dataclass
from typing import Any, List, Optional

from app.core.config import settings
from app.services.pdf_processor import ExtractedPage


@dataclass
class TextChunk:
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    section_name: Optional[str]
    chunk_index: int
    text: str
    token_count: int


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences while keeping bullet points and headings intact."""
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    sentences: List[str] = []
    for para in paragraphs:
        # Split on sentence-ending punctuation followed by whitespace
        parts = re.split(r"(?<=[.!?])\s+", para)
        for part in parts:
            p = part.strip()
            if p:
                sentences.append(p)
    return sentences


def chunk_pages(
    pages: List[ExtractedPage],
    document_id: str,
    document_name: str,
    tokenizer: Any,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[TextChunk]:
    """
    Page-aware chunking using the actual embedding model's tokenizer.
    Keeps chunks within original page boundaries and respects max token limits.
    """
    target_size = chunk_size or settings.CHUNK_SIZE
    overlap = chunk_overlap if chunk_overlap is not None else settings.CHUNK_OVERLAP
    max_seq_len = getattr(tokenizer, "model_max_length", 256)
    if max_seq_len > 512:
        max_seq_len = 256  # all-MiniLM-L6-v2 max sequence length is 256

    effective_limit = min(target_size, max_seq_len - 8)

    def count_tokens(s: str) -> int:
        return len(tokenizer.encode(s, add_special_tokens=False))

    chunks: List[TextChunk] = []
    chunk_idx = 0

    for page in pages:
        if not page.text.strip():
            continue

        sentences = _split_sentences(page.text)
        current_sents: List[str] = []
        current_tokens = 0

        for sent in sentences:
            sent_tokens = count_tokens(sent)

            # If a single sentence exceeds effective_limit, hard-split by words
            if sent_tokens > effective_limit:
                if current_sents:
                    chunk_text = " ".join(current_sents).strip()
                    chunks.append(
                        TextChunk(
                            chunk_id=f"{document_id}_p{page.page_number}_c{chunk_idx}",
                            document_id=document_id,
                            document_name=document_name,
                            page_number=page.page_number,
                            section_name=page.section_name,
                            chunk_index=chunk_idx,
                            text=chunk_text,
                            token_count=count_tokens(chunk_text),
                        )
                    )
                    chunk_idx += 1
                    current_sents = []
                    current_tokens = 0

                words = sent.split()
                buf: List[str] = []
                for w in words:
                    candidate = " ".join(buf + [w])
                    if count_tokens(candidate) > effective_limit and buf:
                        ct = " ".join(buf)
                        chunks.append(
                            TextChunk(
                                chunk_id=f"{document_id}_p{page.page_number}_c{chunk_idx}",
                                document_id=document_id,
                                document_name=document_name,
                                page_number=page.page_number,
                                section_name=page.section_name,
                                chunk_index=chunk_idx,
                                text=ct,
                                token_count=count_tokens(ct),
                            )
                        )
                        chunk_idx += 1
                        buf = [w]
                    else:
                        buf.append(w)
                if buf:
                    current_sents = [" ".join(buf)]
                    current_tokens = count_tokens(current_sents[0])
                continue

            if current_tokens + sent_tokens > effective_limit and current_sents:
                chunk_text = " ".join(current_sents).strip()
                chunks.append(
                    TextChunk(
                        chunk_id=f"{document_id}_p{page.page_number}_c{chunk_idx}",
                        document_id=document_id,
                        document_name=document_name,
                        page_number=page.page_number,
                        section_name=page.section_name,
                        chunk_index=chunk_idx,
                        text=chunk_text,
                        token_count=count_tokens(chunk_text),
                    )
                )
                chunk_idx += 1

                # Build overlap from the end of current_sents
                overlap_sents: List[str] = []
                overlap_tokens = 0
                for s in reversed(current_sents):
                    st = count_tokens(s)
                    if overlap_tokens + st <= overlap:
                        overlap_sents.insert(0, s)
                        overlap_tokens += st
                    else:
                        break
                current_sents = overlap_sents + [sent]
                current_tokens = count_tokens(" ".join(current_sents))
            else:
                current_sents.append(sent)
                current_tokens += sent_tokens

        if current_sents:
            chunk_text = " ".join(current_sents).strip()
            chunks.append(
                TextChunk(
                    chunk_id=f"{document_id}_p{page.page_number}_c{chunk_idx}",
                    document_id=document_id,
                    document_name=document_name,
                    page_number=page.page_number,
                    section_name=page.section_name,
                    chunk_index=chunk_idx,
                    text=chunk_text,
                    token_count=count_tokens(chunk_text),
                )
            )
            chunk_idx += 1

    return chunks
