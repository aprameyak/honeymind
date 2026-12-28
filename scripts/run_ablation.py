#!/usr/bin/env python3
"""Compare behavior, hashed, neural and combined features, with and without poisoning protection.

LLM_BASE_URL=http://localhost:11434/v1 python scripts/run_ablation.py nomic-embed-text
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from experiments.ablation import run  # noqa: E402
from ml.embeddings.service import HashEmbeddingProvider, build_embedding_provider  # noqa: E402


def main() -> None:
    providers = {"hash": HashEmbeddingProvider()}
    if len(sys.argv) > 1:
        base_url = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
        providers["neural"] = build_embedding_provider(sys.argv[1], base_url, os.getenv("LLM_API_KEY", ""))
    report = run(providers)
    (ROOT / "datasets" / "ablation_report.json").write_text(json.dumps(report, indent=2) + "\n")
    for section in ("detection", "poisoning"):
        print(f"\n{section}")
        for name, rows in report[section].items():
            for key, value in rows.items():
                stats = value if "mean" not in value else {"": value}
                line = "  ".join(f"{k} {v['mean']:.2f} [{v['low']:.2f}, {v['high']:.2f}]" for k, v in stats.items())
                print(f"{name:28s} {key:18s} {line}")


if __name__ == "__main__":
    main()
