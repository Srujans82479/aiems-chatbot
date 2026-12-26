import threading
from abc import ABC, abstractmethod

import numpy as np


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """Returns L2-normalized float32 embeddings of shape (n, dim)."""


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    """Loads `all-MiniLM-L6-v2` preferring local cache to avoid slow network checks."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._lock = threading.Lock()

    def _get_model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    from sentence_transformers import SentenceTransformer

                    try:
                        # Instant offline load when already cached (skips slow HF Hub HTTP pings)
                        self._model = SentenceTransformer(self.model_name, local_files_only=True)
                    except Exception:
                        self._model = SentenceTransformer(self.model_name)
        return self._model

    def warmup(self) -> None:
        self._get_model()
        # Run one tiny dummy encode so PyTorch CPU kernels are initialized before real traffic
        self.embed_texts(["AIEMS"])

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        model = self._get_model()
        vectors = model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)
