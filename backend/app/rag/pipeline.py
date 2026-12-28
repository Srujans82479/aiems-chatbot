import hashlib
import json
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import numpy as np
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import CustomQA, DocumentRecord
from app.rag.chunker import TextChunk, chunk_document
from app.rag.context_resolver import resolve_followup_query
from app.rag.embeddings import EmbeddingProvider, SentenceTransformerEmbeddingProvider
from app.rag.feedback_learner import get_rejected_answers_for_query, is_answer_rejected
from app.rag.followups import build_related_questions
from app.rag.homepage_sync import sync_homepage_data_to_kb
from app.rag.kannada_support import detect_reply_language, format_bilingual_answer
from app.rag.llm import generate_llm_answer, stream_gemini_answer, translate_custom_answer
from app.rag.loader import load_directory
from app.rag.official_site_sync import OfficialSyncResult, sync_official_website_to_kb
from app.rag.query_normalizer import build_vocab_from_texts, normalize_query
from app.rag.question_bank import QUESTION_BANK, QAEntry
from app.rag.vectorstore import FaissVectorStore, SearchHit

_SHORT_DOMAIN_TOKENS = {"be", "ug", "pg", "cs", "ec", "ce", "ai", "ml", "ig", "fb", "mt", "bh", "gh"}

_DIRECTIONS_QUERY_RE = re.compile(
    r"\b(reach|directions?|how\s+(?:do\s+i|can\s+i|to)\s+(?:go|get|come|travel|commute|reach)|"
    r"way\s+to|commute|travel\s+to|nearest\s+(?:station|stop|metro|bus|train)|"
    r"route\s+to|hege\s+(?:hogodu|hogbeku)|kaise\s+(?:pahuche|jaye))\b",
    re.IGNORECASE,
)

_OOS_WORDS = (
    "mars", "marz", "submarine", "submrne", "spaceship", "moon", "nasa", "fifa",
    "cake", "pizza", "recipe", "cricket", "football", "bitcoin", "crypto", "weather",
    "movie", "song", "olympic", "swimming", "diving", "pool", "alien", "rocket",
)

# Nuanced / comparative / reasoning questions bypass canned static Q&A templates
# so Gemini can synthesize a tailored answer across the full verified knowledge base.
_NUANCED_QUERY_RE = re.compile(
    r"\b(why|compare|comparison|difference|differ|vs\.?|versus|better|best|worst|worth|"
    r"should|recommend|suggest|suitable|mandatory|compulsory|safe|safety|without|before|"
    r"after|carry|bring|documents?|required|process|steps|tips|pros|cons|review|honest|"
    r"opinion|experience|chance|chances|possible|if\s+i|can\s+i|could\s+i|stay|sleep|"
    r"eat|food\s+quality|good\s+for|career|future|scope|salary\s+after)\b",
    re.IGNORECASE,
)

_FACULTY_QUERY_RE = re.compile(
    r"\b(faculty|professor|professors|prof|hod|hods|teacher|teachers|staff|dean|"
    r"lecturer|assistant|associate|dr\.|sir|madam|mam|who\s+teaches|principal)\b",
    re.IGNORECASE,
)


def _is_nuanced_query(question: str) -> bool:
    if _NUANCED_QUERY_RE.search(question):
        return True
    words = re.findall(r"[a-zA-Z0-9]+", question)
    return len(words) >= 8


def _is_explicit_oos(question: str, normalized: str = "") -> bool:
    padded = f" {_clean_phrase(question)} {_clean_phrase(normalized)} "
    return any(f" {w} " in padded for w in _OOS_WORDS)

_STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "do", "does", "did",
    "have", "has", "had", "can", "could", "will", "would", "shall", "should", "may", "might",
    "what", "which", "who", "whom", "whose", "when", "where", "why", "how", "tell", "me",
    "about", "give", "show", "list", "share", "please", "any", "all", "some", "there", "this",
    "that", "these", "those", "for", "from", "with", "into", "onto", "and", "or", "but", "not",
    "of", "in", "on", "at", "to", "by", "as", "it", "its", "their", "they", "you", "your",
    "my", "our", "we", "i", "available", "offered", "offer", "provide", "details", "detail",
    "information", "info", "aiems", "college", "institute", "campus", "bengaluru", "bangalore",
    "much", "many", "yeshtu", "yestu", "eshtu", "estu", "na", "bagge", "heli", "kodi",
}


