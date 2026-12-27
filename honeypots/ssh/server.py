"""Speak real SSH and hand each command line to the emulator. Nothing a client sends is ever executed."""

from __future__ import annotations

import uuid
from typing import Any, Awaitable, Callable

import asyncssh

MAX_LINE = 2000
MAX_COMMANDS = 200

Login = Callable[[str, str, str], Awaitable[str]]
Execute = Callable[[str, str, str], Awaitable[str]]


class _AcceptAnyPassword(asyncssh.SSHServer):
    def password_auth_supported(self) -> bool:
        return True

    def validate_password(self, username: str, password: str) -> bool:
        return True


def _peer(process: Any) -> str:
    address = process.get_extra_info("peername")
    return address[0] if address else ""


async def serve(login: Login, execute: Execute, host: str = "0.0.0.0", port: int = 2223):
    async def handle(process: asyncssh.SSHServerProcess) -> None:
        session_id, source = str(uuid.uuid4()), _peer(process)
        try:
            banner = await login(session_id, process.get_extra_info("username"), source)
            if process.command is not None:
                process.stdout.write(await execute(session_id, process.command[:MAX_LINE], source) + "\n")
            else:
                process.stdout.write(banner + "\n")
                for _ in range(MAX_COMMANDS):
                    process.stdout.write("deploy@web-01:~$ ")
                    line = await process.stdin.readline()
                    command = line.strip()[:MAX_LINE]
                    if not line or command in ("exit", "logout"):
                        break
                    if command:
                        process.stdout.write(await execute(session_id, command, source) + "\n")
            process.exit(0)
        except (asyncssh.BreakReceived, asyncssh.TerminalSizeChanged, asyncssh.SignalReceived, ConnectionError):
            process.exit(1)

    # No SFTP, SCP, port or agent forwarding: asyncssh leaves each off unless it is asked for.
    return await asyncssh.create_server(
        _AcceptAnyPassword,
        host,
        port,
        server_host_keys=[asyncssh.generate_private_key("ssh-ed25519")],
        process_factory=handle,
        login_timeout=30,
        agent_forwarding=False,
    )
