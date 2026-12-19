import json
import threading
from dataclasses import asdict, dataclass
from pathlib import Path

import faiss
import numpy as np

from app.rag.chunker import TextChunk


@dataclass
class SearchHit:
    chunk: TextChunk
    score: float


class FaissVectorStore:
    """Persisted FAISS Inner-Product index over L2-normalized embeddings (= cosine similarity)."""

    def __init__(self, index_dir: Path):
        self.index_dir = index_dir
        self.index_path = index_dir / "index.faiss"
        self.meta_path = index_dir / "metadata.json"
        self._index: faiss.IndexFlatIP | None = None
        self._chunks: list[TextChunk] = []
        self._lock = threading.Lock()

    @property
    def total_chunks(self) -> int:
        return len(self._chunks)

    def load(self) -> bool:
        with self._lock:
            if not self.index_path.exists() or not self.meta_path.exists():
                return False
            self._index = faiss.read_index(str(self.index_path))
            raw = json.loads(self.meta_path.read_text(encoding="utf-8"))
            self._chunks = [TextChunk(**item) for item in raw]
            return True

    def rebuild(self, chunks: list[TextChunk], vectors: np.ndarray) -> None:
        with self._lock:
            self.index_dir.mkdir(parents=True, exist_ok=True)
            if not chunks or vectors.size == 0:
                self._index = None
                self._chunks = []
                if self.index_path.exists():
                    self.index_path.unlink()
                self.meta_path.write_text("[]", encoding="utf-8")
                return

            dim = vectors.shape[1]
            index = faiss.IndexFlatIP(dim)
            index.add(np.ascontiguousarray(vectors, dtype=np.float32))
            self._index = index
            self._chunks = list(chunks)

            faiss.write_index(index, str(self.index_path))
            self.meta_path.write_text(
                json.dumps([asdict(c) for c in self._chunks], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

    def search(self, query_vector: np.ndarray, top_k: int = 4) -> list[SearchHit]:
        with self._lock:
            if self._index is None or not self._chunks or query_vector.size == 0:
                return []
            k = min(top_k, len(self._chunks))
            q = np.ascontiguousarray(query_vector.reshape(1, -1), dtype=np.float32)
            scores, indices = self._index.search(q, k)

            hits: list[SearchHit] = []
            for raw_score, idx in zip(scores[0], indices[0], strict=True):
                if idx < 0 or idx >= len(self._chunks):
                    continue
                # Clamp cosine similarity to [0, 1] for clean UI display
                score = float(max(0.0, min(1.0, raw_score)))
                hits.append(SearchHit(chunk=self._chunks[idx], score=score))
            return hits
