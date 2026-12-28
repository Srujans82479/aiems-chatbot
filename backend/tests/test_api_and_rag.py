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
        rate_limit_enabled=False,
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
        rate_limit_enabled=False,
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
        ("cse faculty", "cse_faculty"),
        ("cse hod", "cse_hod"),
        ("asst professors?", "cse_assistant_professors"),
        ("professors?", "cse_professors"),
        ("non teaching staff", "cse_non_teaching"),
        ("aiml faculty", "aiml_faculty"),
        ("aiml hod", "aiml_hod"),
        ("aiml asst professors", "aiml_assistant_professors"),
        ("aiml professors", "aiml_professors"),
        ("aiml non teaching staff", "aiml_non_teaching"),
        ("civil faculty", "civil_faculty"),
        ("civil hod", "civil_hod"),
        ("civil asst professors", "civil_assistant_professors"),
        ("civil professors", "civil_professors"),
        ("civil non teaching", "civil_non_teaching"),
        ("ece faculty", "ece_faculty"),
        ("ece hod", "ece_hod"),
        ("ece asst professors", "ece_assistant_professors"),
        ("ece professors", "ece_professors"),
        ("ece non teaching", "ece_non_teaching"),
        ("ise faculty", "ise_faculty"),
        ("ise hod", "ise_hod"),
        ("ise asst professors", "ise_assistant_professors"),
        ("ise professors", "ise_professors"),
        ("ise non teaching", "ise_non_teaching"),
        ("mech faculty", "mech_faculty"),
        ("mech hod", "mech_hod"),
        ("mech asst professors", "mech_assistant_professors"),
        ("mech professors", "mech_professors"),
        ("mech non teaching", "mech_non_teaching"),
        ("hods", "hods"),
        ("mba faculty", "mba_faculty"),
        ("mba hod", "mba_hod"),
        ("basic science faculty", "basic_science_faculty"),
        ("admin staff", "admin_staff"),
        ("dean of academics", "dean_academics"),
        ("who is the dean?", "dean_academics"),
    ]:
        entry = pipe._match_question_bank(query, query)
        assert entry is not None, f"No match for {query!r}"
        assert entry.topic_id == expected_topic, f"{query!r} matched {entry.topic_id}, expected {expected_topic}"

    # Verify zero phone numbers leak in any faculty/HOD/staff entry
    import re
    for entry in pipe._qb_entries:
        if entry.topic_id in {"hods", "admin_staff", "dean_academics"} or entry.topic_id.endswith(("_faculty", "_hod", "_assistant_professors", "_professors", "_non_teaching")):
            assert not re.search(r"\+?91[\s-]?\d{5}|\b\d{10}\b", entry.answer), (
                f"Phone number leaked in {entry.topic_id}: {entry.answer}"
            )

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
        rate_limit_enabled=False,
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


