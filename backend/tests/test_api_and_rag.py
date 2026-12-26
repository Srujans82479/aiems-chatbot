import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.rag.chunker import chunk_text
from app.rag.context_resolver import resolve_followup_query
from app.rag.embeddings import EmbeddingProvider
from app.rag.loader import clean_text, load_txt
from app.rag.query_normalizer import build_vocab_from_texts, normalize_query


class DeterministicTestEmbeddings(EmbeddingProvider):
    """Fast bag-of-keywords normalized embedding provider for unit tests (no model download)."""

    VOCAB = [
        "course",
        "cse",
        "mba",
        "diploma",
        "aiml",
        "admission",
        "kcet",
        "pgcet",
        "e168",
        "placement",
        "tcs",
        "package",
        "hostel",
        "transport",
        "bus",
        "library",
        "koha",
        "bidadi",
        "address",
        "principal",
        "quantum",
        "spaceship",
    ]

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        vecs = np.zeros((len(texts), len(self.VOCAB)), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            lower = text.lower()
            for col_idx, token in enumerate(self.VOCAB):
                if token in lower:
                    vecs[row_idx, col_idx] = 1.0 + lower.count(token) * 0.2
            norm = np.linalg.norm(vecs[row_idx])
            if norm > 0:
                vecs[row_idx] /= norm
        return vecs


@pytest.fixture
def test_client(tmp_path):
    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()
    (kb_dir / "courses.txt").write_text(
        "TITLE: AIEMS Courses\n"
        "CATEGORY: Academics\n"
        "SOURCE_URL: https://aiems.edu.in/admissions/\n\n"
        "AIEMS offers B.E. courses in CSE, AIML, ECE, ISE, Mechanical, and Civil. "
        "It also offers MBA and Diploma programs.",
        encoding="utf-8",
    )
    (kb_dir / "hostel.txt").write_text(
        "TITLE: Hostel and Transport\n"
        "CATEGORY: Facilities\n"
        "SOURCE_URL: https://aiems.edu.in/hostel/\n\n"
        "AIEMS provides separate boys and girls hostel blocks, bus transport up to 50 km, "
        "and a Koha automated library.",
        encoding="utf-8",
    )

    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        faiss_index_dir=str(tmp_path / "faiss_index"),
        knowledge_base_dir=str(kb_dir),
        homepage_data_file="",
        llm_provider="retrieval_only",
        admin_api_key="test-secret-key",
        min_similarity_score=0.25,
        official_site_sync_enabled=False,
    )
    app = create_app(settings=settings, embedding_provider=DeterministicTestEmbeddings())
    with TestClient(app) as client:
        yield client


def test_clean_text_and_chunking(tmp_path):
    sample = "TITLE: Sample Doc\nCATEGORY: Info\nSOURCE_URL: https://aiems.edu.in/\n\nHello   world!\r\n\r\n\r\nSecond paragraph."
    assert "   " not in clean_text(sample)

    f = tmp_path / "sample.txt"
    f.write_text(sample, encoding="utf-8")
    doc = load_txt(f)
    assert doc.title == "Sample Doc"
    assert doc.category == "Info"
    assert doc.source_url == "https://aiems.edu.in/"
    assert "Hello world!" in doc.text

    chunks = chunk_text("A" * 1200, chunk_size=500, chunk_overlap=100)
    assert len(chunks) == 3
    assert all(len(c) <= 500 for c in chunks)


def test_health_endpoint(test_client):
    resp = test_client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["documents_count"] == 2
    assert body["indexed_chunks"] >= 2
    assert body["llm_provider"] == "retrieval_only"


