from __future__ import annotations

from actors.llm.lab_agent import LabAgent
from deception.policy import DeceptionPolicy
from ml.classification.judgment import judge_session
from ml.features.extractor import extract_features, normalize_action


def run_lab_loop(events: list[dict], outputs: list[str] | None = None) -> dict:
    agent = LabAgent()
    policy = DeceptionPolicy()
    outputs = outputs or ["deploy"] * len(events)
    for output in outputs:
        agent.observe(output, 40.0)
        if agent.should_stop():
            break
    features = extract_features(events)
    semantic = [normalize_action(event.get("action", ""), event.get("action_type", "command")) for event in events]
    judgment = judge_session(features, semantic, suspicion=agent.suspicion)
    decision = policy.select(
        {"session_depth": features["session_depth"], "semantic_actions": semantic, "deception_mode": "adaptive"},
        behavior_features=features,
    )
    return {
        "stopped": agent.should_stop(),
        "suspicion": agent.suspicion,
        "judgment": judgment,
        "strategy": decision.strategy,
        "commands": len(events),
    }