def test_admin_analytics_custom_qa_and_rate_limiting(tmp_path):
    from app.core.rate_limit import reset_rate_limits

    reset_rate_limits()
    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()
    (kb_dir / "hostel.txt").write_text(
        "TITLE: Hostel\nCATEGORY: Hostel\n\nSeparate boys and girls hostels exist.",
        encoding="utf-8",
    )
    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'feat.db').as_posix()}",
        faiss_index_dir=str(tmp_path / "feat_index"),
        knowledge_base_dir=str(kb_dir),
        homepage_data_file="",
        llm_provider="retrieval_only",
        admin_api_key="test-secret-key",
        min_similarity_score=0.25,
        official_site_sync_enabled=False,
        rate_limit_enabled=True,
        rate_limit_login_per_minute=2,
        rate_limit_chat_per_minute=50,
    )
    headers = {"X-Admin-API-Key": "test-secret-key"}
    app = create_app(settings=settings, embedding_provider=DeterministicTestEmbeddings())
    with TestClient(app) as client:
        # 1. Grounded + unanswered chats + feedback
        r1 = client.post("/api/chat", json={"question": "Tell me about hostel"})
        assert r1.status_code == 200 and r1.json()["grounded"] is True
        client.post(
            "/api/feedback",
            json={"interaction_id": r1.json()["interaction_id"], "rating": "up"},
        )
        r2 = client.post("/api/chat", json={"question": "What is the cafeteria pizza menu today?"})
        assert r2.status_code == 200 and r2.json()["grounded"] is False

        # 2. Analytics reports exact totals + unanswered question
        an = client.get("/api/admin/analytics", headers=headers)
        assert an.status_code == 200
        stats = an.json()
        assert stats["total_chats"] == 2
        assert stats["grounded_count"] == 1
        assert stats["fallback_count"] == 1
        assert stats["feedback_up"] == 1
        assert stats["unanswered_questions"][0]["question"] == "What is the cafeteria pizza menu today?"

        # 3. Admin adds custom Q&A in SQLite -> AURA immediately answers it!
        qa_create = client.post(
            "/api/admin/qa",
            headers=headers,
            json={
                "question_triggers": "cafeteria pizza menu, what is the cafeteria pizza menu today",
                "answer": "Cafeteria serves fresh snacks, tea, and meals daily.",
                "category": "Hostel",
                "source_url": "https://aiems.edu.in/hostel/",
            },
        )
        assert qa_create.status_code == 200
        qa_id = qa_create.json()["id"]

        r3 = client.post("/api/chat", json={"question": "What is the cafeteria pizza menu today?"})
        assert r3.status_code == 200
        assert r3.json()["grounded"] is True
        assert "fresh snacks" in r3.json()["answer"].lower()

        # 4. Update & delete custom Q&A
        assert client.put(
            f"/api/admin/qa/{qa_id}",
            headers=headers,
            json={
                "question_triggers": "hostel mess menu",
                "answer": "Updated mess schedule: 7:30 am breakfast.",
                "category": "Hostel",
            },
        ).status_code == 200
        assert client.delete(f"/api/admin/qa/{qa_id}", headers=headers).status_code == 200

        # 5. Rate limiter blocks 3rd login attempt within 1 minute
        assert client.post("/api/admin/login", json={"username": "admin", "password": "x"}).status_code == 401
        assert client.post("/api/admin/login", json={"username": "admin", "password": "x"}).status_code == 401
        blocked = client.post("/api/admin/login", json={"username": "admin", "password": "x"})
        assert blocked.status_code == 429
    reset_rate_limits()


def test_transliterated_kannada_and_hindi_normalization():
    vocab = build_vocab_from_texts(["AIEMS offers B.E. fees, hostel, bus transport, and admissions."])
    assert "fees" in normalize_query("cse fees eshtu", vocab)
    assert "hostel" in normalize_query("hostel ellide", vocab)
    assert "bus" in normalize_query("bus ideya", vocab)
    assert "fees" in normalize_query("mba shulka eshtu", vocab)
    assert "where" in normalize_query("hostel kahan hai", vocab)
    # Kannada & Hindi Unicode script voice transcripts
    kn = normalize_query("ಸಿಎಸ್‌ಇ ಶುಲ್ಕ ಎಷ್ಟು", vocab).lower()
    assert "cse" in kn and "fees" in kn and "mechanical" not in kn
    hi = normalize_query("हॉस्टल कहाँ है", vocab).lower()
    assert "hostel" in hi and "where" in hi


