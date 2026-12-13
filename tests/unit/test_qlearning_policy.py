import json
import os

import pytest

from deception.policy import (
    ACTIONS,
    AdaptiveDeceptionPolicy,
    DeceptionPolicy,
    FileQTableStore,
    QLearningPolicy,
    build_deception_policy,
)


class InMemoryStore:
    def __init__(self):
        self.table = {}
        self.save_count = 0

    def load(self):
        return self.table

    def save(self, q_table):
        self.table = q_table
        self.save_count += 1


def test_select_returns_a_known_action_and_effects():
    policy = QLearningPolicy(store=InMemoryStore())
    decision = policy.select("s1", session_state={"session_depth": 0})
    assert decision.strategy in ACTIONS
    assert isinstance(decision.expose_artifacts, list)


def test_repeated_decoy_hits_raise_the_q_value_for_that_action(monkeypatch):
    # Force every choice onto "deep_environment" so we can watch its value move.
    monkeypatch.setattr("random.random", lambda: 1.0)  # never explore
    monkeypatch.setattr("random.choice", lambda seq: "deep_environment" if "deep_environment" in seq else seq[0])

    policy = QLearningPolicy(store=InMemoryStore(), epsilon=0.0)
    for i in range(5):
        decision = policy.select(
            "s1",
            session_state={"session_depth": i * 3},
            behavior_features={"deception_interaction_count": i + 1},
        )
        assert decision.strategy == "deep_environment"
    # Every state but the very last one visited should have had its
    # deep_environment value pulled off zero by the TD update once the
    # next state and reward were known.
    assert any(row.get("deep_environment", 0.0) != 0.0 for row in policy.q_table.values())


def test_finalize_session_penalizes_suspicious_and_early_disconnect():
    policy = QLearningPolicy(store=InMemoryStore(), epsilon=0.0)
    policy.select("s1", session_state={"session_depth": 1})
    pending_before = policy._pending["s1"]
    policy.finalize_session("s1", suspicious=True, disconnected_early=True)
    assert "s1" not in policy._pending
    row = policy._q_row(pending_before.state)
    # A heavily penalized terminal reward should pull the action's value down.
    assert row[pending_before.action] < 1.0


def test_finalize_session_on_unknown_session_is_a_no_op():
    policy = QLearningPolicy(store=InMemoryStore(), epsilon=0.0)
    policy.finalize_session("never-seen")  # must not raise


def test_file_store_round_trips(tmp_path):
    path = str(tmp_path / "qtable.json")
    store = FileQTableStore(path)
    assert store.load() == {}
    store.save({"1,2,3,4": {"deterministic": 0.5}})
    assert json.loads(open(path).read()) == {"1,2,3,4": {"deterministic": 0.5}}
    assert FileQTableStore(path).load() == {"1,2,3,4": {"deterministic": 0.5}}


def test_file_store_survives_a_corrupt_existing_file(tmp_path):
    path = str(tmp_path / "qtable.json")
    with open(path, "w") as f:
        f.write("not json")
    assert FileQTableStore(path).load() == {}


def test_adaptive_policy_defaults_to_rule_based(tmp_path):
    policy = build_deception_policy("rule_based", str(tmp_path / "qtable.json"))
    assert isinstance(policy, AdaptiveDeceptionPolicy)
    assert isinstance(policy.rule_based, DeceptionPolicy)
    decision = policy.select("s1", session_state={"semantic_actions": [], "session_depth": 0})
    assert decision.strategy == "deterministic"


def test_adaptive_policy_can_switch_to_qlearning(tmp_path):
    policy = build_deception_policy("qlearning", str(tmp_path / "qtable.json"))
    decision = policy.select("s1", session_state={"session_depth": 0})
    assert decision.strategy in ACTIONS
