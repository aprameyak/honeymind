from __future__ import annotations

from typing import Any

from sklearn.ensemble import RandomForestClassifier

from ml.features.extractor import extract_features, vector_as_list


class LearnedActorClassifier:
    """Random forest over the behavioral features, as an alternative to the handwritten rules."""

    def __init__(self, seed: int = 42) -> None:
        self.model = RandomForestClassifier(n_estimators=100, random_state=seed)

    def fit(self, rows: list[dict[str, Any]]) -> "LearnedActorClassifier":
        self.model.fit([vector_as_list(extract_features(r["events"])) for r in rows], [r["label"] for r in rows])
        return self

    def predict(self, rows: list[dict[str, Any]]) -> list[str]:
        return list(self.model.predict([vector_as_list(extract_features(r["events"])) for r in rows]))