def test_kannada_and_bilingual_reply_detection_and_formatting():
    from app.rag.kannada_support import detect_reply_language, format_bilingual_answer

    # Language request detection
    lang1, q1, sw1 = detect_reply_language("cse fee in kannada")
    assert lang1 == "kn" and "cse fee" in q1.lower() and sw1 is False

    lang2, q2, sw2 = detect_reply_language("cse fee in kannada and english")
    assert lang2 == "both" and "cse fee" in q2.lower() and sw2 is False

    lang3, _, sw3 = detect_reply_language("in kannada")
    assert lang3 == "kn" and sw3 is True

    lang4, _, sw4 = detect_reply_language("ಸಿಎಸ್‌ಇ ಶುಲ್ಕ ಎಷ್ಟು")
    assert lang4 == "kn" and sw4 is False

    # Reply toggle overrides script auto-detect (e.g. speak Kannada, request English reply)
    lang5, _, _ = detect_reply_language("ಸಿಎಸ್‌ಇ ಶುಲ್ಕ ಎಷ್ಟು", requested="en")
    assert lang5 == "en"
    lang6, _, _ = detect_reply_language("cse fee", requested="kn")
    assert lang6 == "kn"
    # Romanized Kannada (Kanglish) auto-detection & normalization regression
    lang7, _, _ = detect_reply_language("Engineering na shulka yeshtu?", requested="auto")
    assert lang7 == "kn"
    assert "fees" in normalize_query("Engineering na shulka yeshtu?").lower()

    # Verified formatting in kn, both, and en
    en_text = "The B.E. college fee is Rs 1,21,610."
    kn_out = format_bilingual_answer(en_text, "be_fee", "kn")
    assert "Rs 1,21,610" in kn_out and "ಶುಲ್ಕ" in kn_out

    both_out = format_bilingual_answer(en_text, "be_fee", "both")
    assert "**English:**" in both_out and "**ಕನ್ನಡ:**" in both_out
    assert "The B.E. college fee" in both_out and "ಶುಲ್ಕ" in both_out

    en_out = format_bilingual_answer(en_text, "be_fee", "en")
    assert en_out == en_text

    # Honest fallback when a live-edited doc has no static Kannada translation
    live_out = format_bilingual_answer("Updated notice.", None, "kn", overridden=True)
    assert "Updated notice." in live_out and "English" in live_out


def test_security_hardening_cutoffs_and_pdf_validation(tmp_path):
    from app.core.config import Settings
    from app.core.rate_limit import reset_rate_limits
    from app.core.security import create_admin_token, verify_admin_token
    from app.main import create_app

    # 1. Production guardrail refuses default dev admin key
    prod_bad = Settings(
        app_env="production",
        database_url=f"sqlite:///{(tmp_path / 'prod.db').as_posix()}",
        admin_api_key="aiems-dev-admin-key",
    )
    with pytest.raises(RuntimeError, match="default ADMIN_API_KEY"):
        create_app(settings=prod_bad, auto_index=False)

    # 2. Separate token secret works and prevents using raw password as signing key
    sec_cfg = Settings(
        app_env="production",
        database_url=f"sqlite:///{(tmp_path / 'sec.db').as_posix()}",
        admin_api_key="strong-pass-12345",
        admin_token_secret="separate-signing-secret-xyz",
        faiss_index_dir=str(tmp_path / "faiss"),
        knowledge_base_dir=str(tmp_path / "kb"),
        official_site_sync_enabled=False,
        rate_limit_enabled=True,
        rate_limit_login_per_minute=2,
        trust_proxy_headers=False,
    )
    tok, _ = create_admin_token("admin", sec_cfg)
    assert verify_admin_token(tok, sec_cfg) == "admin"

    # 3. Cutoffs API, security headers, PDF magic-byte check, and non-spoofable rate limit
    (tmp_path / "kb").mkdir(parents=True, exist_ok=True)
    app = create_app(settings=sec_cfg, embedding_provider=DeterministicTestEmbeddings(), auto_index=True)
    reset_rate_limits()
    with TestClient(app) as client:
        r_cut = client.get("/api/cutoffs")
        assert r_cut.status_code == 200
        assert r_cut.json()["college_code"] == "E168"
        assert "2025" in r_cut.json()["years"] and "2026" in r_cut.json()["years"]
        assert r_cut.headers.get("X-Content-Type-Options") == "nosniff"
        assert r_cut.headers.get("X-Frame-Options") == "DENY"

        # Fake PDF disguised with .pdf extension must be rejected (400)
        r_fake = client.post(
            "/api/admin/documents",
            headers={"X-Admin-API-Key": "strong-pass-12345"},
            files={"file": ("evil.pdf", b"not really a pdf file", "application/pdf")},
        )
        assert r_fake.status_code == 400
        assert "PDF header" in r_fake.json()["detail"]

        # Spoofing X-Forwarded-For must NOT bypass login rate limit when trust_proxy_headers=False
        for ip in ("1.1.1.1", "2.2.2.2"):
            resp = client.post(
                "/api/admin/login",
                headers={"X-Forwarded-For": ip},
                json={"username": "admin", "password": "wrong"},
            )
            assert resp.status_code == 401
        r_blocked = client.post(
            "/api/admin/login",
            headers={"X-Forwarded-For": "3.3.3.3"},
            json={"username": "admin", "password": "wrong"},
        )
        assert r_blocked.status_code == 429
    reset_rate_limits()


