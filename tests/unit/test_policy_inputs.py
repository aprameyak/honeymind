from deception.policy import ACTIONS, QLearningPolicy


class Memory:
    def load(self):
        return {}

    def save(self, q_table):
        pass


def step(policy, depth, hits):
    return policy.select("s", {}, {"session_depth": depth, "deception_interaction_count": hits})


def test_reward_goes_to_the_action_that_led_to_a_decoy_hit():
    policy = QLearningPolicy(store=Memory(), epsilon=0.0)
    first = step(policy, 1, 0)
    state = policy._pending["s"].state
    step(policy, 2, 1)
    assert policy.q_table[policy._state_key(state)][first.strategy] > 0.3


def test_no_decoy_hit_earns_only_the_depth_credit():
    policy = QLearningPolicy(store=Memory(), epsilon=0.0)
    step(policy, 1, 1)
    state = policy._pending["s"].state
    step(policy, 2, 1)
    assert max(policy.q_table[policy._state_key(state)][a] for a in ACTIONS) < 0.1
