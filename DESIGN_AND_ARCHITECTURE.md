# AIEMS Homepage Reconstruction + AI Chatbot — Design & Architecture

> **Reference Website**: `https://aiems.edu.in/` (Amruta Institute of Engineering and Management Sciences, Bengaluru)  
> **Scope**: Homepage reconstruction only (all internal links point to their original official `aiems.edu.in` / `vtu.ac.in` / `nopaperforms.com` / `easytourz.com` destinations).

---

## 1. Visual Identity & Design Tokens

| Token | Value | Usage |
| :--- | :--- | :--- |
| Brand Orange | `#F36B3B` | Top announcement marquee bar, `Enroll Now` button |
| Brand Navy | `#192f59` | Top utility bar, hero text backdrops, mega-menu headings, chatbot primary brand |
| Brand Navy Soft | `#2e3c57` | `Apply for Admission` right card background |
| Brand Crimson / Coral | `#dc4444` | Main horizontal navigation bar |
| Brand Green | `#3db166` / `#51be78` | `Apply Now` button, `BVVS` heading, subtitle accents, footer divider |
| Floating Enquiry Green | `#038137` | Fixed right-edge `Enquire Now!` vertical button |
| Tabs Surface | `#efefef` | Outer wrapper for tabbed section |
| Footer Dark | `#181818` | 4-column footer background |
| Primary Font | `Poppins` (Google Fonts) | Headings, navigation, hero titles, UI labels |
| Secondary Font | `ABeeZee` / `Inter` | Body copy, list items, chatbot messages |

---

## 2. Homepage Sections (Exact Order)

1. **Top Marquee Bar** (`TopMarqueeBar.tsx`): Orange `#F36B3B` bar scrolling *"Amruta Institute of Engineering and Management Sciences"*.
2. **Top Utility Bar** (`TopUtilityBar.tsx`): Navy `#192f59` bar with email, phones, utility links (`Life at AIEMS`, `Alumni`, `Contact Us`, `NIRF`, `ERP Login`), social icons, `Enroll Now` button, and profile icon. Hidden on small mobile screens.
3. **Header Logo Bar** (`HeaderLogoBar.tsx`): Official AIEMS horizontal logo linking to `/`.
4. **Main Navigation Bar** (`MainNavbar.tsx`): Coral-red `#dc4444` bar with 11 top-level items, dropdown submenus (`ABOUT US`, `ADMISSIONS`, `FACILITIES`, `NAAC`, `MORE`), and the 3-column `DEPARTMENTS` mega menu. Responsive slide-out mobile drawer on `<1024px`.
5. **Hero Carousel** (`HeroCarousel.tsx`): Official campus photography slides with dark navy translucent heading bars, `"Read More"` CTA button, previous/next controls, dot pagination, and keyboard accessibility.
6. **Careers360 & Apply for Admission** (`AdmissionBanner.tsx`): 2-column split — left displays the Careers360 AA+ 2026 certificate; right displays the `Apply for Admission` panel with `2026-2027 applications are now open` and `Apply Now`.
7. **BVVS / About AIEMS** (`AboutBVVSSection.tsx`): Full-width dark navy section with campus overlay, BVVS crest + green `BVVS` title on left, 4 official institutional paragraphs on right.
8. **Placements Showcase Banner** (`PlacementsBanner.tsx`): Centered official alumni placement graphic highlighting Rishi Chowdari K (7.30 LPA, TCS), Pallavi Mahesh (13.36 LPA, Jaro Education), and Bhavana J Patil (7.50 LPA, Manhattan Associates).
9. **Discover More 3x2 Grid** (`DiscoverMoreSection.tsx`): 6 visual cards (`Linkages`, `Industrial Connect`, `Centre of Excellence`, `Committees`, `Testimonials`, `Mandatory Disclosure`) linking to official pages.
10. **Mobile News & Updates Marquee** (`NewsUpdatesBar.tsx`): Vertical scrolling notices (Academic Calendar, Amruta Vaani Newsletter, VTU Calendar, VTU Syllabus), matching the official responsive behavior.
11. **Video Tour in AIEMS** (`VideoTourSection.tsx`): Darkened campus banner with centered play button linking to the official EasyTourz 360° virtual tour.
12. **Tabbed Institutional Highlights** (`InfoTabsSection.tsx`): 4 accessible tabs — `Why Choose AIEMS?` (BVVS crest + 16 official points), `Vision`, `Mission` (4 points), and `Practices` (Evening Prep Classes & Project-Based Learning + PDF link).
13. **Footer** (`Footer.tsx`): 4 columns (`Logo & Contact`, `Useful Links`, `Departments`, `HELP & SUPPORT`) with continuous green divider rule (`#3db166`).
14. **Floating `Enquire Now!` Edge Tab** (`EnquireTab.tsx`): Fixed vertical green tab on the right edge linking to the official NoPaperForms portal.
15. **Integrated AI Assistant** (`ChatWidget.tsx`): Non-intrusive floating button at bottom-right opening a sleek, accessible chat drawer with welcome message, suggested questions, streaming SSE responses, citations, thumbs up/down feedback, clear history, local conversation persistence, and retrieval-only transparency badge.

