# AIEMS Homepage Reconstruction + AURA (AIEMS Unified Retrieval Assistant)

A faithful reconstruction of the official **Amruta Institute of Engineering and Management Sciences (AIEMS), Bengaluru** homepage (`https://aiems.edu.in/`), enhanced with **AURA** (*AIEMS Unified Retrieval Assistant*) — a modern **Retrieval-Augmented Generation (RAG)** AI chatbot built with **React + TypeScript + FastAPI + Sentence Transformers + FAISS**.

> **Scope note:** This project reconstructs **only the homepage**. All navigation links, cards, and footer items link directly to their original official `aiems.edu.in` (and partner) pages rather than fabricating internal pages.

---

## Tech Stack

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, shadcn-style UI primitives, Lucide React, Vitest + React Testing Library, ESLint
- **Backend:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy (SQLite by default, PostgreSQL-ready via `DATABASE_URL`), Pytest, Ruff
- **AI / RAG:** `sentence-transformers/all-MiniLM-L6-v2`, FAISS (`IndexFlatIP` cosine search), PDF/TXT ingestion, configurable LLM mode (`retrieval_only`, `openai_compatible`, or `gemini`)

---

## Quick Start (Windows PowerShell)

### 1. Start the FastAPI RAG Backend

```powershell
cd backend
cp .env.example .env   # Optional: configure LLM_PROVIDER / LLM_API_KEY
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

First startup automatically:
1. Creates SQLite database at `backend/data/aiems.db`.
2. Loads verified official `.txt` documents from `backend/knowledge_base/`.
3. Computes embeddings with `all-MiniLM-L6-v2` and saves a persisted **FAISS** index under `backend/data/faiss_index/`.

### 2. Start the React Frontend

Open a second terminal:

```powershell
cd frontend
npm.cmd run dev
```

Visit **`http://localhost:5173`**. The Vite dev server automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Running Tests & Linters

### Frontend
```powershell
cd frontend
npm.cmd run lint
npm.cmd run test
npm.cmd run build
```

### Backend
```powershell
cd backend
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\pytest.exe -v
```

---

## Uploading New College Documents (Admin API)

To add official `.pdf` or `.txt` files to the knowledge base, send a `multipart/form-data` request with the backend's `ADMIN_API_KEY` header:

```powershell
curl -X POST http://localhost:8000/api/admin/documents `
  -H "X-Admin-API-Key: aiems-dev-admin-key" `
  -F "file=@path\to\brochure.pdf"
```

- List indexed documents: `GET /api/admin/documents`
- Force rebuild FAISS index: `POST /api/admin/reindex`

---

## How the RAG Chatbot Works (Beginner-Friendly)

1. **Ingest:** Verified AIEMS `.txt` and `.pdf` files are loaded and cleaned (`app/rag/loader.py`).
2. **Chunk:** Long documents are split into overlapping ~550-character passages so context isn't cut in half (`app/rag/chunker.py`).
3. **Embed:** Each chunk is converted into a numeric vector using `all-MiniLM-L6-v2` (`app/rag/embeddings.py`).
4. **Index:** Vectors are stored in **FAISS** (`app/rag/vectorstore.py`) for fast semantic similarity search.
5. **Retrieve & Answer:** When you ask a question, the backend finds the closest matching passages.
   - In **Retrieval-Only Mode** (default — zero paid API needed), it composes a grounded answer directly from those passages and cites every source.
   - In **LLM Mode** (`openai_compatible` or `gemini`), those passages are sent to the LLM with strict instructions never to invent facts.
   - If similarity falls below `MIN_SIMILARITY_SCORE`, it honestly says verified information isn't available and provides official contact details.

---

## Switching from SQLite to PostgreSQL Later

Update `DATABASE_URL` inside `backend/.env`:

```env
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/aiems
```

No code changes are needed because SQLAlchemy handles both dialects.
