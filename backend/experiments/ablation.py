"""Which session representation detects model attackers, and which survives a poisoning flood."""

from __future__ import annotations

import random
from typing import Any, Callable

import numpy as np
from sklearn.ensemble import RandomForestClassifier

from experiments.generated_sessions import generate_labeled_sessions
from ml.anomaly.detector import AnomalyDetector
from ml.classification.learned import _row_vector, recorded_agent_sessions
from ml.embeddings.service import EmbeddingProvider
from ml.security.quarantine import find_suspicious

AGENT = "SIMULATED_LLM_AGENT"
MODELS = ["qwen3.5", "llama3.2"]
THRESHOLDS = [0.8, 0.85, 0.9, 0.93, 0.95, 0.97, 0.98, 0.99, 0.995]
Represent = Callable[[list[dict[str, Any]]], np.ndarray]


def representations(providers: dict[str, EmbeddingProvider]) -> dict[str, Represent]:
    def behavior(rows):
        return np.array([_row_vector(r) for r in rows])

    def text(provider):
        return lambda rows: np.array([provider.embed(" ; ".join(e["action"] for e in r["events"])) for r in rows])

    out = {"behavior": behavior}
    for name, provider in providers.items():
        out[name] = text(provider)
        out[f"behavior+{name}"] = lambda rows, t=out[name]: np.hstack([behavior(rows), t(rows)])
    return out


def _interval(values: np.ndarray, rounds: int = 2000) -> dict[str, float]:
    """95% bootstrap interval over test sessions, after averaging each session over the seeds."""
    rng = np.random.default_rng(0)
    means = rng.choice(values, (rounds, len(values))).mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return {"mean": float(values.mean()), "low": float(low), "high": float(high)}


def detection(represent: Represent, seeds: int) -> dict[str, dict[str, float]]:
    """Leave one model out: the tested model's sessions never appear in training."""
    out = {}
    for setup in ("generated_only", "plus_other_model"):
        hits, alarms = [], []
        for held_out in MODELS:
            test = recorded_agent_sessions(held_out)
            found = np.zeros((seeds, len(test)))
            false_alarm = []
            for seed in range(seeds):
                train = generate_labeled_sessions(seed)
                if setup == "plus_other_model":
                    train += [r for m in MODELS if m != held_out for r in recorded_agent_sessions(m)]
                forest = RandomForestClassifier(n_estimators=100, random_state=seed)
                forest.fit(represent(train), [r["label"] for r in train])
                found[seed] = forest.predict(represent(test)) == AGENT
                humans = [r for r in generate_labeled_sessions(seed + 1000) if r["label"] == "HUMAN"]
                false_alarm.append(forest.predict(represent(humans)) == AGENT)
            hits.extend(found.mean(axis=0))
            alarms.extend(np.mean(false_alarm, axis=0))
        out[setup] = {"recall": _interval(np.array(hits)), "false_positive": _interval(np.array(alarms))}
    return out


def _flood(seed: int, count: int = 40) -> list[dict[str, Any]]:
    """One model session replayed many times, each copy dressed up with its own junk commands."""
    rng = random.Random(seed)
    source = rng.choice(recorded_agent_sessions())
    rows = []
    for _ in range(count):
        junk = [{**source["events"][-1], "action": f"ls /tmp/{rng.randrange(10**9)}"} for _ in range(rng.randint(0, 6))]
        rows.append({**source, "events": source["events"] + junk})
    return rows


def _similar_to_many(matrix: np.ndarray, threshold: float, max_similar: int = 5) -> set[int]:
    matrix = matrix / np.clip(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12, None)
    groups: list[tuple[np.ndarray, list[int]]] = []
    for i, row in enumerate(matrix):
        for seed_row, members in groups:
            if float(seed_row @ row) >= threshold:
                members.append(i)
                break
        else:
            groups.append((row, [i]))
    return {i for _, members in groups for i in members[max_similar:]}


def _clean(seed: int) -> list[dict[str, Any]]:
    return [r for r in generate_labeled_sessions(seed) if r["label"] == "HUMAN"]


def _calibrate(represent: Represent, seeds: int = 3) -> float:
    """Loosest threshold that holds back no more clean traffic than the command-set rule does."""
    calibration = [_clean(5000 + s) for s in range(seeds)]
    allowed = np.mean([len(find_suspicious([r["events"] for r in c])) / len(c) for c in calibration])
    for threshold in THRESHOLDS:
        held = np.mean([len(_similar_to_many(represent(c), threshold)) / len(c) for c in calibration])
        if held <= allowed + 1e-9:
            return threshold
    return THRESHOLDS[-1]


def poisoning(represents: dict[str, Represent], seeds: int) -> dict[str, dict[str, dict[str, float]]]:
    defenses: dict[str, Callable] = {
        "unprotected": lambda rows: set(),
        "command_sets": lambda rows: set(find_suspicious([r["events"] for r in rows])),
    }
    for name, represent in represents.items():
        threshold = _calibrate(represent)
        defenses[f"similar_{name}"] = lambda rows, f=represent, t=threshold: _similar_to_many(f(rows), t)

    out = {}
    behavior = represents["behavior"]
    agents = behavior(recorded_agent_sessions())
    for name, defense in defenses.items():
        caught, lost, flagged, alarms = [], [], [], []
        for seed in range(seeds):
            clean = _clean(seed)
            rows = clean + _flood(seed)
            held = defense(rows)
            caught.append(sum(i >= len(clean) for i in held) / (len(rows) - len(clean)))
            lost.append(sum(i < len(clean) for i in held) / len(clean))
            kept = [r for i, r in enumerate(rows) if i not in held]
            detector = AnomalyDetector(random_seed=seed).fit(behavior(kept))
            flagged.append(np.mean(detector.score_many(agents).is_anomaly))
            alarms.append(np.mean(detector.score_many(behavior(_clean(seed + 1000))).is_anomaly))
        out[name] = {
            key: _interval(np.array(values, dtype=float))
            for key, values in (
                ("poison_caught", caught),
                ("clean_held_back", lost),
                ("agents_flagged", flagged),
                ("humans_flagged", alarms),
            )
        }
    return out


def run(providers: dict[str, EmbeddingProvider], seeds: int = 10) -> dict[str, Any]:
    represents = representations(providers)
    return {
        "seeds": seeds,
        "detection": {name: detection(represent, seeds) for name, represent in represents.items()},
        "poisoning": poisoning(represents, seeds),
    }