---

## 3. System Architecture

```text
aiems-homepage/
├── frontend/                  # React 19 + TypeScript + Vite + Tailwind CSS v4 + shadcn-style UI
│   ├── public/assets/         # Official AIEMS images downloaded locally for reliability
│   ├── src/
│   │   ├── components/
│   │   │   ├── layout/        # TopMarqueeBar, TopUtilityBar, HeaderLogoBar, MainNavbar, Footer, EnquireTab
│   │   │   ├── sections/      # HeroCarousel, AdmissionBanner, AboutBVVSSection, PlacementsBanner,
│   │   │   │                  # DiscoverMoreSection, NewsUpdatesBar, VideoTourSection, InfoTabsSection
│   │   │   ├── chatbot/       # ChatWidget, ChatMessageItem, ChatSources, SuggestedQuestions
│   │   │   └── ui/            # Reusable shadcn-style primitives (button, badge, card, tabs, scroll-area)
│   │   ├── data/              # Typed homepage content & official external URLs
│   │   ├── services/          # API client for FastAPI RAG backend (with SSE streaming)
│   │   ├── types/             # Strict TypeScript interfaces
│   │   └── test/              # Vitest + React Testing Library tests
│   └── Dockerfile
├── backend/                   # Python 3.11 + FastAPI + Pydantic v2 + SQLAlchemy + FAISS
│   ├── app/
│   │   ├── api/routes/        # health, chat (SSE + JSON), feedback, admin (ingest/upload/documents)
│   │   ├── core/              # config (env settings), security (admin API key check)
│   │   ├── db/                # SQLAlchemy session & models (SQLite now, PostgreSQL-ready URL)
│   │   ├── rag/               # loader (PDF/TXT), chunker, embeddings (all-MiniLM-L6-v2),
│   │   │                      # vectorstore (FAISS), llm (configurable OpenAI-compatible/Gemini/retrieval-only),
│   │   │                      # pipeline (retrieve -> ground -> generate -> cite)
│   │   └── schemas/           # Pydantic v2 request/response models
│   ├── knowledge_base/        # Verified official AIEMS .txt knowledge documents
│   ├── data/                  # Runtime SQLite DB & persisted FAISS index (gitignored)
│   ├── tests/                 # Pytest unit & integration tests
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

### Key Architectural Decisions (Beginner-Friendly Summary)

1. **Retrieval-Augmented Generation (RAG)**: Instead of letting an AI guess college details, we first split verified AIEMS documents into small overlapping chunks, turn each chunk into a numeric vector (`all-MiniLM-L6-v2`), and store them in **FAISS** (a super-fast similarity search index). When a student asks a question, we search for the closest matching chunks and answer strictly from those sources—citing them every time.
2. **Retrieval-Only Mode + Configurable LLM**: Works out-of-the-box with **zero paid API keys** by synthesizing grounded answers directly from the highest-scoring official chunks. When `LLM_PROVIDER` (`openai_compatible` or `gemini`) and `LLM_API_KEY` are added in `.env`, the exact same retrieved context is passed to the LLM for even smoother conversational phrasing.
3. **Database Portability**: SQLAlchemy is used with a `DATABASE_URL` environment variable defaulting to SQLite (`sqlite:///./data/aiems.db`), so switching to PostgreSQL later is a single env change.
4. **Homepage Only Fidelity**: All 50+ internal navigation links point straight to `https://aiems.edu.in/...` and official partner URLs rather than inventing fake sub-pages.
5. **Security**: All API keys and the admin upload token stay strictly on the FastAPI backend via `.env`. No secrets ever reach the browser.
