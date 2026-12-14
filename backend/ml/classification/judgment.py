from __future__ import annotations

from ml.classification.actor import ActorClassifier


def judge_session(features: dict[str, float], semantic_actions: list[str], suspicion: float = 0.0) -> dict:
    result = ActorClassifier().classify(features, semantic_actions)
    adapt = result.label == "SIMULATED_LLM_AGENT" or suspicion >= 0.6
    return {
        "label": result.label,
        "confidence": result.confidence,
        "suspicion": suspicion,
        "adapt_deception": adapt,
        "strategy_hint": "slow_drip" if suspicion >= 0.6 else result.label,
    }