def test_chat_retrieves_grounded_sources_and_accepts_feedback(test_client):
    resp = test_client.post(
        "/api/chat",
        json={"question": "What hostel and bus transport facilities exist?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["grounded"] is True
    assert body["mode"] == "retrieval_only"
    assert "boys and girls hostel" in body["answer"].lower()
    assert len(body["sources"]) >= 1
    assert body["sources"][0]["title"] == "Hostel and Transport"
    assert body["sources"][0]["source_url"] == "https://aiems.edu.in/hostel/"

    fb_resp = test_client.post(
        "/api/feedback",
        json={"interaction_id": body["interaction_id"], "rating": "up", "comment": "Accurate!"},
    )
    assert fb_resp.status_code == 200
    assert fb_resp.json()["status"] == "saved"


def test_chat_handles_unavailable_information_honestly(test_client):
    resp = test_client.post(
        "/api/chat",
        json={"question": "Does AIEMS launch quantum spaceships to Mars?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["grounded"] is False
    assert body["mode"] == "fallback"
    assert body["sources"] == []
    assert "don't have information on that right now" in body["answer"].lower()


def test_chat_stream_endpoint_emits_sse_events(test_client):
    resp = test_client.post(
        "/api/chat/stream",
        json={"question": "Tell me about CSE and MBA courses"},
    )
    assert resp.status_code == 200
    text = resp.text
    assert '"type": "meta"' in text
    assert '"type": "token"' in text
    assert '"type": "done"' in text


def test_admin_endpoints_require_api_key_and_support_upload(test_client):
    unauth = test_client.get("/api/admin/documents")
    assert unauth.status_code == 401

    headers = {"X-Admin-API-Key": "test-secret-key"}
    docs_resp = test_client.get("/api/admin/documents", headers=headers)
    assert docs_resp.status_code == 200
    assert len(docs_resp.json()) == 2

    upload_resp = test_client.post(
        "/api/admin/documents",
        headers=headers,
        files={
            "file": (
                "placements.txt",
                b"TITLE: Placements\nCATEGORY: Placements\n\nTCS recruited students with 7.30 LPA package.",
                "text/plain",
            )
        },
    )
    assert upload_resp.status_code == 200
    assert upload_resp.json()["documents_indexed"] == 3

    bad_ext = test_client.post(
        "/api/admin/documents",
        headers=headers,
        files={"file": ("malware.exe", b"nope", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400


def test_query_normalizer_handles_typos_and_genz_slang():
    vocab = build_vocab_from_texts(
        [
            "AIEMS offers B.E. courses, scholarships, hostel facilities, library, transport, and placements."
        ]
    )
    assert "hostel" in normalize_query("ngl bro whr is d hstl frfr?", vocab)
    assert "placements" in normalize_query("lowkey spill the tea on plcmnts", vocab)
    assert "scholarship" in normalize_query("any skolarshp fr clg?", vocab)
    assert "courses" in normalize_query("wt r d curses in aiems", vocab)
    # Fuzzy typo correction against KB vocabulary
    assert "transport" in normalize_query("transprotation details", vocab)
    # Protected out-of-scope words must NOT be fuzzy-rewritten into college words
    assert "mars" in normalize_query("submarine campus on mars", vocab)
    assert "submarine" in normalize_query("submarine campus on mars", vocab)


def test_chat_understands_slang_and_incomplete_spelling(test_client):
    resp = test_client.post(
        "/api/chat",
        json={"question": "frfr bro whr is hstl n buss?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["grounded"] is True
    assert "boys and girls hostel" in body["answer"].lower()
    assert body["sources"][0]["title"] == "Hostel and Transport"


def test_admin_login_and_crud_lifecycle(test_client):
    # Wrong password rejected
    bad_login = test_client.post(
        "/api/admin/login",
        json={"username": "admin", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    # Valid login issues Bearer token
    login = test_client.post(
        "/api/admin/login",
        json={"username": "admin", "password": "test-secret-key"},
    )
    assert login.status_code == 200
    token = login.json()["token"]
    bearer = {"Authorization": f"Bearer {token}"}

    # Create a new note
    create_resp = test_client.post(
        "/api/admin/notes",
        headers=bearer,
        json={
            "title": "Library Timings Update",
            "category": "Library",
            "source_url": "https://aiems.edu.in/library/",
            "content": "Central library operates Monday to Saturday from 9:00 am to 7:00 pm.",
        },
    )
    assert create_resp.status_code == 200
    assert create_resp.json()["documents_indexed"] == 3

    # Read document detail back
    detail = test_client.get(
        "/api/admin/documents/library_timings_update.txt", headers=bearer
    )
    assert detail.status_code == 200
    assert detail.json()["editable"] is True
    assert "9:00 am to 7:00 pm" in detail.json()["content"]

    # Edit note inline
    edit_resp = test_client.put(
        "/api/admin/documents/library_timings_update.txt",
        headers=bearer,
        json={
            "title": "Library Timings Update",
            "category": "Library",
            "source_url": "https://aiems.edu.in/library/",
            "content": "Central library operates Monday to Saturday from 9:00 am to 8:00 pm during exams.",
        },
    )
    assert edit_resp.status_code == 200

    # Delete note
    del_resp = test_client.delete(
        "/api/admin/documents/library_timings_update.txt", headers=bearer
    )
    assert del_resp.status_code == 200
    assert del_resp.json()["documents_indexed"] == 2

    # Path traversal blocked
    traversal = test_client.delete("/api/admin/documents/..secret.txt", headers=bearer)
    assert traversal.status_code == 400


def test_context_resolver_follows_up_and_switches_topics():
    history = [{"role": "user", "content": "What is the fee for CSE?"}]
    q1, used1 = resolve_followup_query("intake?", history)
    assert used1 is True
    assert "cse" in q1.lower() and "intake" in q1.lower()

    q2, used2 = resolve_followup_query("and mba?", history)
    assert used2 is True
    assert "mba" in q2.lower() and "fee" in q2.lower()

    q3, used3 = resolve_followup_query("what about its code?", history)
    assert used3 is True
    assert "cse" in q3.lower() and "code" in q3.lower()

    # Switching to a brand-new standalone topic resets context cleanly
    q4, used4 = resolve_followup_query("What are the library timings?", history)
    assert used4 is False
    assert q4 == "What are the library timings?"

    # Hostel gender swap
    hostel_hist = [{"role": "user", "content": "What are the girls hostel rules?"}]
    q5, used5 = resolve_followup_query("what about boys?", hostel_hist)
    assert used5 is True
    assert "boys" in q5.lower() and "hostel" in q5.lower() and "rules" in q5.lower()

    # Multi-hop branch chain (regression test for: "fee for cse" -> "for mba?" -> "civil?")
    chain_hist = [
        {"role": "user", "content": "WT IS THE FEE FOR CSE"},
        {"role": "assistant", "content": "B.E. college fee: Rs 1,21,610."},
        {"role": "user", "content": "FOR MBA?"},
        {"role": "assistant", "content": "MBA college fee: Rs 68,560."},
    ]
    q6, used6 = resolve_followup_query("CIVIL?", chain_hist)
    assert used6 is True
    assert "civil" in q6.lower() and "fee" in q6.lower()

    # Eligibility regression test: must NEVER rewrite "eligibility" to "bus routes"!
    q7, used7 = resolve_followup_query("how about the eligibility", history)
    assert "routes" not in q7.lower()
    assert "eligibility" in q7.lower() and "cse" in q7.lower()

    q8, _ = resolve_followup_query("how about the eligibility", [])
    assert q8 == "how about the eligibility"
    assert "routes" not in q8.lower()


def test_realtime_sync_detects_homepage_and_kb_edits(tmp_path):
    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()
    homepage_ts = tmp_path / "homepageData.ts"
    homepage_ts.write_text(
        "export const SITE_INFO = { email: 'old@aiems.edu.in', phones: '+91 1111111111' };\n"
        "export const VISION_TEXT = 'Original vision statement.';\n",
        encoding="utf-8",
    )

    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'sync.db').as_posix()}",
        faiss_index_dir=str(tmp_path / "sync_index"),
        knowledge_base_dir=str(kb_dir),
        homepage_data_file=str(homepage_ts),
        llm_provider="retrieval_only",
        admin_api_key="test-secret-key",
        min_similarity_score=0.25,
        official_site_sync_enabled=False,
    )
    app = create_app(settings=settings, embedding_provider=DeterministicTestEmbeddings())
    with TestClient(app) as client:
        h1 = client.get("/api/health").json()
        assert h1["documents_count"] == 1
        assert "old@aiems.edu.in" in (kb_dir / "website_live_sync.txt").read_text(encoding="utf-8")

        # Simulate editing the website file in VS Code (bump content & mtime)
        homepage_ts.write_text(
            "export const SITE_INFO = { email: 'updated@aiems.edu.in', phones: '+91 9999999999' };\n"
            "export const VISION_TEXT = 'Updated global AI vision.';\n",
            encoding="utf-8",
        )
        # Ensure mtime differs on fast filesystems
        import os

        st = homepage_ts.stat()
        os.utime(homepage_ts, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))

        h2 = client.get("/api/health").json()
        assert h2["documents_count"] == 1
        synced = (kb_dir / "website_live_sync.txt").read_text(encoding="utf-8")
        assert "updated@aiems.edu.in" in synced
        assert "Updated global AI vision." in synced

        # Simulate editing/adding a .txt file directly in knowledge_base/
        (kb_dir / "new_notice.txt").write_text(
            "TITLE: New Notice\nCATEGORY: Events\n\nAnnual tech fest starts Monday.",
            encoding="utf-8",
        )
        h3 = client.get("/api/health").json()
        assert h3["documents_count"] == 2


def test_question_bank_matches_short_forms_and_b_e_details():
    from app.rag.pipeline import RAGPipeline

    settings = Settings(
        knowledge_base_dir=str(
            __import__("pathlib").Path(__file__).resolve().parent.parent / "knowledge_base"
        ),
        faiss_index_dir=str(
            __import__("pathlib").Path(__file__).resolve().parent.parent / "data" / "faiss_index"
        ),
    )
    pipe = RAGPipeline(settings=settings, embedding_provider=DeterministicTestEmbeddings())
    pipe._load_or_init_baseline_hashes()

    for query, expected_topic in [
        ("B.e details?", "be_details"),
        ("ug", "be_details"),
        ("btech", "be_details"),
        ("fee of engineering", "be_fee"),
        ("wt is the fee for cse", "be_fee"),
        ("mba feez", "mba_fee"),
        ("dip info", "diploma_details"),
        ("poly", "diploma_details"),
        ("gh rules", "girls_hostel_rules"),
        ("bh rules", "boys_hostel_rules"),
        ("lib timings", "library_timings"),
        ("tpo", "placements_overview"),
        ("pkg", "placement_packages"),
        ("ig", "social_and_links"),
        ("bvvs", "bvvs_trust"),
        ("dcet", "lateral_entry"),
        ("pbl", "best_practices"),
        ("how about the eligibility", "be_eligibility"),
        ("mba eligibility", "mba_eligibility"),
        ("mtech eligibility", "mtech_eligibility"),
        ("diploma eligibility", "diploma_eligibility"),
        ("what was the cut off rank for cs last year", "cse_cutoff"),
        ("kcet cutoff", "kcet_cutoff_all"),
        ("comedk cutoff", "comedk_cutoff"),
        ("pgcet cutoff", "pgcet_mba_cutoff"),
        ("what are my other options for a 2 lakh rank", "rank_2_lakh_options"),
    ]:
        entry = pipe._match_question_bank(query, query)
        assert entry is not None, f"No match for {query!r}"
        assert entry.topic_id == expected_topic, f"{query!r} matched {entry.topic_id}, expected {expected_topic}"

    # Out-of-scope must NEVER match the question bank
    assert pipe._match_question_bank("Does AIEMS have a submarine on Mars?", "mars submarine") is None
    assert pipe._match_question_bank("recipe for chocolate cake", "recipe for chocolate cake") is None


def test_homepage_section_edit_overrides_static_qa_and_official_sync_helpers(tmp_path, monkeypatch):
    import os

    from app.rag.official_site_sync import (
        OfficialSyncResult,
        _is_allowed_url,
        extract_clean_text_from_html,
    )
    from app.rag.pipeline import RAGPipeline

    # 1. HTML extractor strips scripts/nav/footer and allowlist blocks external/http URLs
    html = (
        "<html><head><script>alert(1)</script><style>body{}</style></head>"
        "<body><header><nav>Menu Home About Contact</nav></header>"
        "<main><h1>Admissions Open 2027</h1><p>New B.E. batch registrations start June 2027.</p></main>"
        "<footer>Copyright footer chrome text</footer></body></html>"
    )
    clean = extract_clean_text_from_html(html)
    assert "Admissions Open 2027" in clean
    assert "June 2027" in clean
    assert "alert(1)" not in clean
    assert "Menu Home" not in clean
    assert "Copyright footer" not in clean

    assert _is_allowed_url("https://aiems.edu.in/admissions/") is True
    assert _is_allowed_url("http://aiems.edu.in/") is False
    assert _is_allowed_url("https://evil.example.com/steal") is False

    # 2. Editing homepageData.ts Vision overrides static QA entry `vision` immediately
    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()
    (kb_dir / "about_aiems.txt").write_text(
        "TITLE: About\nCATEGORY: Info\n\nOld vision text.", encoding="utf-8"
    )
    homepage_ts = tmp_path / "homepageData.ts"
    homepage_ts.write_text(
        "export const SITE_INFO = { email: 'principal@aiems.edu.in', phones: '+91 9036568150' };\n"
        "export const VISION_TEXT = 'Original vision statement.';\n",
        encoding="utf-8",
    )

    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'override.db').as_posix()}",
        faiss_index_dir=str(tmp_path / "override_index"),
        knowledge_base_dir=str(kb_dir),
        homepage_data_file=str(homepage_ts),
        llm_provider="retrieval_only",
        admin_api_key="test-secret-key",
        min_similarity_score=0.25,
        official_site_sync_enabled=False,
    )
    app = create_app(settings=settings, embedding_provider=DeterministicTestEmbeddings())
    with TestClient(app) as client:
        pipe: RAGPipeline = app.state.rag_pipeline
        assert "vision" not in pipe._overridden_live_topics
        assert "contact_details" not in pipe._overridden_live_topics

        # Edit ONLY Vision in homepageData.ts
        homepage_ts.write_text(
            "export const SITE_INFO = { email: 'principal@aiems.edu.in', phones: '+91 9036568150' };\n"
            "export const VISION_TEXT = 'Brand new AIEMS 2027 vision statement.';\n",
            encoding="utf-8",
        )
        st = homepage_ts.stat()
        os.utime(homepage_ts, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))

        client.get("/api/health")
        assert "vision" in pipe._overridden_live_topics
        # Untouched section remains non-overridden
        assert "contact_details" not in pipe._overridden_live_topics

        # Verify POST /api/admin/sync-website triggers cleanly with mocked fetcher
        def _fake_sync(target_kb_dir, urls=None):
            (target_kb_dir / "official_site_live_sync.txt").write_text(
                "TITLE: Official AIEMS Website Live Snapshot\n"
                "CATEGORY: Official Website Sync\n"
                "SOURCE_URL: https://aiems.edu.in/\n\n"
                "Admissions open for 2027-28 batch at AIEMS.",
                encoding="utf-8",
            )
            return OfficialSyncResult(
                changed=True,
                pages_checked=1,
                pages_fetched=1,
                synced_at="2026-12-26T00:00:00+00:00",
                errors=[],
            )

        monkeypatch.setattr("app.rag.pipeline.sync_official_website_to_kb", _fake_sync)
        sync_resp = client.post(
            "/api/admin/sync-website",
            headers={"X-Admin-API-Key": "test-secret-key"},
        )
        assert sync_resp.status_code == 200
        body = sync_resp.json()
        assert body["status"] == "updated_and_indexed"
        assert body["changed"] is True
        assert body["documents_indexed"] == 3
