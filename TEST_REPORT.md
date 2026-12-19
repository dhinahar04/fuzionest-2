# VeriClause AI — Test Report

**Date:** 2026-12-19  
**Environment:** macOS, Python 3.11.14 (`backend/.venv`), Node/Vite (`frontend/`)

## 1. Backend Unit & Pipeline Tests (`pytest`)
Command: `cd backend && .venv/bin/python -m pytest -v`

| Test Case | Result |
|---|---|
| `tests/test_pipeline.py::test_pdf_validation_valid_and_invalid` | PASSED |
| `tests/test_pipeline.py::test_chunker_respects_page_boundaries_and_limits` | PASSED |
| `tests/test_pipeline.py::test_orchestrator_approved_round_zero` | PASSED |
| `tests/test_pipeline.py::test_orchestrator_revision_and_approval` | PASSED |
| `tests/test_pipeline.py::test_orchestrator_insufficient_evidence_abstains` | PASSED |
| `tests/test_pipeline.py::test_orchestrator_checker_api_failure` | PASSED |

**Summary:** 6 passed, 0 failed in 2.55s.

## 2. Groq API & Model Connectivity Test
Command: `cd backend && .venv/bin/python scripts/test_groq_connection.py`
- `.env` file found: `YES`
- Models endpoint HTTP status: `200`
- Configured model (`openai/gpt-oss-20b`) available: `YES`
- Chat completion HTTP status: `200`

## 3. Frontend Production Build
Command: `cd frontend && npm run build`
- `tsc -b && vite build`: **PASSED** (1800 modules transformed, built in 870ms, 0 errors).

## 4. Document Ingestion Verification
- Ingested `Langston_Annual_Leave_and_Sick_Leave_Policy.pdf` (4 pages, 11 chunks) into persistent ChromaDB (`./data/chromadb`) and SQLite (`./data/vericlause.db`).