@pytest.mark.anyio
async def test_standalone_karnataka_variations_and_feedback_self_correction(tmp_path):
    from app.core.config import Settings
    from app.db.models import ChatInteraction, FeedbackEntry
    from app.main import _make_session_factory
    from app.rag.context_resolver import resolve_followup_query
    from app.rag.feedback_learner import get_rejected_answers_for_query, is_answer_rejected
    from app.rag.pipeline import RAGPipeline
    from app.rag.query_normalizer import normalize_query

    # 1. Context resolver must NOT hijack standalone college questions with previous MBA context
    mba_hist = [{"role": "user", "content": "mba details"}]
    for q in (
        "is this college in karnataka",
        "is aiems in bengaluru",
        "is aiems in bangalore",
        "is it private or government",
        "is this vtu affiliated",
        "is it aicte approved",
        "is there parking",
    ):
        resolved, used = resolve_followup_query(q, mba_hist)
        assert used is False and resolved == q, f"Context hijacked {q!r} -> {resolved!r}"

    # 2. Normalizer must NOT mangle valid English words like parking / guaranteed
    vocab = {"preparing", "guardians", "hostel", "placement", "transport"}
    assert "preparing" not in normalize_query("is there parking", vocab)
    assert "guardians" not in normalize_query("is placement guaranteed", vocab)

    # 3. Question bank maps Karnataka/Bengaluru/private/affiliation cleanly (never MBA or ISE!)
    kb = tmp_path / "kb"
    kb.mkdir(parents=True, exist_ok=True)
    (kb / "location_and_contact.txt").write_text(
        "TITLE: Contacts\nCATEGORY: Contact\n\nBidadi Industrial Town, Bengaluru, Karnataka - 562109.\n",
        encoding="utf-8",
    )
    (kb / "about_aiems.txt").write_text(
        "TITLE: About AIEMS\nCATEGORY: College Information\n\nPrivate co-educational college affiliated with VTU Belagavi and approved by AICTE.\n",
        encoding="utf-8",
    )
    cfg = Settings(
        database_url=f"sqlite:///{(tmp_path / 'fb.db').as_posix()}",
        faiss_index_dir=str(tmp_path / "faiss"),
        knowledge_base_dir=str(kb),
        official_site_sync_enabled=False,
        llm_provider="retrieval_only",
    )
    eng, sf = _make_session_factory(cfg.database_url)
    from app.db.models import Base
    Base.metadata.create_all(bind=eng)

    pipe = RAGPipeline(settings=cfg, embedding_provider=DeterministicTestEmbeddings())
    with sf() as db:
        pipe.ensure_ready(db)
        for q, expected in [
            ("is this college in karnataka", "location_address"),
            ("is aiems in bengaluru", "location_address"),
            ("is aiems in bangalore", "location_address"),
            ("which state is aiems in", "location_address"),
            ("is it private or government", "about_aiems"),
            ("is this vtu affiliated", "affiliation_approval"),
        ]:
            entry = pipe._match_question_bank(q, normalize_query(q, pipe._vocab))
            assert entry is not None and entry.topic_id == expected, (
                f"{q!r} matched {entry.topic_id if entry else None}, expected {expected}"
            )

        # 4. Feedback self-correction: net 👎 rejects the bad fast-path answer on the next ask!
        ans1 = await pipe.ask("is this college in karnataka", db=db)
        assert "Bidadi" in ans1.answer and "Karnataka" in ans1.answer

        inter = ChatInteraction(
            session_id="s1",
            question="is this college in karnataka",
            answer=ans1.answer,
            mode="retrieval_only",
            grounded=True,
            sources_json="[]",
        )
        db.add(inter)
        db.commit()
        db.refresh(inter)
        db.add(FeedbackEntry(interaction_id=inter.id, rating="down"))
        db.commit()

        rejected = get_rejected_answers_for_query(db, "is this college in karnataka")
        assert is_answer_rejected(ans1.answer, rejected) is True

        # 5. Kanglish fee after contact turn MUST NOT inherit "phone contact"
        contact_hist = [{"role": "user", "content": "Where is AIEMS located and how do I contact the college?"}]
        resolved_k, used_k = resolve_followup_query("MBA na shulka yenu?", contact_hist)
        assert used_k is False and resolved_k == "MBA na shulka yenu?"
        entry_loc = pipe._match_question_bank(
            "Where is AIEMS located and how do I contact the college?",
            normalize_query("Where is AIEMS located and how do I contact the college?", pipe._vocab),
        )
        assert entry_loc is not None and entry_loc.topic_id == "contact_details"


