from typing import List, Set, Tuple

from app.models.schemas import AnswererOutput, RetrievedChunk, SourceCitation


def validate_citations(
    answerer_output: AnswererOutput,
    retrieved_chunks: List[RetrievedChunk],
) -> Tuple[List[str], List[SourceCitation]]:
    """
    Validate that all chunk IDs and page numbers cited by the Answerer
    actually exist in the retrieved evidence set.
    Returns (invalid_citations, valid_source_citations).
    """
    chunk_map = {c.chunk_id: c for c in retrieved_chunks}
    valid_pages: Set[int] = {c.page_number for c in retrieved_chunks}

    invalid: List[str] = []
    for cid in answerer_output.supporting_chunk_ids:
        if cid not in chunk_map:
            invalid.append(f"Unknown chunk_id: {cid}")

    for page in answerer_output.cited_pages:
        if page not in valid_pages:
            invalid.append(f"Cited page {page} is not in retrieved evidence pages {sorted(valid_pages)}")

    citations: List[SourceCitation] = []
    seen_chunks: Set[str] = set()
    for cid in answerer_output.supporting_chunk_ids:
        if cid in chunk_map and cid not in seen_chunks:
            seen_chunks.add(cid)
            chunk = chunk_map[cid]
            citations.append(
                SourceCitation(
                    page_number=chunk.page_number,
                    section_name=chunk.section_name,
                    chunk_id=chunk.chunk_id,
                    excerpt=chunk.text[:260] + ("..." if len(chunk.text) > 260 else ""),
                )
            )

    return invalid, citations
