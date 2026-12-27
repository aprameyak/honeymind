from deception.policy import QLearningPolicy
from experiments.policy_validation import _Memory, policy_trial


def test_one_source_stops_changing_the_table_after_its_budget():
    policy = QLearningPolicy(store=_Memory(), max_updates_per_source=3)

    def play(session):
        for depth in range(1, 8):
            policy.select(session, {"source": "10.0.0.9"}, {"session_depth": depth, "deception_interaction_count": depth})
        policy.finalize_session(session, suspicious=True)

    play("a")
    frozen = {key: dict(row) for key, row in policy.q_table.items()}
    play("b")
    assert all(policy.q_table[key] == row for key, row in frozen.items())


def test_learner_beats_untrained_on_a_known_environment():
    result = policy_trial(0)
    assert result["policy_hits_learned"] > result["policy_hits_untrained"]
