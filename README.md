# VeriClause AI

**Evidence-Based AI Policy Assistant Using Retrieval-Augmented Generation and Dual-Agent Verification**

> Developed for **Fuzionest Internship Task 2** by **Dhinahar M** (B.E. Computer Science and Engineering, Kalaignar Karunanidhi Institute of Technology).

![React](https://img.shields.io/badge/React-18.3-2563EB?logo=react&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6%2B-F7DF1E?logo=javascript&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-059669?logo=fastapi&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-0.5-4338CA)
![Groq](https://img.shields.io/badge/LLM-Groq-1D4ED8)

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Project Objectives](#3-project-objectives)
4. [Key Features](#4-key-features)
5. [Technology Stack](#5-technology-stack)
6. [System Architecture](#6-system-architecture)
7. [Complete Application Workflow](#7-complete-application-workflow)
8. [RAG Architecture Explanation](#8-rag-architecture-explanation)
9. [Dual-Agent AI System](#9-dual-agent-ai-system)
10. [Answer Verification and Revision](#10-answer-verification-and-revision)
11. [Database Architecture](#11-database-architecture)
12. [Project Folder Structure](#12-project-folder-structure)
13. [Prerequisites](#13-prerequisites)
14. [Installation and Project Setup](#14-installation-and-project-setup)
15. [Environment Variables](#15-environment-variables)
16. [How to Run the Application](#16-how-to-run-the-application)
17. [How to Use the Application](#17-how-to-use-the-application)
18. [API Endpoints](#18-api-endpoints)
19. [Policy Document and Source](#19-policy-document-and-source)
20. [Example Questions and Demonstration](#20-example-questions-and-demonstration)
21. [Testing and Quality Assurance](#21-testing-and-quality-assurance)
22. [Troubleshooting](#22-troubleshooting)
23. [Security and Privacy](#23-security-and-privacy)
24. [Current Limitations](#24-current-limitations)
25. [Future Enhancements](#25-future-enhancements)
26. [Author and Acknowledgement](#26-author-and-acknowledgement)

---

## 1. Project Overview

**VeriClause AI** is a full-stack Retrieval-Augmented Generation (RAG) policy assistant built to answer user questions strictly from uploaded HR and institutional policy PDFs. Instead of relying on a single LLM response, VeriClause AI uses **two independent AI agents**:

- **Agent 1 (Answerer):** Retrieves the top 3 most relevant document chunks from ChromaDB and generates a grounded answer with inline page citations.
- **Agent 2 (Checker):** Independently verifies every factual statement in the draft against the **same 3 retrieved chunks**, flagging unsupported claims, wrong numbers, or invalid citations, and triggering up to **2 revision rounds** when needed.

If the document does not contain sufficient evidence, the system abstains honestly rather than inventing policy rules.

---

## 2. Problem Statement

Traditional policy search and general-purpose AI chatbots have critical limitations in enterprise and HR environments:

- **Time-consuming manual search:** Employees must read through multi-page PDFs to find specific leave accrual rates, eligibility rules, or exceptions.
- **AI-generated misinformation:** Standard LLMs rely on pre-trained general knowledge and frequently hallucinate HR rules.
- **Misinterpretation of conditions:** Omitting a 90-day waiting period or separation payout exception changes the legal/HR meaning of a policy.
- **Lack of verifiable references:** General chatbots rarely provide exact page-level citations tied to the source PDF.
- **No independent verification:** A single LLM pass does not self-audit its own claims against retrieved evidence.

VeriClause AI solves these problems by combining persistent semantic vector search (`all-MiniLM-L6-v2` + ChromaDB) with a deterministic dual-agent verification loop.

---

## 3. Project Objectives

- Simplify policy document understanding for employees and HR teams.
- Retrieve relevant policy excerpts using semantic similarity search.
- Generate strictly document-grounded answers with page-level citations.
- Independently verify every factual claim using a separate Checker Agent.
- Automatically revise unsupported drafts (up to 2 revision rounds).
- Abstain honestly when a question is outside the scope of the active document.
- Provide a clean, responsive, light-themed enterprise interface with an inspectable Verification Trail.

---

## 4. Key Features

- **PDF Upload & Document Library:** Upload, validate (3–5 pages, readable text, SHA-256 deduplication), switch, re-index, preview, and delete policy PDFs.
- **Page-Aware Chunking:** Extracts text page-by-page using PyMuPDF (`fitz`) and splits into token-aware overlapping chunks (`CHUNK_SIZE=180`, `CHUNK_OVERLAP=30`).
- **Persistent Vector Storage:** Stores 384-dimensional `sentence-transformers/all-MiniLM-L6-v2` embeddings in persistent ChromaDB.
- **Top-3 Semantic Retrieval:** Retrieves the 3 most relevant chunks (`TOP_K=3`) filtered strictly by `document_id`.
- **Dual-Agent Verification Loop:** Answerer + independent Checker with statement-level claim checks (`SUPPORTED`, `UNSUPPORTED`, `PARTIALLY_SUPPORTED`) and max 2 revisions.
- **Document-Specific Suggested Questions:** Generates and validates 3–6 answerable questions per document, cached in SQLite by `document_id`, `content_hash`, and `generator_version`.
- **Evidence Inspector (4 Tabs):** View **Sources** (top 3 chunks), **Agents** (round-by-round conversation), **Claims** (claim-by-claim verification), and **Policy** (document metadata & PDF preview).
- **Conversation History & Isolation:** Stores conversations in SQLite, prevents empty conversations on failed requests, and enforces document-conversation isolation (`HTTP 409` on mismatch).
- **Terminal & UI Agent Logs:** Prints the full agent conversation in the backend terminal and renders it in the UI.

---

## 5. Technology Stack

| Technology | Category | Purpose |
|---|---|---|
| React 18.3 | Frontend | Component-based UI framework |
| JavaScript (ES6+) & JSX | Frontend | Application logic and UI templates |
| Vite 6 | Frontend | Fast development server, `/api` proxy, and production bundler |
| CSS (Tailwind CSS v4) | Frontend | Frosted glass light theme styling |
| Axios | Frontend | HTTP client with error classification |
| Lucide React | Frontend | Clean UI icons |
| Python 3.11+ | Backend | Core backend runtime |
| FastAPI | Backend | REST API framework with OpenAPI docs |
| Uvicorn | Backend | ASGI server |
| Pydantic v2 | Backend | Request/response schema validation |
| Groq SDK | Artificial Intelligence | Fast LLM inference for Answerer, Checker, and Suggestions |
| Sentence Transformers | Artificial Intelligence | `all-MiniLM-L6-v2` (384-dim) embedding model |
| ChromaDB | Database | Persistent vector database for semantic retrieval |
| SQLite | Database | Relational storage for documents, conversations, messages, and cached suggestions |
| PyMuPDF (`fitz`) | Document Processing | Page-by-page PDF text extraction and validation |
| Pytest | Testing | Backend unit and pipeline regression tests |

---

## 6. System Architecture

```mermaid
flowchart LR
    User["User (Browser)"] --> React["React + Vite Frontend (JSX)"]
    React -->|"Axios (/api/*)"| FastAPI["FastAPI Backend"]
    FastAPI --> PDF["PyMuPDF & Chunker"]
    PDF --> Embed["all-MiniLM-L6-v2"]
    Embed --> Chroma["ChromaDB (Persistent)"]
    FastAPI --> Retrieval["Retrieval Service (Top-3)"]
    Chroma --> Retrieval
    Retrieval --> Answerer["Agent 1: Answerer"]
    Retrieval --> Checker["Agent 2: Checker"]
    Answerer <-->|"Groq API"| Groq["Groq LLM"]
    Checker <-->|"Groq API"| Groq
    Checker -->|"Feedback (Max 2 Rounds)"| Answerer
    FastAPI <--> SQLite["SQLite (vericlause.db)"]
    FastAPI -->|"AskResponse JSON"| React
```

---

## 7. Complete Application Workflow

### Stage A: Document Ingestion

```mermaid
flowchart TD
    A1["Upload or Select Policy PDF"] --> A2["Validate PDF (Type, Size, 3-5 Pages, Readable Text)"]
    A2 --> A3["Extract Text Page-by-Page (PyMuPDF)"]
    A3 --> A4["Token-Aware Overlapping Chunking (180 tokens, 30 overlap)"]
    A4 --> A5["Generate 384-dim Embeddings (all-MiniLM-L6-v2)"]
    A5 --> A6["Store Vectors & Metadata in Persistent ChromaDB"]
    A6 --> A7["Save Document Record in SQLite (status: indexed)"]
    A7 --> A8["Generate & Validate Suggested Questions"]
```

### Stage B: Question Answering & Verification

```mermaid
flowchart TD
    B1["User Submits Question"] --> B2["FastAPI Validates Request & Document"]
    B2 --> B3["Generate Query Embedding (all-MiniLM-L6-v2)"]
    B3 --> B4["Retrieve Top-3 Chunks from ChromaDB"]
    B4 --> B5["Agent 1 (Answerer) Generates Draft + Citations"]
    B5 --> B6["Agent 2 (Checker) Verifies Every Claim Against Same 3 Chunks"]
    B6 -->|"APPROVED & Claims SUPPORTED"| B7["Return VERIFIED Answer + Sources"]
    B6 -->|"REVISE & Rounds < 2"| B8["Send Specific Feedback to Answerer"]
    B8 --> B5
    B6 -->|"INSUFFICIENT_EVIDENCE or Max Revisions Reached"| B9["Abstain Honestly (UNAVAILABLE / UNVERIFIED)"]
    B7 --> B10["Save Conversation & Message to SQLite"]
    B9 --> B10
```

---

## 8. RAG Architecture Explanation

- **Why RAG:** General LLMs invent plausible-sounding HR rules. RAG restricts the LLM to **only** the retrieved excerpts from the active policy document.
- **Chunking (`backend/app/services/chunker.py`):** Uses the `all-MiniLM-L6-v2` tokenizer with `CHUNK_SIZE=180` tokens and `CHUNK_OVERLAP=30` tokens, respecting page boundaries so every chunk carries its exact 1-indexed `page_number` and `section_name`.
- **Embeddings (`backend/app/services/embedding_service.py`):** Loaded once at FastAPI startup (`lifespan`) using `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions).
- **Top-3 Retrieval (`backend/app/services/retrieval_service.py`):** Queries ChromaDB with `n_results=3` (`TOP_K=3`), filtered strictly by `document_id`. The exact same 3 chunks are passed to both agents and remain immutable across all revision rounds.

---

## 9. Dual-Agent AI System

```mermaid
sequenceDiagram
    participant U as User
    participant R as Retrieval (Top-3)
    participant A as Agent 1 (Answerer)
    participant C as Agent 2 (Checker)

    U->>R: Ask Policy Question
    R-->>A: 3 Retrieved Chunks + Metadata
    R-->>C: Same 3 Retrieved Chunks + Metadata
    A->>C: Round 0 Draft + Claims + Citations
    alt Claims Supported
        C-->>U: APPROVED (VERIFIED)
    else Unsupported / Missing Condition
        C-->>A: REVISE + Specific Feedback
        A->>C: Round 1 Revised Answer
        C-->>U: APPROVED or Final Verdict (Max 2 Revisions)
    end
```

---

## 10. Answer Verification and Revision

- **Round 0:** Answerer generates initial draft; Checker verifies every factual claim.
- **Round 1 & Round 2:** If Checker returns `REVISE`, specific actionable feedback is sent to Answerer using the **same 3 chunks**. Maximum revisions = **2** (`MAX_REVISION_ROUNDS=2`).
- **Deterministic Safeguards (`backend/app/agents/orchestrator.py`):** Even if the LLM returns `APPROVED`, the orchestrator rejects approval if `claim_checks` is empty on a factual answer, if any claim is not `SUPPORTED`, or if any cited chunk ID / page number is invalid.
- **Illustrative Example (Example Only):**
  - *Round 0 Draft:* "Staff accrue 10.67 hours per month."
  - *Checker Feedback:* "10.67 hours applies to 10-month staff, not all full-time staff. Revise using the full-time accrual table."
  - *Round 1 Revised:* "Executive and Administrative Officers earn 22 hours/month; other full-time staff earn 18–22 hours/month based on years of service (Page 2)." → `APPROVED`.

---

## 11. Database Architecture

- **ChromaDB (`./data/chromadb`):** Persistent vector store holding chunk embeddings, chunk text, `document_id`, `page_number`, `section_name`, and `content_hash`.
- **SQLite (`./data/vericlause.db`):** Managed by `backend/app/database/db.py` with tables:
  - `documents`: Document metadata, hash, page count, chunk count, active status.
  - `conversations`: Conversation ID, title, linked `document_id`, timestamps.
  - `messages`: Full `AskResponse` JSON (answer, citations, evidence, agent conversation, claim checks, timeline).
  - `suggested_questions`: Cached validated questions keyed by `(document_id, content_hash, generator_version)`.

---

## 12. Project Folder Structure

```text
VeriClause-AI/
├── backend/
│   ├── app/
│   │   ├── agents/          # answerer.py, checker.py, orchestrator.py
│   │   ├── api/             # routes.py (FastAPI endpoints)
│   │   ├── core/            # config.py, dependencies.py
│   │   ├── database/        # db.py (SQLite persistence)
│   │   ├── models/          # schemas.py (Pydantic v2 models)
│   │   ├── services/        # pdf_processor, chunker, embedding_service, vector_store, retrieval_service, llm_service, question_generator, citation_validator
│   │   └── main.py          # FastAPI app & lifespan
│   ├── scripts/             # test_groq_connection.py
│   ├── tests/               # test_pipeline.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Sidebar.jsx, EvidenceInspector.jsx, DocumentLibraryModal.jsx, CitationModal.jsx, Logo.jsx
│   │   ├── services/        # api.js (Axios client & error classifier)
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js       # Vite config with /api proxy
├── DEMO_GUIDE.md
├── REQUIREMENTS_AUDIT.md
├── TEST_REPORT.md
└── README.md
```

---

## 13. Prerequisites

- **Python:** 3.11+
- **Node.js:** 18+ and **npm**
- **Git**
- **Groq API Key** (free tier available at [console.groq.com](https://console.groq.com))
- Internet connection for Groq API calls (and initial HuggingFace download of `all-MiniLM-L6-v2`)

---

## 14. Installation and Project Setup

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd VeriClause-AI

# 2. Backend setup
cd backend
python3 -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate         # Windows

pip install -r requirements.txt
cp .env.example .env             # Add your GROQ_API_KEY

# 3. Frontend setup
cd ../frontend
npm install
```

---

## 15. Environment Variables

Configure `backend/.env` (never commit `.env` to Git):

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | — | Primary Groq API key |
| `GROQ_API_KEY_FALLBACK` | No | `""` | Optional fallback Groq API key |
| `GROQ_MODEL` | No | `llama-3.3-70b-versatile` | Supported Groq model ID |
| `EMBEDDING_MODEL` | No | `sentence-transformers/all-MiniLM-L6-v2` | SentenceTransformer model |
| `CHROMA_DB_PATH` | No | `./data/chromadb` | Persistent ChromaDB directory |
| `SQLITE_DB_PATH` | No | `./data/vericlause.db` | SQLite database path |
| `UPLOAD_DIR` | No | `./data/uploads` | Uploaded PDF storage |
| `TOP_K` | No | `3` | Number of chunks retrieved |
| `MAX_REVISION_ROUNDS` | No | `2` | Max Checker-to-Answerer revisions |
| `CHUNK_SIZE` | No | `180` | Target tokens per chunk |
| `CHUNK_OVERLAP` | No | `30` | Token overlap between chunks |
| `FRONTEND_URL` | No | `http://localhost:5173` | Allowed CORS origin |

---

## 16. How to Run the Application

**Terminal 1 — Backend:**
```bash
cd backend
.venv/bin/uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

- **Frontend URL:** `http://localhost:5173`
- **Backend URL:** `http://127.0.0.1:8000`
- **Swagger Docs:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/api/health`

**Production Frontend Build:**
```bash
cd frontend && npm run build
```

---

## 17. How to Use the Application

1. Open `http://localhost:5173` in your browser.
2. Select an indexed policy or open **Document Library** to upload a 3–5 page PDF.
3. Click a **Suggested Question** or type your own question in the input box and press **Enter**.
4. View the grounded answer and inline page citations.
5. Click **View Sources**, **Agent Conversation**, or **Verified Claims** (or **Verification Trail** in the sidebar) to inspect the 3 retrieved chunks, round-by-round agent messages, and claim-level verification.

---

## 18. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Basic backend health check |
| `GET` | `/api/status` | System readiness (embedding model, ChromaDB, Groq LLM, active doc) |
| `POST` | `/api/documents/upload` | Upload, validate, chunk, embed, and index a PDF |
| `GET` | `/api/documents` | List all indexed documents |
| `POST` | `/api/documents/{document_id}/activate` | Set active document |
| `GET` | `/api/documents/{document_id}/preview` | Stream original PDF |
| `GET` | `/api/documents/{document_id}/chunks` | Preview indexed chunks |
| `GET` | `/api/documents/{document_id}/suggested-questions` | Get or refresh validated suggested questions |
| `POST` | `/api/chat/ask` | Run two-agent RAG pipeline and return `AskResponse` |
| `GET` | `/api/conversations` | List conversation history |
| `GET` | `/api/conversations/{conversation_id}` | Load conversation messages |
| `DELETE` | `/api/conversations/{conversation_id}` | Delete a conversation |

---

## 19. Policy Document and Source

- **Document:** `Langston_Annual_Leave_and_Sick_Leave_Policy.pdf`
- **Organization:** Langston University
- **Page Count:** 4 pages (meets the 3–5 page requirement)
- **Original Public Source URL:** `https://langston.edu/wp-content/uploads/2024/03/Annual-Leave-and-Sick-Leave-Policy.pdf`
- **Topics Covered:** Annual leave accrual rates, initial 3-month restriction, maximum carryover, separation payout rules, sick leave accrual, and medical verification requirements.

---

## 20. Example Questions and Demonstration

See [DEMO_GUIDE.md](file:///Users/dhina/Desktop/VeriClause-AI/DEMO_GUIDE.md) for the 3-question demonstration script:
1. **Direct Factual:** *"How many hours of annual leave do full-time staff members earn per month?"*
2. **Conditions & Exceptions:** *"Can a staff member use annual leave during their initial 90-day employment period, and what happens to unused annual leave upon separation?"*
3. **Out-of-Document (Abstention):** *"What is the company policy on remote work stipends and home office equipment reimbursement?"*

---

## 21. Testing and Quality Assurance

- **Backend Unit & Regression Tests (Mocked LLM):**
  ```bash
  cd backend && .venv/bin/python -m pytest -v
  ```
- **Groq API Connectivity Test (Live):**
  ```bash
  cd backend && .venv/bin/python scripts/test_groq_connection.py
  ```
- **Frontend Production Build:**
  ```bash
  cd frontend && npm run build
  ```

---

## 22. Troubleshooting

| Problem | Possible Cause | Solution |
|---|---|---|
| `Address already in use` on port 8000 | Previous Uvicorn process still running | Run `lsof -ti:8000 \| xargs kill -9` then restart Uvicorn |
| `Missing GROQ_API_KEY` | `backend/.env` missing or empty | Copy `backend/.env.example` to `backend/.env` and add your key |
| `Network Error` / `Backend Unreachable` | Backend not running on port 8000 | Start Uvicorn in Terminal 1; Vite proxies `/api` to `127.0.0.1:8000` |
| `Suggested questions unavailable` | Rate limit or stale empty cache | Click **Refresh Suggestions** once backend is running |

---

## 23. Security and Privacy

- `GROQ_API_KEY` is stored exclusively in `backend/.env` (excluded via `.gitignore`) and never exposed to the frontend.
- Uploaded PDFs and SQLite/ChromaDB data are stored locally in `backend/data/` (excluded from Git).
- Document text is sent to the configured Groq LLM endpoint during question answering and suggestion generation.

---

## 24. Current Limitations

- Requires an active internet connection and valid Groq API key.
- Subject to Groq free-tier rate limits.
- Scanned image-only PDFs without embedded text are rejected (no OCR).
- Retrieval is scoped to the top 3 chunks of the currently active document.

---

## 25. Future Enhancements

- OCR support for scanned PDFs.
- Cross-document search and policy version comparison.
- User authentication and role-based access control.
- Cloud deployment with managed vector storage.

---

## 26. Author and Acknowledgement

- **Author:** Dhinahar M — B.E. Computer Science and Engineering, Kalaignar Karunanidhi Institute of Technology
- **Project Context:** Fuzionest Internship Task 2
- **Acknowledgements:** FastAPI, React, Vite, ChromaDB, Sentence-Transformers (`all-MiniLM-L6-v2`), Groq, PyMuPDF, and Langston University for the public leave policy PDF.
# fuzionest-2
