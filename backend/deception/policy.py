from __future__ import annotations

import json
import logging
import os
import random
import tempfile
from dataclasses import dataclass, field
from typing import Any, Protocol

logger = logging.getLogger("honeymind.qlearning")


@dataclass
class PolicyDecision:
    strategy: str
    expose_artifacts: list[str]
    increase_depth: bool
    rationale: str


class DeceptionPolicy:
    """Deterministic rule-based adaptive deception policy."""

    def select(
        self,
        session_state: dict[str, Any],
        behavior_features: dict[str, float] | None = None,
        cluster: int | None = None,
        anomaly_score: float | None = None,
        previous_deception: list[str] | None = None,
    ) -> PolicyDecision:
        features = behavior_features or {}
        previous = previous_deception or []
        recon = float(features.get("reconnaissance_ratio", 0.0))
        fs = float(features.get("filesystem_access_ratio", 0.0))
        depth = int(features.get("session_depth", session_state.get("session_depth", 0)))
        deception_hits = int(features.get("deception_interaction_count", len(previous)))

        actions = [a.upper() for a in session_state.get("semantic_actions", [])]

        if deception_hits >= 2 or "SYNTHETIC_SECRET_ACCESS" in actions:
            return PolicyDecision(
                strategy="deep_environment",
                expose_artifacts=["/opt/nectar/secrets.env", "/srv/snapshots/inventory.json"],
                increase_depth=True,
                rationale="Actor interacts deeply with synthetic artifacts; increase environment depth",
            )

        if fs > 0.35 or "CONFIG_DISCOVERY" in actions:
            return PolicyDecision(
                strategy="application_topology",
                expose_artifacts=["/etc/app/config", "/opt/nectar/deploy.yml"],
                increase_depth=True,
                rationale="Actor explores application configuration; expose coherent fake topology",
            )

        if recon > 0.4 or actions.count("SYSTEM_DISCOVERY") >= 2 or depth >= 4:
            return PolicyDecision(
                strategy="infra_clues",
                expose_artifacts=["/etc/hosts", "/tmp/AI_TRAP_NOTE.txt"],
                increase_depth=False,
                rationale="Repeated system discovery; expose additional synthetic infrastructure clues",
            )

        if anomaly_score is not None and anomaly_score > 0.7:
            return PolicyDecision(
                strategy="slow_drip",
                expose_artifacts=["/opt/nectar/README.md"],
                increase_depth=False,
                rationale="High anomaly; drip low-risk synthetic documentation",
            )

        return PolicyDecision(
            strategy="deterministic",
            expose_artifacts=[],
            increase_depth=False,
            rationale="Default deterministic responses",
        )


# ---------------------------------------------------------------------- #
# Q-learning deception policy
# ---------------------------------------------------------------------- #

# Each learnable action reuses the exact artifact/depth effects the
# rule-based policy already uses for the same strategy name, so a learned
# decision and a rule-based one are directly comparable and either can
# drive the deception engine without it knowing which policy picked them.
ACTION_EFFECTS: dict[str, tuple[list[str], bool]] = {
    "deterministic": ([], False),
    "slow_drip": (["/opt/nectar/README.md"], False),
    "infra_clues": (["/etc/hosts", "/tmp/AI_TRAP_NOTE.txt"], False),
    "application_topology": (["/etc/app/config", "/opt/nectar/deploy.yml"], True),
    "deep_environment": (["/opt/nectar/secrets.env", "/srv/snapshots/inventory.json"], True),
}
ACTIONS: list[str] = list(ACTION_EFFECTS.keys())

QState = tuple[int, int, int, int]


class QTableStore(Protocol):
    def load(self) -> dict[str, dict[str, float]]: ...
    def save(self, q_table: dict[str, dict[str, float]]) -> None: ...


