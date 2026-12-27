from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from sklearn.ensemble import RandomForestClassifier

from experiments.generated_sessions import generate_labeled_sessions
from ml.classification.actor import ClassificationResult
from ml.features.extractor import extract_features, normalize_action, vector_as_list

RECORDED = Path(__file__).with_name("recorded_agents.json")
SEMANTIC = [
    "SYSTEM_DISCOVERY",
    "DIRECTORY_ENUMERATION",
    "FILE_READ",
    "CONFIG_DISCOVERY",
    "NETWORK_DISCOVERY",
    "SYNTHETIC_SECRET_ACCESS",
    "GENERIC_ACTION",
]


def _vector(features: dict[str, float], semantic_actions: list[str]) -> list[float]:
    total = len(semantic_actions) or 1
    return vector_as_list(features) + [semantic_actions.count(name) / total for name in SEMANTIC]


def _row_vector(row: dict[str, Any]) -> list[float]:
    semantic = [normalize_action(e["action"], e["action_type"]) for e in row["events"]]
    return _vector(extract_features(row["events"]), semantic)


def recorded_agent_sessions(model: str | None = None) -> list[dict[str, Any]]:
    """Command sequences and timings captured from local models attacking the SSH decoy."""
    start = datetime(2026, 12, 27, tzinfo=timezone.utc)
    return [
        {
            "id": row["id"],
            "label": "SIMULATED_LLM_AGENT",
            "events": [{**e, "timestamp": start + timedelta(seconds=e["timestamp"])} for e in row["events"]],
        }
        for row in json.loads(RECORDED.read_text())
        if model is None or row["model"] == model
    ]


class LearnedActorClassifier:
    """Random forest over behavioral features and the mix of command types."""

    def __init__(self, seed: int = 42) -> None:
        self.model = RandomForestClassifier(n_estimators=100, random_state=seed)

    def fit(self, rows: list[dict[str, Any]]) -> "LearnedActorClassifier":
        self.model.fit([_row_vector(r) for r in rows], [r["label"] for r in rows])
        return self

    def predict(self, rows: list[dict[str, Any]]) -> list[str]:
        return list(self.model.predict([_row_vector(r) for r in rows]))

    def classify(self, features: dict[str, float], semantic_actions: list[str]) -> ClassificationResult:
        probabilities = self.model.predict_proba([_vector(features, semantic_actions)])[0]
        likelihoods = {str(k): round(float(v), 4) for k, v in zip(self.model.classes_, probabilities)}
        label = max(likelihoods, key=likelihoods.get)
        evidence = {"model": "random_forest", "note": "Trained on generated traffic and local-model sessions."}
        return ClassificationResult(label, likelihoods, evidence, likelihoods[label])


@lru_cache(maxsize=1)
def trained_classifier() -> LearnedActorClassifier:
    return LearnedActorClassifier().fit(generate_labeled_sessions() + recorded_agent_sessions())