def _clean_phrase(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"\bb\.?\s?e\.?(?=\s|$|[?!.,])", "be", s)
    s = re.sub(r"\bb\.?\s?tech\.?(?=\s|$|[?!.,])", "btech", s)
    s = re.sub(r"\bm\.?\s?tech\.?(?=\s|$|[?!.,])", "mtech", s)
    s = re.sub(r"\bph\.?\s?d\.?(?=\s|$|[?!.,])", "phd", s)
    s = re.sub(r"\bm\.?\s?sc\.?(?=\s|$|[?!.,])", "msc", s)
    s = re.sub(r"ai\s*&\s*ml", "aiml", s)
    s = re.sub(r"e\s*&\s*c", "ece", s)
    s = re.sub(r"t\s*&\s*p", "tpo", s)
    s = re.sub(r"wi-?fi", "wifi", s)
    s = re.sub(r"[^a-z0-9\s+]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _extract_focus_terms(text: str) -> set[str]:
    cleaned = _clean_phrase(text)
    tokens = cleaned.split()
    out: set[str] = set()
    for t in tokens:
        if t in _SHORT_DOMAIN_TOKENS:
            out.add(t)
        elif len(t) >= 3 and t not in _STOP_WORDS:
            out.add(t)
    return out


def _has_lexical_grounding(question: str, hits: list[SearchHit]) -> bool:
    """Prevents entity-biased false positives (e.g. 'AIEMS submarine on Mars') in retrieval-only mode.

    Requires at least one non-generic focus term (prefix-matched at 4+ chars for simple
    plural/stem resilience) to appear in the retrieved chunks when the question has focus terms.
    """
    focus_terms = _extract_focus_terms(question)
    if not focus_terms:
        return True
    corpus = " ".join(f"{h.chunk.title} {h.chunk.text}" for h in hits).lower()
    corpus_tokens = set(re.findall(r"[a-zA-Z0-9]+", corpus))
    for term in focus_terms:
        if term in corpus_tokens or term in corpus:
            return True
        if len(term) >= 4 and any(ct.startswith(term[:4]) for ct in corpus_tokens):
            return True
    return False


# Maps auto-synced homepage sections (`website_live_sync.txt`) to overlapping QAEntry topic IDs.
# Whenever a developer edits one of these sections in `frontend/src/homepage/homepageData.ts`,
# AURA automatically bypasses the static QA answer for those topics and reads the live edit!
_LIVE_SYNC_SECTION_TOPICS: dict[str, set[str]] = {
    "Homepage Contact & Location:": {"contact_details", "location_address", "principal"},
    "Vision (Homepage):": {"vision"},
    "Mission (Homepage):": {"mission"},
    "Why Choose AIEMS (Homepage Highlights):": {"why_choose_aiems"},
    "BVVS & About AIEMS (Homepage):": {"bvvs_trust", "about_aiems"},
}


def _extract_live_sync_section_hashes(path: Path) -> dict[str, str]:
    """Computes SHA-256 hashes for each section in `website_live_sync.txt`."""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    headers = list(_LIVE_SYNC_SECTION_TOPICS.keys()) + ["News & Updates (Homepage):"]
    out: dict[str, str] = {}
    current_header: str | None = None
    buf: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line in headers:
            if current_header in _LIVE_SYNC_SECTION_TOPICS:
                content = "\n".join(buf).strip()
                out[f"__live_sync__:{current_header}"] = hashlib.sha256(
                    content.encode("utf-8")
                ).hexdigest()
            current_header = line
            buf = []
        elif current_header is not None:
            buf.append(line)
    if current_header in _LIVE_SYNC_SECTION_TOPICS:
        content = "\n".join(buf).strip()
        out[f"__live_sync__:{current_header}"] = hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()
    return out


@dataclass
class RAGAnswer:
    answer: str
    sources: list[dict]
    mode: Literal["retrieval_only", "llm", "fallback"]
    grounded: bool
    top_score: float | None
    related_questions: list[str]


class RAGPipeline:
    def __init__(
        self,
        settings: Settings,
        embedding_provider: EmbeddingProvider | None = None,
    ):
        self.settings = settings
        self.kb_dir = Path(settings.knowledge_base_dir)
        self.homepage_data_path = (
            Path(settings.homepage_data_file) if settings.homepage_data_file else None
        )
        self.vectorstore = FaissVectorStore(Path(settings.faiss_index_dir))
        self.embedding_provider = embedding_provider or SentenceTransformerEmbeddingProvider(
            settings.embedding_model
        )
        self._vocab: set[str] = set()
        self._kb_signature: tuple = ()
        self._homepage_mtime_ns: int | None = None
        self._last_sync_check: float = 0.0
        self._baseline_hashes_path = Path(settings.faiss_index_dir) / "kb_baseline_hashes.json"
        self._baseline_hashes: dict[str, str] = {}
        self._overridden_live_topics: set[str] = set()
        self.last_official_sync: OfficialSyncResult | None = None
        # Precomputed Question Bank lookup structures for fast exact + semantic intent matching
        self._qb_exact: dict[str, QAEntry] = {}
        self._qb_token_sets: list[tuple[frozenset[str], QAEntry]] = []
        self._qb_texts: list[str] = []
        self._qb_entries: list[QAEntry] = []
        self._qb_vectors: np.ndarray | None = None
        self._build_qb_lookup()

    def _build_qb_lookup(self) -> None:
        for entry in QUESTION_BANK:
            for q in entry.questions:
                cq = _clean_phrase(q)
                if not cq:
                    continue
                self._qb_exact[cq] = entry
                toks = frozenset(cq.split())
                if toks:
                    self._qb_token_sets.append((toks, entry))
                self._qb_texts.append(cq)
                self._qb_entries.append(entry)

    def _file_sha256(self, path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def _refresh_live_sync_overrides(self) -> None:
        """Marks any QAEntry topics whose `homepageData.ts` section changed since baseline."""
        if not self._baseline_hashes:
            self._overridden_live_topics = set()
            return
        current_sections = _extract_live_sync_section_hashes(
            self.kb_dir / "website_live_sync.txt"
        )
        overridden: set[str] = set()
        for header, topic_ids in _LIVE_SYNC_SECTION_TOPICS.items():
            key = f"__live_sync__:{header}"
            base_hash = self._baseline_hashes.get(key)
            cur_hash = current_sections.get(key)
            if base_hash and cur_hash and base_hash != cur_hash:
                overridden.update(topic_ids)
        self._overridden_live_topics = overridden

    def _load_or_init_baseline_hashes(self) -> None:
        if self._baseline_hashes_path.exists():
            try:
                self._baseline_hashes = json.loads(
                    self._baseline_hashes_path.read_text(encoding="utf-8")
                )
                self._refresh_live_sync_overrides()
                return
            except Exception:
                pass
        # Snapshot initial default KB hashes so future admin/homepage edits override static QA
        hashes: dict[str, str] = {}
        if self.kb_dir.exists():
            for p in sorted(self.kb_dir.iterdir()):
                if p.is_file() and p.suffix.lower() in {".txt", ".pdf"}:
                    hashes[p.name] = self._file_sha256(p)
        hashes.update(
            _extract_live_sync_section_hashes(self.kb_dir / "website_live_sync.txt")
        )
        self._baseline_hashes = hashes
        self._overridden_live_topics = set()
        try:
            self._baseline_hashes_path.parent.mkdir(parents=True, exist_ok=True)
            self._baseline_hashes_path.write_text(json.dumps(hashes, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _is_entry_overridden(self, entry: QAEntry) -> bool:
        """True if the entry's KB file OR its homepageData.ts section changed since baseline."""
        if entry.topic_id in self._overridden_live_topics:
            return True
        if not self._baseline_hashes or entry.source_file not in self._baseline_hashes:
            # Custom test KB or newly uploaded KB -> always defer to live FAISS chunks
            return True
        target = self.kb_dir / entry.source_file
        if not target.exists():
            return True
        return self._file_sha256(target) != self._baseline_hashes[entry.source_file]

    def _ensure_qb_vectors(self) -> np.ndarray | None:
        if self._qb_vectors is not None:
            return self._qb_vectors
        if not self._qb_texts:
            return None
        try:
            self._qb_vectors = self.embedding_provider.embed_texts(self._qb_texts)
        except Exception:
            return None
        return self._qb_vectors

    def _match_question_bank(self, raw_question: str, normalized_question: str) -> QAEntry | None:
        """Matches short forms, typos, and paraphrases against QUESTION_BANK cleanly."""
        if not self._baseline_hashes:
            return None

        raw_clean = _clean_phrase(raw_question)
        norm_clean = _clean_phrase(normalized_question)
        combined_low = f" {raw_clean} {norm_clean} "

        # Guard: if query contains unrelated out-of-scope words (e.g. mars, cake, submarine), reject!
        if any(f" {w} " in combined_low for w in _OOS_WORDS):
            return None

        # Multi-part "how to reach" / directions queries should synthesize address + transport via RAG
        if _DIRECTIONS_QUERY_RE.search(raw_question) and not any(
            k in raw_clean for k in ("fee", "fees", "admission", "cutoff", "placement", "bvvs")
        ):
            return None

        def allowed(entry: QAEntry) -> bool:
            if self._is_entry_overridden(entry):
                return False
            for fk in entry.forbidden_keywords:
                if re.search(rf"\b{re.escape(fk)}\b", raw_clean) or re.search(
                    rf"\b{re.escape(fk)}\b", norm_clean
                ):
                    return False
            return True

        # 1. Exact phrase match on raw cleaned query (handles "b.e details?", "ug", "be", "cse", "hstl", etc.)
        for cand in (raw_clean, norm_clean):
            if cand in self._qb_exact and allowed(self._qb_exact[cand]):
                return self._qb_exact[cand]

        # 2. Strip generic filler ("what is", "tell me", "of", "the", "for", "aiems") and re-check exact
        raw_stripped = " ".join(
            t for t in raw_clean.split() if t in _SHORT_DOMAIN_TOKENS or (t not in _STOP_WORDS and len(t) >= 2)
        )
        norm_stripped = " ".join(
            t for t in norm_clean.split() if t in _SHORT_DOMAIN_TOKENS or (t not in _STOP_WORDS and len(t) >= 2)
        )
        for cand in (raw_stripped, norm_stripped):
            if cand and cand in self._qb_exact and allowed(self._qb_exact[cand]):
                return self._qb_exact[cand]

        # 3. Order-independent token-set match (e.g. "details be" == "be details")
        for cand_str in (raw_stripped, norm_stripped, raw_clean):
            cand_set = frozenset(cand_str.split())
            if not cand_set:
                continue
            for q_set, entry in self._qb_token_sets:
                if cand_set == q_set and allowed(entry):
                    return entry

        # 4. Semantic cosine search over all 450+ canonical question-bank variants
        q_vecs = self._ensure_qb_vectors()
        if q_vecs is None or q_vecs.size == 0:
            return None
        query_vec = self.embedding_provider.embed_texts([norm_clean or raw_clean])
        sims = q_vecs @ query_vec[0]
        order = np.argsort(sims)[::-1][:10]
        for idx in order:
            score = float(sims[idx])
            if score < 0.78:
                break
            entry = self._qb_entries[int(idx)]
            if allowed(entry):
                return entry
        return None

    @property
    def indexed_chunks(self) -> int:
        return self.vectorstore.total_chunks

    def _compute_kb_signature(self) -> tuple:
        if not self.kb_dir.exists():
            return ()
        entries = []
        for p in sorted(self.kb_dir.iterdir()):
            if p.is_file() and p.suffix.lower() in {".txt", ".pdf"}:
                stat = p.stat()
                entries.append((p.name, stat.st_mtime_ns, stat.st_size))
        return tuple(entries)

    def _refresh_vocab(self) -> None:
        texts = [f"{c.title} {c.text}" for c in self.vectorstore._chunks]
        self._vocab = build_vocab_from_texts(texts)

    def ensure_ready(self, db: Session) -> None:
        """Loads persisted FAISS index or builds it from knowledge_base/ on first startup."""
        if self.homepage_data_path and self.homepage_data_path.exists():
            sync_homepage_data_to_kb(self.homepage_data_path, self.kb_dir)
        if not self.vectorstore.load():
            self.reindex_all(db)
        else:
            indexed_files = {c.source_file for c in self.vectorstore._chunks}
            disk_files = {
                p.name
                for p in self.kb_dir.iterdir()
                if p.is_file() and p.suffix.lower() in {".txt", ".pdf"}
            } if self.kb_dir.exists() else set()
            if indexed_files != disk_files:
                self.reindex_all(db)
            else:
                self._refresh_vocab()
                self._kb_signature = self._compute_kb_signature()
                self.sync_if_changed(db)
        self._load_or_init_baseline_hashes()

    def sync_if_changed(self, db: Session, force: bool = False) -> bool:
        """Real-time sync: detects edits to homepageData.ts OR knowledge_base/*.txt|*.pdf.

        Throttled to at most one stat pass per second during normal traffic so chat stays fast;
        auto-reindexes FAISS seamlessly when a file actually changes.
        """
        now = time.monotonic()
        if not force and (now - self._last_sync_check) < 1.0:
            return False
        self._last_sync_check = now

        changed = False
        if self.homepage_data_path and self.homepage_data_path.exists():
            mtime_ns = self.homepage_data_path.stat().st_mtime_ns
            if self._homepage_mtime_ns != mtime_ns:
                self._homepage_mtime_ns = mtime_ns
                if sync_homepage_data_to_kb(self.homepage_data_path, self.kb_dir):
                    changed = True

        current_sig = self._compute_kb_signature()
        if changed or current_sig != self._kb_signature:
            self.reindex_all(db)
            self._refresh_live_sync_overrides()
            return True
        return False

    def sync_official_site(self, db: Session) -> tuple[OfficialSyncResult, int, int]:
        """Pulls latest visible text from https://aiems.edu.in/ and reindexes if changed."""
        result = sync_official_website_to_kb(
            self.kb_dir,
            urls=self.settings.official_site_url_list,
        )
        self.last_official_sync = result
        if result.changed:
            docs_count, chunks_count = self.reindex_all(db)
            return result, docs_count, chunks_count
        return result, db.query(DocumentRecord).count(), self.indexed_chunks

    def reindex_all(self, db: Session) -> tuple[int, int]:
        """Reads all .txt/.pdf files in knowledge_base/, chunks, embeds, indexes into FAISS & DB."""
        docs = load_directory(self.kb_dir)
        all_chunks: list[TextChunk] = []

        # Sync document registry in SQLite/PostgreSQL
        existing = {rec.filename: rec for rec in db.query(DocumentRecord).all()}
        seen_filenames: set[str] = set()

        for doc in docs:
            seen_filenames.add(doc.filename)
            chunks = chunk_document(
                doc,
                chunk_size=self.settings.chunk_size,
                chunk_overlap=self.settings.chunk_overlap,
            )
            all_chunks.extend(chunks)

            record = existing.get(doc.filename)
            if record is None:
                db.add(
                    DocumentRecord(
                        filename=doc.filename,
                        title=doc.title,
                        category=doc.category,
                        source_url=doc.source_url,
                        chunk_count=len(chunks),
                        updated_at=datetime.now(timezone.utc),
                    )
                )
            else:
                record.title = doc.title
                record.category = doc.category
                record.source_url = doc.source_url
                record.chunk_count = len(chunks)
                record.updated_at = datetime.now(timezone.utc)

        for filename, rec in existing.items():
            if filename not in seen_filenames:
                db.delete(rec)
        db.commit()

        vectors = self.embedding_provider.embed_texts([c.text for c in all_chunks])
        self.vectorstore.rebuild(all_chunks, vectors)
        self._refresh_vocab()
        self._kb_signature = self._compute_kb_signature()
        if self.homepage_data_path and self.homepage_data_path.exists():
            self._homepage_mtime_ns = self.homepage_data_path.stat().st_mtime_ns
        return len(docs), len(all_chunks)

    def retrieve(self, question: str) -> list[SearchHit]:
        if self.vectorstore.total_chunks == 0:
            return []
        normalized = normalize_query(question, self._vocab)
        focus_terms = _extract_focus_terms(normalized)
        q_low_raw = question.lower()
        padded_low = f" {_clean_phrase(q_low_raw)} {_clean_phrase(normalized)} "
        if any(f" {w} " in padded_low for w in _OOS_WORDS):
            return []
        is_directions_query = bool(
            (_DIRECTIONS_QUERY_RE.search(q_low_raw) or _DIRECTIONS_QUERY_RE.search(normalized))
            and not any(k in q_low_raw for k in ("bvvs", "trust", "placement", "admission"))
        )

        # Anchor short campus queries with "AIEMS" only for embedding similarity
        embed_query = normalized if "aiems" in normalized.lower() else f"AIEMS {normalized}"
        query_vec = self.embedding_provider.embed_texts([embed_query])

        # Hybrid retrieval: pull broader FAISS pool, then rerank with exact term coverage
        pool_k = max(12, self.settings.top_k * 3)
        raw_hits = self.vectorstore.search(query_vec[0], top_k=pool_k)

        # Also catch chunks with exact rare-term matches (e.g. "COMEDK", "principal", "NAAC")
        # and degree-level fee chunks when a B.E. branch fee is asked (e.g. "ece fee" -> B.E. fee).
        candidate_by_id = {h.chunk.chunk_id: h for h in raw_hits}
        q_low_pre = question.lower()
        _be_terms_pre = (
            "b.e.",
            "btech",
            "engineering",
            "engg",
            "cse",
            "ise",
            "ece",
            "aiml",
            "mech",
            "mechanical",
            "civil",
        )
        wants_be_fee = (
            "fee" in q_low_pre
            and any(t in q_low_pre for t in _be_terms_pre)
            and not any(x in q_low_pre for x in ("mba", "mtech", "m.tech", "diploma", "polytechnic"))
        )
        if focus_terms:
            for chunk in self.vectorstore._chunks:
                existing = candidate_by_id.get(chunk.chunk_id)
                if is_directions_query and chunk.source_file in {
                    "location_and_contact.txt",
                    "transportation.txt",
                }:
                    if existing is None or existing.score < 0.50:
                        candidate_by_id[chunk.chunk_id] = SearchHit(chunk=chunk, score=0.50)
                    continue
                if existing is not None:
                    continue
                low = f"{chunk.title} {chunk.text}".lower()
                toks = set(re.findall(r"[a-z0-9]+", low))
                matched = sum(1 for t in focus_terms if t in toks or (len(t) >= 4 and t in low))
                if matched > 0 or (wants_be_fee and "1,21,610" in low):
                    candidate_by_id[chunk.chunk_id] = SearchHit(chunk=chunk, score=0.40)

        scored: list[tuple[float, SearchHit]] = []
        for hit in candidate_by_id.values():
            low = f"{hit.chunk.title} {hit.chunk.text}".lower()
            toks = set(re.findall(r"[a-z0-9]+", low))

            # Count matching focus terms (with simple plural/stem match)
            matched_terms = 0
            for term in focus_terms:
                if (
                    term in toks
                    or (term.endswith("s") and len(term) >= 4 and term[:-1] in toks)
                    or (len(term) >= 4 and any(ct.startswith(term[:4]) for ct in toks))
                ):
                    matched_terms += 1

            # Lexical coverage ratio (0..1)
            coverage = matched_terms / len(focus_terms) if focus_terms else 0.0

            # Degree precision alignment so B.E. fee picks Admissions B.E. chunk over MBA
            bonus = 0.0
            q_low = question.lower()
            if "fee" in q_low and ("rs " in low or "fee structure" in low):
                bonus += 0.28
            _be_terms = (
                "b.e.",
                "btech",
                "engineering",
                "engg",
                "cse",
                "ise",
                "ece",
                "aiml",
                "mech",
                "mechanical",
                "civil",
            )
            if (
                "fee" in q_low
                and any(t in q_low for t in _be_terms)
                and not any(x in q_low for x in ("mba", "mtech", "m.tech", "diploma", "polytechnic"))
                and "1,21,610" in low
            ):
                bonus += 0.45
            if "fee" in q_low and "mba" in q_low and "68,560" in low:
                bonus += 0.45
            if "fee" in q_low and "note on fees & policy" in low and "rs " not in low:
                bonus -= 0.25
            if "comedk" in q_low and "comedk" in low:
                bonus += 0.20
            if "kcet" in q_low and "e168" in low:
                bonus += 0.20
            if "principal" in q_low and "principal" in low:
                bonus += 0.22
            if "girl" in q_low and "girls' hostel rules" in low:
                bonus += 0.25
            if "boy" in q_low and "boys' hostel rules" in low:
                bonus += 0.25
            if "naac" in q_low and "b++" in low:
                bonus += 0.20
            if "intake" in q_low and "approved intake" in low:
                bonus += 0.18
            # Prioritize freshly edited homepage live-sync content over older static KB files
            if self._overridden_live_topics and hit.chunk.source_file == "website_live_sync.txt":
                bonus += 0.35
            # Keep raw scraped official-site menu dumps from outranking clean curated KB docs
            if hit.chunk.source_file == "official_site_live_sync.txt":
                bonus -= 0.18
            # Directions / "how to reach" queries should combine official address + bus/shuttle/transit
            if is_directions_query:
                if hit.chunk.source_file == "location_and_contact.txt" and "official address" in low:
                    bonus += 0.55
                elif hit.chunk.source_file == "transportation.txt":
                    bonus += 0.55
                elif hit.chunk.source_file in {"about_aiems.txt", "admissions_and_scholarships.txt"}:
                    bonus -= 0.25

            hybrid_score = min(1.0, hit.score + coverage * 0.28 + bonus)

            # Gate out weak / unrelated chunks honestly
            if hit.score >= self.settings.min_similarity_score:
                scored.append((hybrid_score, SearchHit(chunk=hit.chunk, score=hybrid_score)))
            elif (matched_terms >= 1 and (bonus > 0 or coverage >= 0.5) and hit.score >= 0.34) or (
                wants_be_fee and "1,21,610" in low
            ):
                scored.append((hybrid_score, SearchHit(chunk=hit.chunk, score=hybrid_score)))

        if not scored:
            return []

        scored.sort(key=lambda pair: pair[0], reverse=True)
        top_hits = [pair[1] for pair in scored[: self.settings.top_k]]

        # Ensure multi-source synthesis for directions queries (address + bus/shuttle/transit)
        if is_directions_query:
            ordered_dir: list[SearchHit] = []
            seen_ids: set[str] = set()
            # 1. Official Address chunk from location_and_contact.txt
            addr_hit = next(
                (
                    pair[1]
                    for pair in scored
                    if pair[1].chunk.source_file == "location_and_contact.txt"
                    and "official address" in pair[1].chunk.text.lower()
                ),
                None,
            ) or next(
                (
                    pair[1]
                    for pair in scored
                    if pair[1].chunk.source_file == "location_and_contact.txt"
                ),
                None,
            )
            if addr_hit is not None:
                ordered_dir.append(addr_hit)
                seen_ids.add(addr_hit.chunk.chunk_id)
            # 2. All transportation.txt chunks (routes, Bidadi shuttle, train/KSRTC/BMTC)
            for pair in scored:
                hit = pair[1]
                if hit.chunk.source_file == "transportation.txt" and hit.chunk.chunk_id not in seen_ids:
                    ordered_dir.append(hit)
                    seen_ids.add(hit.chunk.chunk_id)
                    if len(ordered_dir) >= self.settings.top_k:
                        break
            # 3. Fill remaining slots with top scored hits
            for pair in scored:
                hit = pair[1]
                if hit.chunk.chunk_id not in seen_ids:
                    ordered_dir.append(hit)
                    seen_ids.add(hit.chunk.chunk_id)
                    if len(ordered_dir) >= self.settings.top_k:
                        break
            if ordered_dir:
                top_hits = ordered_dir

        # Final lexical grounding guard so "AIEMS submarine on Mars" is ALWAYS rejected
        if not _has_lexical_grounding(normalized, top_hits):
            return []

        return top_hits

    def _match_custom_qa(
        self, raw_question: str, normalized_question: str, db: Session | None
    ) -> RAGAnswer | None:
        """Matches admin-managed SQLite CustomQA entries BEFORE static QUESTION_BANK."""
        if db is None:
            return None
        try:
            rows = db.query(CustomQA).order_by(CustomQA.updated_at.desc()).all()
        except Exception:
            return None
        if not rows:
            return None

        raw_clean = _clean_phrase(raw_question)
        norm_clean = _clean_phrase(normalized_question)
        raw_tokens = set(raw_clean.split()) - _STOP_WORDS
        norm_tokens = set(norm_clean.split()) - _STOP_WORDS

        best_row: CustomQA | None = None
        best_score = 0.0

        for row in rows:
            triggers = [
                _clean_phrase(part)
                for part in re.split(r"[,\n;]+", row.question_triggers)
                if part.strip()
            ]
            for trig in triggers:
                if not trig:
                    continue
                if trig == raw_clean or trig == norm_clean:
                    best_row = row
                    best_score = 1.0
                    break
                trig_tokens = set(trig.split()) - _STOP_WORDS
                if trig_tokens and (trig_tokens == raw_tokens or trig_tokens == norm_tokens):
                    if 0.95 > best_score:
                        best_row = row
                        best_score = 0.95
                elif len(trig_tokens) >= 2:
                    overlap = len(trig_tokens & (raw_tokens | norm_tokens)) / len(trig_tokens)
                    if overlap >= 0.8 and overlap > best_score:
                        best_row = row
                        best_score = overlap
            if best_score == 1.0:
                break

        if best_row is None:
            return None

        source_url = best_row.source_url or "https://aiems.edu.in/"
        title = f"AIEMS {best_row.category} Update"
        fake_hit = SearchHit(
            chunk=TextChunk(
                chunk_id=f"custom-qa-{best_row.id}",
                text=best_row.answer,
                title=title,
                source_file="admin_custom_qa",
                category=best_row.category,
                source_url=source_url,
            ),
            score=0.98,
        )
        return RAGAnswer(
            answer=best_row.answer,
            sources=[
                {
                    "title": title,
                    "source_file": "admin_custom_qa",
                    "source_url": source_url,
                    "category": best_row.category,
                    "excerpt": best_row.answer[:240],
                    "score": 0.98,
                }
            ],
            mode="retrieval_only",
            grounded=True,
            top_score=0.98,
            related_questions=build_related_questions(raw_question, [fake_hit]),
        )

    def _dedup_official_snapshot(self, raw: str) -> str:
        """Strips repeated navigation menu lines across scraped pages of official_site_live_sync.txt."""
        seen: set[str] = set()
        kept: list[str] = []
        for line in raw.splitlines():
            stripped = line.strip()
            if not stripped:
                if kept and kept[-1] != "":
                    kept.append("")
                continue
            key = stripped.lower()
            # Always keep page section headers like [Admissions] (https://aiems.edu.in/...)
            if stripped.startswith("[") and "](" in stripped:
                kept.append(stripped)
                continue
            if key in seen:
                continue
            seen.add(key)
            kept.append(stripped)
        return "\n".join(kept).strip()

    def _build_gemini_knowledge_context(
        self,
        question: str,
        hits: list[SearchHit],
        max_chars: int = 58_000,
    ) -> str:
        """Builds a compact official-only KB reference so Gemini connects dots across all docs.

        Includes curated knowledge_base/*.txt docs plus a deduplicated snapshot of
        official_site_live_sync.txt (from https://aiems.edu.in/), and skips large faculty
        rosters unless the user actually asks about faculty/HODs/staff/teachers/dean.
        """
        if not self.kb_dir.exists():
            return ""
        include_faculty = bool(_FACULTY_QUERY_RE.search(question))
        already_full = {h.chunk.source_file for h in hits}
        parts: list[str] = []
        used = 0

        def _priority(p: Path) -> tuple[int, str]:
            name = p.name
            if name == "official_site_live_sync.txt":
                return (2, name)
            if name in already_full:
                return (1, name)
            if name.endswith("_faculty.txt") or name == "admin_staff.txt":
                return (3, name)
            return (0, name)

        for p in sorted(self.kb_dir.iterdir(), key=_priority):
            if not p.is_file() or p.suffix.lower() != ".txt":
                continue
            if (p.name.endswith("_faculty.txt") or p.name == "admin_staff.txt") and not include_faculty:
                continue
            try:
                raw = p.read_text(encoding="utf-8", errors="replace").strip()
            except Exception:
                continue
            if not raw:
                continue
            if p.name == "official_site_live_sync.txt":
                raw = self._dedup_official_snapshot(raw)
            block = f"[Doc: {p.name}]\n{raw}"
            if used + len(block) > max_chars:
                continue
            parts.append(block)
            used += len(block) + 2

        return "\n\n".join(parts)

    def _has_live_gemini(self) -> bool:
        return (
            self.settings.llm_provider.strip().lower() == "gemini"
            and bool(self.settings.llm_api_key.strip())
        )

    async def ask(
        self,
        question: str,
        history: list[dict[str, str]] | None = None,
        db: Session | None = None,
        language: str = "auto",
    ) -> RAGAnswer:
        reply_lang, stripped_question, is_pure_lang_switch = detect_reply_language(
            question, requested=language
        )
        # If the user just typed "in kannada" / "both" / "in english", re-answer the previous question!
        query_to_resolve = stripped_question
        if is_pure_lang_switch and history:
            prev_user = next(
                (m.get("content", "").strip() for m in reversed(history) if m.get("role") == "user" and m.get("content", "").strip()),
                None,
            )
            if prev_user:
                _, prev_clean, _ = detect_reply_language(prev_user, requested="en")
                query_to_resolve = prev_clean or prev_user

        effective_question, used_context = resolve_followup_query(query_to_resolve, history)
        normalized = normalize_query(effective_question, self._vocab)

        # Priority 1: Admin-managed SQLite Custom Q&A Bank (live edits, no Python change needed!)
        custom_ans = self._match_custom_qa(effective_question, normalized, db)
        if custom_ans is not None:
            if reply_lang != "en":
                translated = await translate_custom_answer(
                    custom_ans.answer, self.settings, reply_lang
                )
                custom_ans.answer = translated or format_bilingual_answer(
                    custom_ans.answer, None, reply_lang, overridden=True
                )
            return custom_ans

        # Priority 2: Verified static Question Bank (auto-yields if edited, net-downvoted, OR nuanced with Gemini!)
        rejected_prefixes = get_rejected_answers_for_query(db, question, normalized)
        use_live_ai = self._has_live_gemini()
        qa_entry = (
            None
            if (use_live_ai and _is_nuanced_query(effective_question))
            else self._match_question_bank(effective_question, normalized)
        )
        if qa_entry is not None and not is_answer_rejected(qa_entry.answer, rejected_prefixes):
            final_answer = format_bilingual_answer(
                qa_entry.answer, qa_entry.topic_id, reply_lang, overridden=False
            )
            fake_hit = SearchHit(
                chunk=TextChunk(
                    chunk_id=qa_entry.topic_id,
                    text=qa_entry.answer,
                    title=qa_entry.title,
                    source_file=qa_entry.source_file,
                    category=qa_entry.category,
                    source_url=qa_entry.source_url,
                ),
                score=0.95,
            )
            sources = [
                {
                    "title": qa_entry.title,
                    "source_file": qa_entry.source_file,
                    "source_url": qa_entry.source_url,
                    "category": qa_entry.category,
                    "excerpt": qa_entry.answer[:240],
                    "score": 0.95,
                }
            ]
            return RAGAnswer(
                answer=final_answer,
                sources=sources,
                mode="retrieval_only",
                grounded=True,
                top_score=0.95,
                related_questions=build_related_questions(
                    effective_question, [fake_hit], history
                ),
            )

        hits = self.retrieve(effective_question)
        is_oos = _is_explicit_oos(effective_question, normalized)
        kb_reference = (
            self._build_gemini_knowledge_context(effective_question, hits)
            if (use_live_ai and not is_oos)
            else ""
        )
        if not hits and not kb_reference:
            fallback_en = (
                "I don't have information on that right now.\n\n"
                "Please check https://aiems.edu.in/ or contact the college office directly:\n"
                "- **Phone:** +91 9036568150, +91 9141201831\n"
                "- **Email:** principal@aiems.edu.in"
            )
            return RAGAnswer(
                answer=format_bilingual_answer(fallback_en, "__fallback__", reply_lang),
                sources=[],
                mode="fallback",
                grounded=False,
                top_score=None,
                related_questions=build_related_questions(effective_question, [], history),
            )

        answer_text, mode_used = await generate_llm_answer(
            effective_question,
            hits,
            self.settings,
            history=history if used_context or history else None,
            language=reply_lang,
            kb_reference=kb_reference,
        )
        if mode_used == "retrieval_only" and not hits:
            fallback_en = (
                "I don't have information on that right now.\n\n"
                "Please check https://aiems.edu.in/ or contact the college office directly:\n"
                "- **Phone:** +91 9036568150, +91 9141201831\n"
                "- **Email:** principal@aiems.edu.in"
            )
            return RAGAnswer(
                answer=format_bilingual_answer(fallback_en, "__fallback__", reply_lang),
                sources=[],
                mode="fallback",
                grounded=False,
                top_score=None,
                related_questions=build_related_questions(effective_question, [], history),
            )
        if mode_used == "retrieval_only" and reply_lang != "en":
            answer_text = format_bilingual_answer(
                answer_text, None, reply_lang, overridden=True
            )
        sources = (
            [
                {
                    "title": hit.chunk.title,
                    "source_file": hit.chunk.source_file,
                    "source_url": hit.chunk.source_url,
                    "category": hit.chunk.category,
                    "excerpt": (
                        hit.chunk.text
                        if len(hit.chunk.text) <= 240
                        else hit.chunk.text[:237].rsplit(" ", 1)[0] + "..."
                    ),
                    "score": round(hit.score, 4),
                }
                for hit in hits
            ]
            if hits
            else [
                {
                    "title": "AIEMS Official Knowledge Base",
                    "source_file": "knowledge_base",
                    "source_url": "https://aiems.edu.in/",
                    "category": "General",
                    "excerpt": "Synthesized from verified AIEMS college documents.",
                    "score": 0.5,
                }
            ]
        )
        return RAGAnswer(
            answer=answer_text,
            sources=sources,
            mode=mode_used,  # type: ignore[arg-type]
            grounded=True,
            top_score=round(hits[0].score, 4) if hits else None,
            related_questions=build_related_questions(effective_question, hits, history),
        )

    async def prepare_stream(
        self,
        question: str,
        history: list[dict[str, str]] | None = None,
        db: Session | None = None,
        language: str = "auto",
    ) -> tuple[RAGAnswer | None, dict | None]:
        """Returns (final_answer, None) for fast-path/retrieval_only OR (None, stream_ctx) for live Gemini SSE."""
        provider = self.settings.llm_provider.strip().lower()
        if provider != "gemini" or not self.settings.llm_api_key.strip():
            return await self.ask(question, history=history, db=db, language=language), None

        reply_lang, stripped_question, is_pure_lang_switch = detect_reply_language(
            question, requested=language
        )
        query_to_resolve = stripped_question
        if is_pure_lang_switch and history:
            prev_user = next(
                (
                    m.get("content", "").strip()
                    for m in reversed(history)
                    if m.get("role") == "user" and m.get("content", "").strip()
                ),
                None,
            )
            if prev_user:
                _, prev_clean, _ = detect_reply_language(prev_user, requested="en")
                query_to_resolve = prev_clean or prev_user

        effective_question, used_context = resolve_followup_query(query_to_resolve, history)
        normalized = normalize_query(effective_question, self._vocab)

        # Priority 1: Admin custom Q&A
        custom_ans = self._match_custom_qa(effective_question, normalized, db)
        if custom_ans is not None:
            if reply_lang != "en":
                translated = await translate_custom_answer(
                    custom_ans.answer, self.settings, reply_lang
                )
                custom_ans.answer = translated or format_bilingual_answer(
                    custom_ans.answer, None, reply_lang, overridden=True
                )
            return custom_ans, None

        # Priority 2: Verified static Question Bank (auto-yields if edited, net-downvoted, OR nuanced with Gemini!)
        rejected_prefixes = get_rejected_answers_for_query(db, question, normalized)
        qa_entry = (
            None
            if _is_nuanced_query(effective_question)
            else self._match_question_bank(effective_question, normalized)
        )
        if qa_entry is not None and not is_answer_rejected(qa_entry.answer, rejected_prefixes):
            final_answer = format_bilingual_answer(
                qa_entry.answer, qa_entry.topic_id, reply_lang, overridden=False
            )
            fake_hit = SearchHit(
                chunk=TextChunk(
                    chunk_id=qa_entry.topic_id,
                    text=qa_entry.answer,
                    title=qa_entry.title,
                    source_file=qa_entry.source_file,
                    category=qa_entry.category,
                    source_url=qa_entry.source_url,
                ),
                score=0.95,
            )
            return (
                RAGAnswer(
                    answer=final_answer,
                    sources=[
                        {
                            "title": qa_entry.title,
                            "source_file": qa_entry.source_file,
                            "source_url": qa_entry.source_url,
                            "category": qa_entry.category,
                            "excerpt": qa_entry.answer[:240],
                            "score": 0.95,
                        }
                    ],
                    mode="retrieval_only",
                    grounded=True,
                    top_score=0.95,
                    related_questions=build_related_questions(
                        effective_question, [fake_hit], history
                    ),
                ),
                None,
            )

        hits = self.retrieve(effective_question)
        is_oos = _is_explicit_oos(effective_question, normalized)
        kb_reference = (
            self._build_gemini_knowledge_context(effective_question, hits)
            if not is_oos
            else ""
        )
        if not hits and not kb_reference:
            fallback_en = (
                "I don't have information on that right now.\n\n"
                "Please check https://aiems.edu.in/ or contact the college office directly:\n"
                "- **Phone:** +91 9036568150, +91 9141201831\n"
                "- **Email:** principal@aiems.edu.in"
            )
            return (
                RAGAnswer(
                    answer=format_bilingual_answer(fallback_en, "__fallback__", reply_lang),
                    sources=[],
                    mode="fallback",
                    grounded=False,
                    top_score=None,
                    related_questions=build_related_questions(effective_question, [], history),
                ),
                None,
            )

        sources = (
            [
                {
                    "title": hit.chunk.title,
                    "source_file": hit.chunk.source_file,
                    "source_url": hit.chunk.source_url,
                    "category": hit.chunk.category,
                    "excerpt": (
                        hit.chunk.text
                        if len(hit.chunk.text) <= 240
                        else hit.chunk.text[:237].rsplit(" ", 1)[0] + "..."
                    ),
                    "score": round(hit.score, 4),
                }
                for hit in hits
            ]
            if hits
            else [
                {
                    "title": "AIEMS Official Knowledge Base",
                    "source_file": "knowledge_base",
                    "source_url": "https://aiems.edu.in/",
                    "category": "General",
                    "excerpt": "Synthesized from verified AIEMS college documents.",
                    "score": 0.5,
                }
            ]
        )
        ctx = {
            "effective_question": effective_question,
            "hits": hits,
            "sources": sources,
            "history": history if used_context or history else None,
            "language": reply_lang,
            "top_score": round(hits[0].score, 4) if hits else None,
            "related_questions": build_related_questions(effective_question, hits, history),
            "stream_fn": lambda: stream_gemini_answer(
                effective_question,
                hits,
                self.settings,
                history=history if used_context or history else None,
                language=reply_lang,
                kb_reference=kb_reference,
            ),
        }
        return None, ctx
