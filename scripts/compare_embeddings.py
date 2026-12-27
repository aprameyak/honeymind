#!/usr/bin/env python3
"""Compare hashed and neural session embeddings on the generated labeled sessions.

LLM_BASE_URL=http://localhost:11434/v1 python scripts/compare_embeddings.py nomic-embed-text
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from experiments.evaluation import hybrid_vs_single  # noqa: E402
from experiments.generated_sessions import generate_labeled_sessions  # noqa: E402
from ml.embeddings.service import EmbeddingService, build_embedding_provider  # noqa: E402


def main() -> None:
    model = sys.argv[1] if len(sys.argv) > 1 else "nomic-embed-text"
    sessions = [(row["label"], row["events"]) for row in generate_labeled_sessions()]
    base_url = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
    for name in ("hash", model):
        service = EmbeddingService(build_embedding_provider(name, base_url, os.getenv("LLM_API_KEY", "")))
        scores = hybrid_vs_single(sessions, service)
        print(name, " ".join(f"{k}={v:.3f}" for k, v in scores.items()))


if __name__ == "__main__":
    main()
