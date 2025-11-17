# app/llm/semantic_cache.py

from __future__ import annotations

import os
import threading
from typing import Any, List, Optional, Tuple

import numpy as np

from app.llm.client import get_openai_client


# You can override this via env if needed
_EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")


def embed_text(text: str) -> np.ndarray:
    """
    Get an embedding vector for a piece of text using OpenAI embeddings.
    Returns a 1D float32 numpy array.
    """
    client = get_openai_client()
    resp = client.embeddings.create(
        model=_EMBED_MODEL,
        input=text,
    )
    vec = np.array(resp.data[0].embedding, dtype=np.float32)
    return vec


class SemanticCache:
    """
    Very simple in-memory semantic cache:
    - Stores (embedding, payload) entries
    - Query by cosine similarity
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._embs: List[np.ndarray] = []
        self._payloads: List[Any] = []

    def _cosine_sim(self, a: np.ndarray, b: np.ndarray) -> float:
        denom = (np.linalg.norm(a) * np.linalg.norm(b))
        if denom == 0:
            return 0.0
        return float(np.dot(a, b) / denom)

    def lookup(self, query_vec: np.ndarray, min_sim: float = 0.90) -> Optional[Any]:
        """
        Return the payload with highest similarity if above min_sim, else None.
        """
        with self._lock:
            if not self._embs:
                return None

            best_idx = -1
            best_sim = -1.0
            for i, e in enumerate(self._embs):
                sim = self._cosine_sim(query_vec, e)
                if sim > best_sim:
                    best_sim = sim
                    best_idx = i

            if best_idx >= 0 and best_sim >= min_sim:
                return self._payloads[best_idx]

            return None

    def add(self, vec: np.ndarray, payload: Any) -> None:
        with self._lock:
            self._embs.append(vec)
            self._payloads.append(payload)


# Singleton instance for user_needs caching
_user_needs_cache: Optional[SemanticCache] = None


def get_user_needs_cache() -> SemanticCache:
    global _user_needs_cache
    if _user_needs_cache is None:
        _user_needs_cache = SemanticCache()
    return _user_needs_cache
