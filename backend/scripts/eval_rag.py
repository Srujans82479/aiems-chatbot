"""Lightweight RAG evaluation harness for AIEMS AURA.

Measures Question Bank hit rate, FAISS retrieval Recall@K (top-5 source file match),
out-of-scope rejection rate, and average latency without needing paid LLM calls.

Usage (from backend/):
    .\\.venv\\Scripts\\python.exe scripts/eval_rag.py
"""

import asyncio
import sys
import time
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings  # noqa: E402
from app.db.models import SessionLocal  # noqa: E402
from app.rag.pipeline import RAGPipeline  # noqa: E402

EVAL_CASES: list[tuple[str, str | None, bool]] = [
    # (question, expected_source_file_or_None_for_fallback, expected_grounded)
    ("What is the B.E. fee?", "admissions_and_scholarships.txt", True),
    ("What is the MBA fee?", "admissions_and_scholarships.txt", True),
    ("What is the KCET code?", "admissions_and_scholarships.txt", True),
    ("What is the COMEDK code?", "admissions_and_scholarships.txt", True),
    ("Who is the principal?", "location_and_contact.txt", True),
    ("Where is AIEMS located?", "location_and_contact.txt", True),
    ("What is the NAAC grade?", "about_aiems.txt", True),
    ("Tell me about placements", "placements.txt", True),
    ("What are the hostel timings?", "hostel_and_facilities.txt", True),
    ("Tell me about the library", "library.txt", True),
    ("What are the bus routes?", "transportation.txt", True),
    ("What was the cutoff rank for CSE?", "cutoffs_and_eligibility.txt", True),
    ("Who are the CSE assistant professors?", "cse_faculty.txt", True),
    ("Who is the AIML HOD?", "aiml_faculty.txt", True),
    ("List Civil engineering faculty", "civil_faculty.txt", True),
    ("Who is the ECE HOD?", "ece_faculty.txt", True),
    ("List ISE professors", "ise_faculty.txt", True),
    ("Who is the Mechanical HOD?", "mech_faculty.txt", True),
    ("Does AIEMS have a submarine on Mars?", None, False),
    ("Give me a recipe for chocolate cake", None, False),
]


async def main() -> None:
    cfg = Settings(llm_provider="retrieval_only")
    pipe = RAGPipeline(settings=cfg)
    with SessionLocal() as db:
        pipe.ensure_ready(db)

        latencies_ms: list[float] = []
        grounded_correct = 0
        recall_hits = 0
        recall_total = 0

        for question, expected_file, expected_grounded in EVAL_CASES:
            t0 = time.perf_counter()
            ans = await pipe.ask(question, db=db)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            latencies_ms.append(elapsed_ms)

            if ans.grounded == expected_grounded:
                grounded_correct += 1

            hit_ok = True
            if expected_file is not None:
                recall_total += 1
                files = [s.get("source_file") for s in ans.sources]
                hit_ok = expected_file in files
                if hit_ok:
                    recall_hits += 1

            status = "PASS" if (ans.grounded == expected_grounded and hit_ok) else "FAIL"
            top_src = ans.sources[0]["source_file"] if ans.sources else "none"
            print(f"[{status}] {elapsed_ms:6.1f} ms | src={top_src:28s} | {question}")

        # Pure FAISS retrieval Recall@5 (bypassing Question Bank)
        faiss_hits = 0
        for question, expected_file, expected_grounded in EVAL_CASES:
            if not expected_grounded or expected_file is None:
                continue
            hits = pipe.retrieve(question)
            if any(h.chunk.source_file == expected_file for h in hits):
                faiss_hits += 1

    avg_ms = sum(latencies_ms) / len(latencies_ms)
    p95_ms = sorted(latencies_ms)[int(0.95 * len(latencies_ms))]
    print("\n=== AURA RAG Evaluation Summary ===")
    print(f"Total cases           : {len(EVAL_CASES)}")
    print(f"Grounding/OOS accuracy: {grounded_correct}/{len(EVAL_CASES)} ({grounded_correct/len(EVAL_CASES)*100:.1f}%)")
    print(f"End-to-end Recall@5   : {recall_hits}/{recall_total} ({recall_hits/recall_total*100:.1f}%)")
    print(f"Pure FAISS Recall@5   : {faiss_hits}/{recall_total} ({faiss_hits/recall_total*100:.1f}%)")
    print(f"Latency avg / p95     : {avg_ms:.1f} ms / {p95_ms:.1f} ms")


if __name__ == "__main__":
    asyncio.run(main())
