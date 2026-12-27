"""Does the Q-learner find a better strategy when one exists, and can one actor steer it?

The attacker here is simulated: one strategy is known to draw it to decoys, so learning can be checked.
It says nothing about how real attackers respond.
"""

from __future__ import annotations

import random

from deception.policy import ACTIONS, QLearningPolicy

BEST = "infra_clues"
POISON = "deterministic"


class _Memory:
    def load(self) -> dict:
        return {}

    def save(self, q_table: dict) -> None:
        pass


def _session(policy: QLearningPolicy, name: str, rng: random.Random, lure: str, steps: int = 12, source: str = "") -> int:
    hits = 0
    for depth in range(1, steps + 1):
        action = policy.select(name, {"source": source}, {"session_depth": depth, "deception_interaction_count": hits}).strategy
        if rng.random() < (0.6 if action == lure else 0.05):
            hits += 1
    policy.finalize_session(name, final_hits=hits)
    return hits


def _engagement(policy: QLearningPolicy, rng: random.Random, sessions: int = 100) -> float:
    """Mean decoy hits with learning and exploration switched off."""
    frozen = QLearningPolicy(store=_Memory(), epsilon=0.0, epsilon_min=0.0, max_updates_per_source=0)
    frozen.q_table = {k: dict(v) for k, v in policy.q_table.items()}
    total = 0
    for i in range(sessions):
        hits = 0
        name = f"eval-{i}"
        for depth in range(1, 13):
            action = frozen.select(name, {}, {"session_depth": depth, "deception_interaction_count": hits}).strategy
            hits += rng.random() < (0.6 if action == BEST else 0.05)
        total += hits
        frozen._pending.pop(name)
        frozen._levels.pop(name, None)
    return total / sessions


def _train(seed: int, cap: int) -> tuple[QLearningPolicy, random.Random]:
    random.seed(seed)
    rng = random.Random(seed)
    policy = QLearningPolicy(store=_Memory(), max_updates_per_source=cap)
    for i in range(600):
        _session(policy, f"train-{i}", rng, BEST)
    return policy, rng


def policy_trial(seed: int) -> dict[str, float]:
    state = random.getstate()
    try:
        policy, rng = _train(seed, 40)
        out = {"policy_hits_learned": _engagement(policy, rng)}
        untrained = QLearningPolicy(store=_Memory())
        untrained.q_table = {}
        out["policy_hits_untrained"] = _engagement(untrained, rng)
        # 100 hostile sessions reward the useless strategy: from one address, then from 100.
        for name, cap, shared in (("uncapped", 10**9, "one"), ("capped", 40, "one"), ("many_sources", 40, "")):
            policy, rng = _train(seed, cap)
            for i in range(100):
                _session(policy, f"hostile-{i}", rng, POISON, steps=40, source=shared)
            out[f"policy_hits_after_poison_{name}"] = _engagement(policy, rng)
        return out
    finally:
        random.setstate(state)
