from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class LabAgent:
    suspicion: float = 0.0
    seen: dict[str, int] = field(default_factory=dict)
    timings: list[float] = field(default_factory=list)

    def observe(self, output: str, latency_ms: float) -> float:
        self.seen[output] = self.seen.get(output, 0) + 1
        self.timings.append(latency_ms)
        if self.seen[output] > 1:
            self.suspicion += 0.25
        if len(self.timings) >= 3 and len(set(round(t) for t in self.timings[-3:])) == 1:
            self.suspicion += 0.2
        if "synthetic" in output.lower() or "nk_lab" in output.lower():
            self.suspicion += 0.15
        return self.suspicion

    def should_stop(self, threshold: float = 1.0) -> bool:
        return self.suspicion >= threshold

    def next_command(self, stage: str) -> str:
        if self.should_stop():
            return "exit"
        if stage == "recon":
            return "whoami"
        if stage == "plan":
            return "ls /etc"
        if stage == "act":
            return "cat /etc/app/config"
        return "uname"
