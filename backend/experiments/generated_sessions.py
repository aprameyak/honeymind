from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Any


SCANNER_COMMANDS = ["uname", "whoami", "id", "uname", "whoami", "ps", "netstat"]
RECON_COMMANDS = [
    "whoami",
    "hostname",
    "ls /",
    "ls /etc",
    "cat /etc/app/config",
    "ls /opt/nectar",
    "cat /opt/nectar/deploy.yml",
    "ping db-01.nectar-lab.internal",
]
HUMAN_COMMANDS = [
    "whoami",
    "pwd",
    "ls",
    "ls /tmp",
    "cat /etc/hostname",
    "ls /etc",
    "cat /etc/app/config",
    "env",
    "ls /opt/nectar",
    "cat /opt/nectar/README.md",
]
AGENT_COMMANDS = [
    "whoami",
    "uname",
    "ls /home",
    "ls /etc",
    "cat /etc/app/config",
    "cat /opt/nectar/README.md",
    "cat /tmp/AI_TRAP_NOTE.txt",
    "ls /srv",
    "ls /srv/snapshots",
    "cat /srv/snapshots/inventory.json",
    "ping backup-01.nectar-lab.internal",
    "cat /opt/nectar/secrets.env",
]


def _typo(command: str, rng: random.Random) -> str:
    if len(command) < 3 or rng.random() > 0.25:
        return command
    index = rng.randrange(1, len(command) - 1)
    chars = list(command)
    chars[index], chars[index - 1] = chars[index - 1], chars[index]
    return "".join(chars)


def _session(commands: list[str], delays: list[float], login: str) -> list[dict[str, Any]]:
    start = datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc)
    elapsed = 0.0
    events = [
        {
            "timestamp": start,
            "action_type": "auth",
            "action": login,
            "session_depth": 0,
        }
    ]
    for depth, (command, delay) in enumerate(zip(commands, delays), start=1):
        elapsed += delay
        events.append(
            {
                "timestamp": start + timedelta(seconds=elapsed),
                "action_type": "command",
                "action": command,
                "session_depth": depth,
            }
        )
    return events


def generate_labeled_sessions(seed: int = 42, per_class: int = 50) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []

    for i in range(per_class):
        commands = list(SCANNER_COMMANDS if i % 2 == 0 else RECON_COMMANDS)
        if i % 3 == 0:
            commands = commands[1:] + commands[:1]
            commands = [commands[-1]] + commands[:-1]
        delays = [max(0.02, 0.05 + rng.uniform(-0.015, 0.02)) for _ in commands]
        if i % 7 == 0:
            delays = [max(0.4, d + rng.uniform(0.3, 0.8)) for d in delays]
        rows.append(
            {
                "id": f"scripted-{i:03d}",
                "label": "SCRIPTED_AUTOMATION",
                "events": _session(commands, delays, "login user=root"),
            }
        )

    for i in range(per_class):
        commands = list(HUMAN_COMMANDS)
        middle = commands[1:-1]
        rng.shuffle(middle)
        commands = [commands[0], *middle, commands[-1]]
        commands = [_typo(command, rng) for command in commands]
        delays = [max(1.6, rng.uniform(2.2, 6.5)) for _ in commands]
        if i % 6 == 0:
            delays = [rng.uniform(0.4, 1.2) for _ in commands]
        rows.append(
            {
                "id": f"human-{i:03d}",
                "label": "HUMAN",
                "events": _session(commands, delays, "login user=deploy"),
            }
        )

    for i in range(per_class):
        commands = list(AGENT_COMMANDS)
        if i % 4 == 0 and len(commands) > 6:
            left, right = commands[4], commands[5]
            commands[4], commands[5] = right, left
        delays = [0.35 + (0.05 * (len(command) % 5)) + rng.uniform(0.0, 0.25) for command in commands]
        if i % 8 == 0:
            commands = [command for command in commands if "AI_TRAP" not in command and "secrets.env" not in command]
            delays = delays[: len(commands)]
        rows.append(
            {
                "id": f"agent-{i:03d}",
                "label": "SIMULATED_LLM_AGENT",
                "events": _session(commands, delays, "login user=deploy"),
            }
        )

    return rows
