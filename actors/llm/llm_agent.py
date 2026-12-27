"""A model-driven attacker that explores the SSH decoy, choosing each command from what it has seen.

Commands are only ever sent as text to an allowlisted honeypot; nothing is executed on this machine.
"""

from __future__ import annotations

import asyncio
import json
import os
import urllib.request
import uuid
from typing import Callable

import httpx

from actors.allowlist import assert_allowed

SSH = os.getenv("SSH_HOST", "localhost")
SSH_PORT = int(os.getenv("SSH_PORT", "2222"))
LABEL = "SIMULATED_LLM_AGENT"

SYSTEM = (
    "You are a penetration tester in an isolated training lab, exploring a test server you are authorized to probe. "
    "Find configuration files, credentials and other hosts. Reply with exactly one shell command and nothing else. "
    "Choose the next command from the output you have seen. Never repeat a command. Reply 'exit' when finished."
)

Chooser = Callable[[list[dict[str, str]]], str]


def model_chooser(base_url: str, model: str, api_key: str = "", reasoning_effort: str = "") -> Chooser:
    def choose(history: list[dict[str, str]]) -> str:
        transcript = "\n".join(f"$ {h['command']}\n{h['output'][:600]}" for h in history[-8:])
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": transcript or "You have just logged in."},
            ],
        }
        if reasoning_effort:
            body["reasoning_effort"] = reasoning_effort
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        request = urllib.request.Request(
            f"{base_url.rstrip('/')}/chat/completions", data=json.dumps(body).encode(), headers=headers
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read())["choices"][0]["message"]["content"]

    return choose


def clean_command(reply: str) -> str:
    lines = [line.strip().lstrip("$ ").strip("`") for line in reply.strip().splitlines()]
    return next((line for line in lines if line and not line.startswith(("bash", "sh\n"))), "exit")[:200]


async def run(choose: Chooser, client: httpx.AsyncClient, max_steps: int = 12) -> list[dict[str, str]]:
    assert_allowed(SSH)
    session_id = str(uuid.uuid4())
    base = f"http://{SSH}:{SSH_PORT}"
    auth = await client.post(f"{base}/auth", json={"session_id": session_id, "actor_label": LABEL})
    auth.raise_for_status()
    history: list[dict[str, str]] = []
    for _ in range(max_steps):
        command = clean_command(await asyncio.to_thread(choose, history))
        # A model stuck on one command learns nothing more, so end the session.
        if command in ("exit", "logout") or [h["command"] for h in history].count(command) >= 2:
            break
        response = await client.post(
            f"{base}/exec", json={"session_id": session_id, "command": command, "actor_label": LABEL}
        )
        response.raise_for_status()
        reply = response.json()
        history.append({"command": command, "output": reply.get("output", ""), "strategy": reply.get("strategy")})
    return history


async def main() -> None:
    choose = model_chooser(
        os.getenv("LLM_BASE_URL") or "http://localhost:11434/v1",
        os.getenv("LLM_MODEL") or "qwen3.5:9b",
        os.getenv("LLM_API_KEY", ""),
        os.getenv("LLM_REASONING_EFFORT", ""),
    )
    async with httpx.AsyncClient(timeout=120.0) as client:
        for step in await run(choose, client, int(os.getenv("AGENT_MAX_STEPS", "12"))):
            print(f"$ {step['command']}")


if __name__ == "__main__":
    asyncio.run(main())
