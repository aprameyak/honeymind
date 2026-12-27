#!/usr/bin/env python3
"""Run the model attacker against the running lab and measure engagement.

Start the lab first. Usage: run_live_trials.py <static|adaptive> <sessions>
"""

from __future__ import annotations

import asyncio
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

from actors.llm import llm_agent  # noqa: E402
from experiments.generated_sessions import generate_labeled_sessions  # noqa: E402
from ml.classification.actor import ActorClassifier  # noqa: E402
from ml.classification.learned import LearnedActorClassifier  # noqa: E402
from ml.features.extractor import SECRET_PATHS, extract_features, normalize_action  # noqa: E402


async def session(choose, client) -> dict:
    stamps = []

    def timed(history):
        command = choose(history)
        stamps.append(datetime.now(timezone.utc))
        return command

    started = time.perf_counter()
    start = datetime.now(timezone.utc)
    history = await llm_agent.run(timed, client, int(os.getenv("AGENT_MAX_STEPS", "12")))
    seconds = time.perf_counter() - started
    # The decoy omits the strategy when it answers without the backend; such a session measures nothing.
    if any(h["strategy"] is None for h in history):
        raise SystemExit("backend did not answer a command; discarding this run")
    events = [{"timestamp": start, "action_type": "auth", "action": "login user=deploy", "session_depth": 0}]
    events += [
        {"timestamp": t, "action_type": "command", "action": h["command"], "session_depth": i}
        for i, (t, h) in enumerate(zip(stamps, history), 1)
    ]
    return {
        "commands": len(history),
        "unique_commands": len({h["command"] for h in history}),
        "seconds": seconds,
        "decoy_hits": sum(any(s.lower() in h["command"].lower() for s in SECRET_PATHS) for h in history),
        "events": events,
    }


async def main() -> None:
    mode, count = sys.argv[1], int(sys.argv[2])
    choose = llm_agent.model_chooser(
        os.getenv("LLM_BASE_URL") or "http://localhost:11434/v1",
        os.getenv("LLM_MODEL") or "qwen3.5:9b",
        os.getenv("LLM_API_KEY", ""),
        os.getenv("LLM_REASONING_EFFORT", "none"),
    )
    async with httpx.AsyncClient(timeout=120.0) as client:
        rows = [await session(choose, client) for _ in range(count)]
    learned = LearnedActorClassifier().fit(generate_labeled_sessions()).predict(rows)
    for row, label in zip(rows, learned):
        events = row.pop("events")
        semantic = [normalize_action(e["action"], e["action_type"]) for e in events]
        row["rules_label"] = ActorClassifier().classify(extract_features(events), semantic).label
        row["learned_label"] = str(label)
        row["events"] = [{**e, "timestamp": (e["timestamp"] - events[0]["timestamp"]).total_seconds()} for e in events]
    means = {k: statistics.mean(r[k] for r in rows) for k in ("commands", "unique_commands", "seconds", "decoy_hits")}
    model = (os.getenv("LLM_MODEL") or "qwen3.5:9b").split(":")[0]
    out = ROOT / "datasets" / f"live_trials_{model}_{mode}.json"
    out.write_text(json.dumps({"mode": mode, "model": model, "sessions": rows, "means": means}, indent=2) + "\n")
    print(mode, json.dumps(means), [r["rules_label"] for r in rows], [r["learned_label"] for r in rows])


if __name__ == "__main__":
    asyncio.run(main())
