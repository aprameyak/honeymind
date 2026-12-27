from __future__ import annotations

import hashlib
import math
from typing import Protocol

import numpy as np

from deception.llm import post_json


class EmbeddingProvider(Protocol):
    model_name: str
    model_version: str
    dim: int

    def embed(self, text: str) -> list[float]: ...


class HashEmbeddingProvider:
    """Local deterministic embedding for offline lab use (no paid cloud)."""

    def __init__(self, dim: int = 64) -> None:
        self.model_name = "hash"
        self.model_version = "1.0.0"
        self.dim = dim

    def embed(self, text: str) -> list[float]:
        vec = np.zeros(self.dim, dtype=np.float64)
        tokens = text.lower().split()
        if not tokens:
            return vec.tolist()
        for i, tok in enumerate(tokens):
            h = hashlib.sha256(tok.encode()).digest()
            idx = int.from_bytes(h[:4], "big") % self.dim
            sign = 1.0 if h[4] % 2 == 0 else -1.0
            vec[idx] += sign * (1.0 + (i % 5) * 0.1)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()


class NeuralEmbeddingProvider:
    """Embeddings from an OpenAI-compatible endpoint, such as a local Ollama."""

    def __init__(self, model: str, base_url: str, api_key: str = "", timeout: float = 30.0) -> None:
        self.model_name = model
        self.model_version = "api"
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout
        self.dim = 0
        self._cache: dict[str, list[float]] = {}

    def embed(self, text: str) -> list[float]:
        if text not in self._cache:
            body = {"model": self.model_name, "input": text}
            payload = post_json(self.base_url, "/embeddings", body, self.api_key, self.timeout)
            vec = np.asarray(payload["data"][0]["embedding"], dtype=np.float64)
            if vec.ndim != 1 or vec.size == 0 or not np.isfinite(vec).all():
                raise ValueError(f"{self.model_name} returned an unusable embedding")
            norm = np.linalg.norm(vec)
            self._cache[text] = (vec / norm if norm > 0 else vec).tolist()
        self.dim = len(self._cache[text])
        return self._cache[text]


def build_embedding_provider(model: str, base_url: str, api_key: str = "") -> EmbeddingProvider:
    if model in ("", "hash"):
        return HashEmbeddingProvider()
    if not base_url:
        raise ValueError("EMBEDDING_MODEL needs LLM_BASE_URL; use EMBEDDING_MODEL=hash to run offline")
    return NeuralEmbeddingProvider(model, base_url, api_key)


class EmbeddingService:
    def __init__(self, provider: EmbeddingProvider | None = None) -> None:
        self.provider = provider or HashEmbeddingProvider()

    def embed_action(self, action: str) -> list[float]:
        return self.provider.embed(action)

    def embed_session(self, summary: str) -> list[float]:
        return self.provider.embed(summary)

    def hybrid(self, embedding: list[float], behavioral: list[float], emb_k: int = 32) -> list[float]:
        emb = embedding[:emb_k]
        if len(emb) < emb_k:
            emb = emb + [0.0] * (emb_k - len(emb))
        return emb + behavioral
