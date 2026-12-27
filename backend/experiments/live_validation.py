"""Detection of real model attackers, training on one model and testing on another."""

from __future__ import annotations

from typing import Any

from experiments.adversarial import AGENT, _rules, mimic_human
from experiments.generated_sessions import generate_labeled_sessions
from ml.classification.learned import LearnedActorClassifier, recorded_agent_sessions

MODELS = ("qwen3.5", "llama3.2")


def _share(labels: list[str], wanted: str) -> float:
    return sum(label == wanted for label in labels) / len(labels)


def run(seeds: int = 10) -> dict[str, Any]:
    humans = [r for r in generate_labeled_sessions(1000) if r["label"] == "HUMAN"]
    out: dict[str, Any] = {"sessions": {m: len(recorded_agent_sessions(m)) for m in MODELS}, "results": {}}
    for test_model in MODELS:
        test = recorded_agent_sessions(test_model)
        train_model = next(m for m in MODELS if m != test_model)
        row = {"rules_recall": _share(_rules(test), AGENT)}
        for name, extra in (("generated_only", []), (f"plus_{train_model}", recorded_agent_sessions(train_model))):
            recall, false_alarms = [], []
            for seed in range(seeds):
                train = generate_labeled_sessions(seed)
                model = LearnedActorClassifier(seed).fit(train + mimic_human(train, seed + 1) + extra)
                recall.append(_share(model.predict(test), AGENT))
                false_alarms.append(_share(model.predict(humans), AGENT))
            row[f"{name}_recall"] = sum(recall) / seeds
            row[f"{name}_generated_human_false_positives"] = sum(false_alarms) / seeds
        out["results"][f"test_on_{test_model}"] = row
    return out
