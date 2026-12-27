"""What one client has done across the decoys, so that they can respond as one environment."""

from __future__ import annotations

from collections import OrderedDict, deque


class SharedActorState:
    def __init__(self, max_sources: int = 10000, max_actions: int = 50) -> None:
        self.max_sources = max_sources
        self.max_actions = max_actions
        self._sources: OrderedDict[str, deque] = OrderedDict()

    def record(self, source: str, service: str, action: str, action_type: str) -> None:
        if not source:
            return
        seen = self._sources.setdefault(source, deque(maxlen=self.max_actions))
        self._sources.move_to_end(source)
        seen.append({"service": service, "action": action[:200], "action_type": action_type})
        while len(self._sources) > self.max_sources:
            self._sources.popitem(last=False)

    def elsewhere(self, source: str, service: str) -> list[dict[str, str]]:
        """Actions this client took on the other services."""
        return [e for e in self._sources.get(source, ()) if e["service"] != service]

    def summary(self) -> list[dict]:
        return [
            {"source": source, "services": sorted({e["service"] for e in seen}), "actions": len(seen)}
            for source, seen in self._sources.items()
        ]
