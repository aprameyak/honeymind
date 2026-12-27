import asyncio

import asyncssh

from honeypots.ssh.server import serve


def run_session(client_work):
    seen = []

    async def login(session_id, username, source):
        seen.append(("login", username))
        return "welcome"

    async def execute(session_id, command, source):
        seen.append(("exec", command))
        return f"out:{command}"

    async def go():
        server = await serve(login, execute, host="127.0.0.1", port=0)
        port = server.sockets[0].getsockname()[1]
        try:
            async with asyncssh.connect(
                "127.0.0.1", port, username="root", password="anything", known_hosts=None, client_keys=None
            ) as conn:
                return await client_work(conn)
        finally:
            server.close()

    return asyncio.run(go()), seen


def test_single_command_and_shell():
    async def work(conn):
        one = await conn.run("uname -a")
        shell = await conn.run(input="whoami\nexit\n")
        return one.stdout, shell.stdout

    (one, shell), seen = run_session(work)
    assert one == "out:uname -a\n"
    assert "welcome" in shell and "out:whoami" in shell
    assert ("exec", "whoami") in seen and ("login", "root") in seen


def test_forwarding_and_sftp_are_refused():
    async def work(conn):
        refused = []
        for attempt in (conn.start_sftp_client(), conn.open_connection("127.0.0.1", 22)):
            try:
                await attempt
            except (asyncssh.Error, OSError):
                refused.append(True)
        return refused

    refused, _ = run_session(work)
    assert refused == [True, True]