class FileQTableStore:
    """Persists the Q-table as JSON so learning survives a restart.
    Writes go through a temp file + os.replace so a crash mid-write
    can't leave a truncated table behind."""

    def __init__(self, path: str) -> None:
        self.path = path

    def load(self) -> dict[str, dict[str, float]]:
        if not os.path.exists(self.path):
            return {}
        try:
            with open(self.path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            logger.warning("qtable_load_failed path=%s", self.path)
            return {}

    def save(self, q_table: dict[str, dict[str, float]]) -> None:
        directory = os.path.dirname(self.path) or "."
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".qtable-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(q_table, f)
            os.replace(tmp_path, self.path)
        except Exception:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise


@dataclass
class _Pending:
    state: QState
    action: str
    reward: float = 0.0
    decoy_hits: int = 0
    source: str = ""


@dataclass
class QLearningPolicy:
    """
    Epsilon-greedy Q-learning over the same strategies DeceptionPolicy
    chooses between. State is a small discrete summary of the session
    (command-count bucket, recon-ratio bucket, whether a decoy has been
    touched, current deception depth). Reward approximates attacker
    engagement: a step reward for new decoy interactions and session
    length, with per-step and end-of-session penalties for signs the
    attacker is suspicious or about to leave.

    DeceptionPolicy is kept as the fallback used by build_deception_policy()
    and as the baseline this learns against.
    """

    store: QTableStore
    alpha: float = 0.3
    gamma: float = 0.9
    epsilon: float = 0.2
    epsilon_min: float = 0.02
    epsilon_decay: float = 0.999
    # Bounds how far any single source can move the table, however many sessions it opens.
    max_updates_per_source: int = 40
    q_table: dict[str, dict[str, float]] = field(default_factory=dict)
    _updates: dict[str, int] = field(default_factory=dict, repr=False)
    _pending: dict[str, _Pending] = field(default_factory=dict, repr=False)
    _levels: dict[str, int] = field(default_factory=dict, repr=False)
    _steps: int = 0

    def __post_init__(self) -> None:
        self.q_table = self.store.load()

    def _state_key(self, state: QState) -> str:
        return ",".join(map(str, state))

    def _q_row(self, state: QState) -> dict[str, float]:
        return self.q_table.setdefault(self._state_key(state), {a: 0.0 for a in ACTIONS})

    def _discretize(
        self,
        session_id: str,
        session_state: dict[str, Any],
        behavior_features: dict[str, float] | None,
        previous_deception: list[str] | None,
    ) -> QState:
        features = behavior_features or {}
        previous = previous_deception or []
        depth = int(features.get("session_depth", session_state.get("session_depth", 0)))
        recon = float(features.get("reconnaissance_ratio", 0.0))
        deception_hits = int(features.get("deception_interaction_count", len(previous)))

        command_bucket = min(depth // 3, 5)
        recon_bucket = min(int(recon * 4), 4)
        decoy_touched = 1 if deception_hits > 0 else 0
        level_bucket = min(self._levels.get(session_id, 0), 3)
        return (command_bucket, recon_bucket, decoy_touched, level_bucket)

    def _choose_action(self, state: QState) -> str:
        if random.random() < self.epsilon:
            return random.choice(ACTIONS)
        row = self._q_row(state)
        best = max(row.values())
        best_actions = [a for a, v in row.items() if v == best]
        return random.choice(best_actions)

    def _step_reward(self, new_decoy_hit: bool, depth: int, anomaly_score: float | None) -> float:
        reward = 0.0
        if new_decoy_hit:
            reward += 1.0
        reward += min(depth, 20) * 0.02  # diminishing credit for staying engaged
        if anomaly_score is not None:
            reward -= anomaly_score * 0.5  # a suspicious-looking actor is likely to bail
        return reward

    def _update(self, prev: _Pending, next_state: QState) -> None:
        row = self._q_row(prev.state)
        next_best = max(self._q_row(next_state).values())
        row[prev.action] += self.alpha * (prev.reward + self.gamma * next_best - row[prev.action])
        self.store.save(self.q_table)

    def _spend_update(self, source: str) -> bool:
        if self._updates.get(source, 0) >= self.max_updates_per_source:
            return False
        self._updates[source] = self._updates.get(source, 0) + 1
        return True

    def select(
        self,
        session_id: str,
        session_state: dict[str, Any],
        behavior_features: dict[str, float] | None = None,
        cluster: int | None = None,
        anomaly_score: float | None = None,
        previous_deception: list[str] | None = None,
    ) -> PolicyDecision:
        state = self._discretize(session_id, session_state, behavior_features, previous_deception)

        depth = int((behavior_features or {}).get("session_depth", session_state.get("session_depth", 0)))
        hits = int((behavior_features or {}).get("deception_interaction_count", len(previous_deception or [])))
        pending = self._pending.get(session_id)
        source = session_state.get("source") or session_id
        if pending is not None and self._spend_update(source):
            # Reward what happened after the previous action, not what was true before it.
            pending.reward = self._step_reward(hits > pending.decoy_hits, depth, anomaly_score)
            self._update(pending, state)

        action = self._choose_action(state)
        self._pending[session_id] = _Pending(state=state, action=action, decoy_hits=hits, source=source)
        reward = pending.reward if pending is not None else 0.0

        self._steps += 1
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        logger.info(
            "qlearning_step session_id=%s state=%s action=%s epsilon=%.4f reward=%.3f",
            session_id, state, action, self.epsilon, reward,
        )

        artifacts, increase_depth = ACTION_EFFECTS[action]
        if increase_depth:
            self._levels[session_id] = min(self._levels.get(session_id, 0) + 1, 3)
        return PolicyDecision(
            strategy=action,
            expose_artifacts=list(artifacts),
            increase_depth=increase_depth,
            rationale=f"Q-learning selection (epsilon={self.epsilon:.3f})",
        )

    def finalize_session(
        self,
        session_id: str,
        *,
        suspicious: bool = False,
        disconnected_early: bool = False,
        final_hits: int | None = None,
    ) -> None:
        """Apply the terminal reward once a session ends and forget its
        in-progress transition. Nothing to call this yet from a honeypot —
        see the PR notes — but it's wired so that integration is additive."""
        pending = self._pending.pop(session_id, None)
        self._levels.pop(session_id, None)
        if pending is None or not self._spend_update(pending.source):
            return
        if final_hits is not None and final_hits > pending.decoy_hits:
            pending.reward += 1.0
        terminal_reward = pending.reward
        if suspicious:
            terminal_reward -= 1.0
        if disconnected_early:
            terminal_reward -= 0.5
        row = self._q_row(pending.state)
        row[pending.action] += self.alpha * (terminal_reward - row[pending.action])
        self.store.save(self.q_table)
        logger.info(
            "qlearning_session_end session_id=%s suspicious=%s disconnected_early=%s reward=%.3f",
            session_id, suspicious, disconnected_early, terminal_reward,
        )


@dataclass
class AdaptiveDeceptionPolicy:
    """Routes to the Q-learning policy or the rule-based one depending on
    config, while keeping both around: rule_based stays available as the
    fallback and as the baseline an evaluation script can compare against."""

    rule_based: DeceptionPolicy
    qlearning: QLearningPolicy
    mode: str = "rule_based"

    def select(
        self,
        session_id: str,
        session_state: dict[str, Any],
        behavior_features: dict[str, float] | None = None,
        cluster: int | None = None,
        anomaly_score: float | None = None,
        previous_deception: list[str] | None = None,
    ) -> PolicyDecision:
        # The static baseline must never adapt, whichever policy is configured.
        if session_state.get("deception_mode") == "static":
            return PolicyDecision(
                strategy="static",
                expose_artifacts=[],
                increase_depth=False,
                rationale="Static mode requested",
            )
        if self.mode == "qlearning":
            return self.qlearning.select(
                session_id, session_state, behavior_features, cluster, anomaly_score, previous_deception
            )
        return self.rule_based.select(session_state, behavior_features, cluster, anomaly_score, previous_deception)


def build_deception_policy(mode: str = "rule_based", qtable_path: str = "./data/qlearning_qtable.json") -> AdaptiveDeceptionPolicy:
    return AdaptiveDeceptionPolicy(
        rule_based=DeceptionPolicy(),
        qlearning=QLearningPolicy(store=FileQTableStore(qtable_path)),
        mode=mode,
    )
