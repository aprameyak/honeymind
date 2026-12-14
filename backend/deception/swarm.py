from __future__ import annotations

from deception.policy import AdaptiveDeceptionPolicy, build_deception_policy


class SwarmCoordinator:
    def __init__(self, mode: str = "qlearning", qtable_path: str = "./data/qlearning_qtable.json") -> None:
        self.policy: AdaptiveDeceptionPolicy = build_deception_policy(mode, qtable_path)
        self.nodes: dict[str, str] = {}

    def register(self, node_id: str, service: str) -> None:
        self.nodes[node_id] = service

    def decide(self, node_id: str, session_id: str, session_state: dict, behavior_features: dict | None = None):
        if node_id not in self.nodes:
            self.register(node_id, "unknown")
        return self.policy.select(
            session_id=f"{node_id}:{session_id}",
            session_state=session_state,
            behavior_features=behavior_features,
        )

    def shared_table(self) -> dict:
        return self.policy.qlearning.q_table
