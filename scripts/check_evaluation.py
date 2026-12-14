#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    report = json.loads((ROOT / "datasets" / "evaluation_report.json").read_text())
    threshold = json.loads((ROOT / "datasets" / "eval_threshold.json").read_text())
    score = float(report["rq1_generated_actor_classification"]["f1_macro"])
    minimum = float(threshold["generated_f1_macro_min"])
    print(f"generated macro F1 {score:.4f} minimum {minimum:.4f}")
    if score < minimum:
        sys.exit(1)


if __name__ == "__main__":
    main()
