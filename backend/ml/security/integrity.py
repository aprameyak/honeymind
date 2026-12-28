from __future__ import annotations

import numpy as np

from ml.embeddings.service import EmbeddingProvider


def find_tampered(
    records: list[tuple[str, str, list[float]]], provider: EmbeddingProvider, tolerance: float = 1e-4
) -> list[str]:
    tampered = []
    for record_id, text, stored in records:
        fresh = np.asarray(provider.embed(text), dtype=np.float64)
        try:
            vector = np.asarray(stored, dtype=np.float64)
        except (TypeError, ValueError):
            tampered.append(record_id)
            continue
        if vector.shape != fresh.shape or not np.allclose(vector, fresh, rtol=0, atol=tolerance):
            tampered.append(record_id)
    return tampered
