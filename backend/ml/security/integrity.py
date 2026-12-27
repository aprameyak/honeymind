"""Detect stored embeddings that no longer match the text they were computed from."""

from __future__ import annotations

import numpy as np

from ml.embeddings.service import EmbeddingProvider


def find_tampered(
    records: list[tuple[str, str, list[float]]], provider: EmbeddingProvider, tolerance: float = 1e-4
) -> list[str]:
    """records are (id, source text, stored vector). Returns the ids whose vector fails re-embedding."""
    tampered = []
    for record_id, text, stored in records:
        fresh = np.asarray(provider.embed(text), dtype=np.float64)
        try:
            vector = np.asarray(stored, dtype=np.float64)
        except (TypeError, ValueError):
            tampered.append(record_id)
            continue
        # allclose is False for NaN and infinity, so non-finite values are flagged too.
        if vector.shape != fresh.shape or not np.allclose(vector, fresh, rtol=0, atol=tolerance):
            tampered.append(record_id)
    return tampered