def test_admission_enquiries_capture_and_admin_only_access(tmp_path):
    from app.core.config import Settings
    from app.main import create_app

    cfg = Settings(
        database_url=f"sqlite:///{(tmp_path / 'enq.db').as_posix()}",
        admin_api_key="test-enq-admin-key",
        faiss_index_dir=str(tmp_path / "faiss"),
        knowledge_base_dir=str(tmp_path / "kb"),
        official_site_sync_enabled=False,
        rate_limit_enabled=False,
    )
    (tmp_path / "kb").mkdir(parents=True, exist_ok=True)
    app = create_app(settings=cfg, embedding_provider=DeterministicTestEmbeddings(), auto_index=True)

    with TestClient(app) as client:
        # Invalid phone rejected
        bad = client.post("/api/enquiries", json={"name": "Asha R", "phone": "123"})
        assert bad.status_code == 422

        # Valid student submission saved
        ok = client.post(
            "/api/enquiries",
            json={"name": "Asha R", "phone": "+91 98765 43210", "question": "B.E. admission fees?"},
        )
        assert ok.status_code == 201
        enq_id = ok.json()["id"]
        assert ok.json()["name"] == "Asha R"
        assert ok.json()["phone"] == "+919876543210"

        # Public cannot read saved student contact numbers!
        assert client.get("/api/admin/enquiries").status_code == 401

        # Admin can list and delete
        headers = {"X-Admin-API-Key": "test-enq-admin-key"}
        listed = client.get("/api/admin/enquiries", headers=headers)
        assert listed.status_code == 200
        assert len(listed.json()) == 1 and listed.json()[0]["name"] == "Asha R"

        deleted = client.delete(f"/api/admin/enquiries/{enq_id}", headers=headers)
        assert deleted.status_code == 200
        assert client.get("/api/admin/enquiries", headers=headers).json() == []


def test_stream_tokenizer_preserves_leading_and_standalone_spaces():
    import re

    token_re = re.compile(r"[ \t]*\S+[ \t]*|[ \t]+|\n+")
    chunks = [
        "The placement",
        " cell at AIEMS helps.",
        " ",
        "It provides",
        " training.\n\nVisit",
        " https://aiems.edu.in/",
    ]
    rebuilt = "".join(piece for chunk in chunks for piece in token_re.findall(chunk))
    assert rebuilt == "".join(chunks)
    assert "placement cell" in rebuilt
    assert "provides training" in rebuilt
    assert "Visit https://aiems.edu.in/" in rebuilt


