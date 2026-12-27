"""Detect stored embeddings that no longer match the text they were computed from."""

from __future__ import annotations

import numpy as np

from ml.embeddings.service import EmbeddingProvider


def find_tampered(
    records: list[tuple[str, str, list[float]]], provider: EmbeddingProvider, threshold: float = 0.999
) -> list[str]:
    """records are (id, source text, stored vector). Returns the ids whose vector fails re-embedding."""
    tampered = []
    for record_id, text, stored in records:
        fresh = np.asarray(provider.embed(text), dtype=np.float64)
        vector = np.asarray(stored, dtype=np.float64)
        scale = np.linalg.norm(fresh) * np.linalg.norm(vector)
        if vector.shape != fresh.shape or not scale > 0 or float(fresh @ vector) / scale < threshold:
            tampered.append(record_id)
    return tampered
