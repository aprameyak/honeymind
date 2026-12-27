#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from experiments.adversarial import run  # noqa: E402


def main() -> None:
    report = run()
    (ROOT / "datasets" / "adversarial_report.json").write_text(json.dumps(report, indent=2) + "\n")
    for name, stats in report["summary"].items():
        print(f"{name:34s} {stats['mean']:.3f} ± {stats['std']:.3f}")
    for name, stats in report["comparisons"].items():
        print(f"{name}: diff={stats['mean_difference']:+.3f} p={stats['wilcoxon_p']:.4f}")


if __name__ == "__main__":
    main()