def test_how_to_reach_synthesizes_location_and_transport(tmp_path):
    from app.core.config import Settings
    from app.main import create_app

    kb = tmp_path / "kb"
    kb.mkdir()
    (kb / "about_aiems.txt").write_text(
        "TITLE: About AIEMS\nCATEGORY: Overview\n\n"
        "BVVS has wide reach across Karnataka with 145 institutions.",
        encoding="utf-8",
    )
    (kb / "location_and_contact.txt").write_text(
        "TITLE: Contacts & Address\nCATEGORY: Contact\n"
        "SOURCE_URL: https://aiems.edu.in/contact/\n\n"
        "Official Address:\n"
        "Amruta Institute of Engineering and Management Sciences (AIEMS)\n"
        "Bidadi Industrial Town, near Toyota Kirloskar Motors Road,\n"
        "Bengaluru, Karnataka - 562109\n\n"
        "Department & Office Contacts:\n"
        "- General: principal@aiems.edu.in\n",
        encoding="utf-8",
    )
    (kb / "transportation.txt").write_text(
        "TITLE: Transportation & Shuttle\nCATEGORY: Transportation\n"
        "SOURCE_URL: https://aiems.edu.in/transportation/\n\n"
        "Bus Fleet & Routes:\n"
        "AIEMS operates buses on eight routes up to 50 km covering Kengeri and Jayanagar.\n\n"
        "Bidadi Shuttle Service:\n"
        "Regular shuttle from Bidadi Cross. Free shuttle transport from Bidadi to campus.\n\n"
        "Additional Details:\n"
        "- Well connected by train, KSRTC and BMTC public transit services.\n",
        encoding="utf-8",
    )
    cfg = Settings(
        database_url=f"sqlite:///{(tmp_path / 'reach.db').as_posix()}",
        faiss_index_dir=str(tmp_path / "faiss"),
        knowledge_base_dir=str(kb),
        homepage_data_file="",
        llm_provider="retrieval_only",
        official_site_sync_enabled=False,
        rate_limit_enabled=False,
    )
    app = create_app(settings=cfg, embedding_provider=DeterministicTestEmbeddings())
    with TestClient(app) as client:
        r = client.post("/api/chat", json={"question": "how to reach clg"})
        assert r.status_code == 200
        body = r.json()
        assert body["grounded"] is True
        ans_low = body["answer"].lower()
        assert "bidadi industrial town" in ans_low
        assert "eight routes" in ans_low
        assert "shuttle" in ans_low
        assert "ksrtc" in ans_low or "bmtc" in ans_low
        src_files = {s["source_file"] for s in body["sources"]}
        assert "location_and_contact.txt" in src_files
        assert "transportation.txt" in src_files

        # Out-of-scope "how to reach mars" must still be rejected cleanly!
        r_oos = client.post("/api/chat", json={"question": "how to reach mars"})
        assert r_oos.status_code == 200
        assert r_oos.json()["grounded"] is False


