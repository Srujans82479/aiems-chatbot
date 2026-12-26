# AURA (AIEMS Unified Retrieval Assistant)

**Main project:** **AURA** (*AIEMS Unified Retrieval Assistant*) — an English & Kannada hybrid RAG chatbot built with **React + TypeScript + FastAPI + FAISS + Gemini**.

To demonstrate AURA in a realistic setting, the repo includes a faithful clone of the official **AIEMS Bengaluru homepage** (`https://aiems.edu.in/`), **completely separated** inside `frontend/src/homepage/` so the chatbot (`frontend/src/chatbot/` + `backend/`) stays clean and reusable on any website.

> **Scope note:** The demo homepage reconstructs **only the homepage** — all navigation links, cards, and footer items point directly to official `aiems.edu.in` (and partner) pages.

---

## Project Map (Where to Find Everything)

```text
aiems-homepage/
├── .github/workflows/ci.yml       # Automated checks (lint, tests, build) on push
├── docker-compose.yml             # Runs both frontend & backend together in Docker
├── README.md                      # This guide
│
├── frontend/                      # React 19 + Vite frontend
│   ├── nginx.conf                 # Production server config & /api proxy
│   ├── Dockerfile                 # Frontend container build
│   ├── public/assets/             # Official AIEMS logos, banners & campus images
│   │   └── faculty/               # Faculty portrait photos (compressed JPEGs)
│   └── src/
│       ├── App.tsx                # Connects <AIEMSHomepage /> + <ChatWidget />
│       ├── index.css              # Brand theme, Kannada typography & animations
│       ├── main.tsx               # React entry point
│       ├── lib/utils.ts           # Shared Tailwind class helper
│       ├── components/ui/         # Shared button & badge primitives
│       │
│       ├── chatbot/               # ★ MAIN PROJECT: AURA Chatbot (self-contained)
│       │   ├── botConfig.ts       #   Single branding/contact config (edit to rebrand!)
│       │   ├── chatHelpers.ts     #   Session, voice & transcript helper functions
│       │   ├── ChatWidget.tsx     #   Floating Ask AURA button, popup, End/Save Chat
│       │   ├── ChatMessageItem.tsx#   Message formatting, Kannada font, Retry, feedback
│       │   ├── ChatSources.tsx    #   Official source links under answers
│       │   ├── SuggestedQuestions.tsx # Starter question list
│       │   ├── starterPrompts.ts  #   Starter question strings
│       │   ├── RankCheckerCard.tsx    # Interactive KCET Rank Checker
│       │   ├── AdmissionEnquiryCard.tsx # Admissions callback form (Name & Phone)
│       │   ├── AdminPanel.tsx     #   Admin dashboard (Docs, Q&A, Analytics, Leads)
│       │   ├── facultyPhotos.ts   #   Maps faculty names to portrait images
│       │   ├── chatApi.ts         #   All API calls to the FastAPI backend
│       │   └── types.ts           #   Chatbot-only TypeScript types
│       │
│       ├── homepage/              # Demo Website: AIEMS Homepage Clone (separate!)
│       │   ├── AIEMSHomepage.tsx  #   Wraps all homepage sections cleanly
│       │   ├── homepageData.ts    #   Homepage text, hero slides & official links
│       │   ├── types.ts           #   Homepage-only TypeScript types
│       │   ├── layout/            #   Marquee, utility bar, navbar, footer, Enquire tab
│       │   └── sections/          #   Hero, Admissions, BVVS, Placements, Tabs, Video
│       │
│       └── test/                  # Frontend automated tests (Vitest)
│
└── backend/                       # ★ MAIN PROJECT: FastAPI RAG Backend (Python 3.11)
    ├── .env.example               # Template for API keys & admin settings (copy to .env)
    ├── requirements.txt           # Python dependencies
    ├── Dockerfile                 # Backend container build
    ├── knowledge_base/            # Plain-text college info & faculty files (20 docs)
    ├── scripts/
    │   └── eval_rag.py            # Retrieval accuracy & latency check script
    ├── tests/
    │   └── test_api_and_rag.py    # Backend automated tests (Pytest)
    ├── data/                      # Local SQLite DB & FAISS index (auto-created, gitignored)
    └── app/
        ├── main.py                # FastAPI app startup, CORS & security headers
        ├── core/                  # Config (.env), admin auth & rate limiting
        ├── db/models.py           # Database tables (docs, chats, feedback, Q&A, leads)
        ├── schemas/api.py         # Request/response validation models
        ├── api/routes/            # chat, feedback, enquiries, cutoffs, transcribe, tts, admin, health
        └── rag/                   # Search, Q&A, Kannada, feedback learning & Gemini streaming
```

### Reusing AURA Without the AIEMS Homepage
1. Copy `backend/` and `frontend/src/chatbot/` (plus `frontend/src/components/ui/` and `frontend/src/lib/utils.ts`) into your new app.
2. Update branding, logo, phone, email, and website URL in `frontend/src/chatbot/botConfig.ts` and `starterPrompts.ts`.
3. Replace `backend/knowledge_base/*.txt` with your own documents and delete/ignore `frontend/src/homepage/`.
4. Mount `<ChatWidget />` inside your own `App.tsx`.

### Recommended Free / Credit Deployment
- **Frontend:** Deploy `frontend/` on **Vercel** (`VITE_API_BASE_URL=https://api.yourdomain.com`).
- **Backend:** Deploy `backend/` on **AWS EC2 `t3.small`** (Docker or `uvicorn`) behind **DuckDNS + Caddy** for free automatic HTTPS (required for browser microphone access in production).
- **Production `.env`:** Set `APP_ENV=production`, a strong `ADMIN_API_KEY`, `CORS_ORIGINS=https://your-vercel-url.vercel.app`, and `LLM_API_KEY`.

---

## Tech Stack

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, Lucide React, Vitest + React Testing Library, ESLint
- **Backend:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy (SQLite by default, PostgreSQL-ready via `DATABASE_URL`), Pytest, Ruff
- **AI / Search:** `sentence-transformers/all-MiniLM-L6-v2`, FAISS (`IndexFlatIP`), Google Gemini streaming (with automatic retrieval-only fallback), optional `faster-whisper` & ElevenLabs voice

---

## Quick Start (Windows PowerShell)

### 1. Start the Backend
```powershell
cd backend
cp .env.example .env   # Optional: add LLM_API_KEY and change ADMIN_API_KEY for production
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

First run automatically creates `backend/data/aiems.db`, loads `backend/knowledge_base/*.txt`, and builds the FAISS index in `backend/data/faiss_index/`.

### 2. Start the Frontend
Open a second terminal:
```powershell
cd frontend
npm.cmd run dev
```

Visit **`http://localhost:5173`**. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

### Default Local Admin Login
In local development (`backend/.env` unset), the Admin Panel lock icon uses:
- **Username:** `admin`
- **Password:** `aiems-dev-admin-key`

> In production (`APP_ENV=production`), startup is blocked unless you set your own `ADMIN_API_KEY` in `backend/.env`.

---

## Running Checks & Tests

```powershell
# Backend
cd backend
.\.venv\Scripts\ruff.exe check app tests scripts
.\.venv\Scripts\pytest.exe -v

# Frontend
cd frontend
npm.cmd run lint
npm.cmd run test -- --run
npm.cmd run build
```

---

## Switching from SQLite to PostgreSQL

Change `DATABASE_URL` inside `backend/.env`:
```env
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/aiems
```

No code changes are needed.
