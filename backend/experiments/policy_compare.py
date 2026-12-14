from __future__ import annotations

from typing import Any

import numpy as np

from deception.policy import DeceptionPolicy, QLearningPolicy, FileQTableStore
from ml.features.extractor import extract_features


def compare_policies(sessions: list[list[dict[str, Any]]], qtable_path: str) -> dict[str, Any]:
    rule = DeceptionPolicy()
    learned = QLearningPolicy(store=FileQTableStore(qtable_path))
    rule_hits = []
    learned_hits = []
    durations = []
    commands = []
    for index, events in enumerate(sessions):
        feats = extract_features(events)
        durations.append(feats["session_duration"])
        commands.append(feats["command_count"])
        state = {"session_depth": feats["session_depth"], "semantic_actions": [], "deception_mode": "adaptive"}
        rule_decision = rule.select(state, behavior_features=feats)
        learned_decision = learned.select(f"eval-{index}", state, behavior_features=feats)
        rule_hits.append(len(rule_decision.expose_artifacts))
        learned_hits.append(len(learned_decision.expose_artifacts))
    return {
        "runs": len(sessions),
        "mean_session_duration": float(np.mean(durations)) if durations else 0.0,
        "mean_commands": float(np.mean(commands)) if commands else 0.0,
        "rule_based_decoy_hit_rate": float(np.mean([1.0 if h else 0.0 for h in rule_hits])) if rule_hits else 0.0,
        "qlearning_decoy_hit_rate": float(np.mean([1.0 if h else 0.0 for h in learned_hits])) if learned_hits else 0.0,
    }
