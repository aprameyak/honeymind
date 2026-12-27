from deception.policy import QLearningPolicy
from experiments.policy_validation import _Memory, policy_trial


def test_one_source_cannot_update_the_table_without_limit():
    policy = QLearningPolicy(store=_Memory(), max_updates_per_source=3)
    for session in ("a", "b", "c"):
        for depth in range(1, 5):
            policy.select(session, {"source": "10.0.0.9"}, {"session_depth": depth})
    assert policy._updates == {"10.0.0.9": 3}


def test_learner_beats_untrained_on_a_known_environment():
    result = policy_trial(0)
    assert result["policy_hits_learned"] > result["policy_hits_untrained"]