def test_dislike_reason_upserts_and_custom_qa_auto_polish(test_client):
    # 1. Dislike + reason chip updates ONE row instead of double-counting!
    r = test_client.post("/api/chat", json={"question": "What hostel facilities exist?"})
    iid = r.json()["interaction_id"]
    f1 = test_client.post("/api/feedback", json={"interaction_id": iid, "rating": "down"})
    f2 = test_client.post(
        "/api/feedback",
        json={"interaction_id": iid, "rating": "down", "comment": "Outdated"},
    )
    assert f1.json()["feedback_id"] == f2.json()["feedback_id"]

    headers = {"X-Admin-API-Key": "test-secret-key"}
    analytics = test_client.get("/api/admin/analytics", headers=headers).json()
    assert analytics["feedback_down"] == 1
    assert len(analytics["recent_feedback"]) == 1
    assert analytics["recent_feedback"][0]["comment"] == "Outdated"

    # Flipping down -> up clears the dislike count cleanly
    test_client.post("/api/feedback", json={"interaction_id": iid, "rating": "up"})
    analytics2 = test_client.get("/api/admin/analytics", headers=headers).json()
    assert analytics2["feedback_down"] == 0
    assert analytics2["feedback_up"] == 1

    # 2. Polish preview + auto-format on save turns rough admin notes into clean bullets
    polish_resp = test_client.post(
        "/api/admin/qa/polish",
        headers=headers,
        json={
            "question_triggers": "bus timing",
            "answer": "bus leaves majestic at 7.30am; fee is Rs 25,000/yr; call +91 9036568150",
        },
    )
    assert polish_resp.status_code == 200
    polished = polish_resp.json()["polished_answer"]
    assert "- Bus leaves majestic at 7.30am." in polished
    assert "- Fee is Rs 25,000/yr." in polished
    assert "- Call +91 9036568150." in polished

    save_resp = test_client.post(
        "/api/admin/qa",
        headers=headers,
        json={
            "question_triggers": "evening shuttle timing",
            "answer": "shuttle departs at 5.15pm; free from campus to bidadi cross",
            "category": "Transportation",
        },
    )
    assert save_resp.status_code == 200
    saved_ans = save_resp.json()["answer"]
    assert saved_ans.startswith("- Shuttle departs at 5.15pm.")
    assert "free from campus to bidadi cross." in saved_ans.lower()

    chat_r = test_client.post("/api/chat", json={"question": "evening shuttle timing"})
    assert chat_r.status_code == 200
    assert chat_r.json()["answer"] == saved_ans


def test_smart_gemini_context_and_nuanced_query_routing():
    from pathlib import Path

    from app.core.config import Settings
    from app.rag.pipeline import RAGPipeline, _is_explicit_oos, _is_nuanced_query

    assert _is_nuanced_query("difference between cse and ise") is True
    assert _is_nuanced_query("where can i stay during engineering") is True
    assert _is_nuanced_query("which branch is best for coding") is True
    assert _is_nuanced_query("is the campus safe for girls") is True
    assert _is_nuanced_query("cse fee") is False
    assert _is_nuanced_query("kcet code") is False
    assert _is_explicit_oos("how to reach mars") is True
    assert _is_explicit_oos("give me a cake recipe") is True
    assert _is_explicit_oos("where can i stay during engineering") is False

    kb_dir = Path(__file__).resolve().parent.parent / "knowledge_base"
    cfg = Settings(
        knowledge_base_dir=str(kb_dir),
        faiss_index_dir=str(Path(__file__).resolve().parent.parent / "data" / "faiss_index"),
        llm_provider="gemini",
        llm_api_key="dummy-key-for-test",
    )
    pipe = RAGPipeline(settings=cfg, embedding_provider=DeterministicTestEmbeddings())

    ctx_general = pipe._build_gemini_knowledge_context("where can i stay during engineering", [])
    assert "hostel_and_facilities.txt" in ctx_general
    assert "official_site_live_sync.txt" in ctx_general
    assert "CCTV surveillance" in ctx_general
    # Repeated site nav headers from official_site_live_sync.txt must be deduplicated
    assert ctx_general.count("Managing Committee of BVVS") <= 1
    # Faculty rosters excluded on non-faculty queries to stay fast & compact
    assert "cse_faculty.txt" not in ctx_general
    assert len(ctx_general) <= 58_000

    ctx_faculty = pipe._build_gemini_knowledge_context("who are the cse professors?", [])
    assert "cse_faculty.txt" in ctx_faculty
    assert len(ctx_faculty) <= 58_000
