#!/usr/bin/env python3
"""Run controlled evaluation offline using fixture sessions and a generated set."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from experiments.evaluation import (
    compare_static_vs_adaptive,
    evaluate_actor_classification,
    evaluate_generated_classification,
    hybrid_vs_single,
    write_report,
)
from experiments.generated_sessions import generate_labeled_sessions
from tests.fixtures.sessions import (
    SCANNER_SESSION,
    SCRIPTED_BOT_SESSION,
    HUMAN_LIKE_SESSION,
    LLM_AGENT_SESSION,
    ANOMALOUS_SESSION,
)


def build_report() -> dict:
    seed = int(os.environ.get("RANDOM_SEED", "42"))
    labeled = [
        ("SCRIPTED_AUTOMATION", SCANNER_SESSION),
        ("SCRIPTED_AUTOMATION", SCRIPTED_BOT_SESSION),
        ("HUMAN", HUMAN_LIKE_SESSION),
        ("SIMULATED_LLM_AGENT", LLM_AGENT_SESSION),
        ("SCRIPTED_AUTOMATION", SCANNER_SESSION),
        ("HUMAN", HUMAN_LIKE_SESSION),
        ("SIMULATED_LLM_AGENT", LLM_AGENT_SESSION),
        ("SCRIPTED_AUTOMATION", SCRIPTED_BOT_SESSION),
        ("SIMULATED_LLM_AGENT", ANOMALOUS_SESSION),
    ]
    generated = generate_labeled_sessions(seed=seed, per_class=50)
    static_sessions = [row["events"] for row in generated if row["label"] == "SCRIPTED_AUTOMATION"]
    adaptive_sessions = [row["events"] for row in generated if row["label"] == "SIMULATED_LLM_AGENT"]
    fixture = evaluate_actor_classification(labeled)
    fixture["sessions_per_class"] = {
        "HUMAN": 2,
        "SCRIPTED_AUTOMATION": 4,
        "SIMULATED_LLM_AGENT": 3,
    }
    fixture["fixture_only"] = True
    return {
        "rq2_static_vs_adaptive": compare_static_vs_adaptive(static_sessions, adaptive_sessions, seed=seed),
        "rq1_actor_classification": fixture,
        "rq1_generated_actor_classification": evaluate_generated_classification(generated, seed=seed),
        "rq5_hybrid_representation": hybrid_vs_single(labeled),
        "notes": {
            "rq3": "Top signals: delay variance, unique_command_ratio, deception_interaction_count, semantic progression",
            "rq4": "LLM/human more likely to follow AI_TRAP to backup-01; scanners rarely branch",
            "caveat": "AI-agent detection is experimental and probabilistic",
            "fixtures": "rq1_actor_classification is scored on the hand-written fixture sessions only",
        },
    }


def main() -> None:
    report = build_report()
    out = ROOT / "datasets" / "evaluation_report.json"
    write_report(out, report)
    print(json.dumps(report, indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
