import asyncio

import httpx
import pytest

from actors.llm import llm_agent


def make_client(sent):
    def handler(request):
        sent.append(request.url.path)
        return httpx.Response(200, json={"output": "ok"})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def test_agent_follows_the_model_until_exit():
    replies = iter(["```\nwhoami\n```", "$ ls /etc", "exit"])
    sent = []
    history = asyncio.run(llm_agent.run(lambda _: next(replies), make_client(sent)))
    assert [h["command"] for h in history] == ["whoami", "ls /etc"]
    assert sent == ["/auth", "/exec", "/exec"]


def test_agent_stops_at_the_step_limit():
    history = asyncio.run(llm_agent.run(lambda h: f"echo {len(h)}", make_client([]), max_steps=3))
    assert len(history) == 3


def test_agent_stops_when_stuck_on_one_command():
    history = asyncio.run(llm_agent.run(lambda _: "uname", make_client([])))
    assert len(history) == 2


def test_agent_refuses_hosts_outside_the_lab(monkeypatch):
    monkeypatch.setattr(llm_agent, "SSH", "example.com")
    with pytest.raises(PermissionError):
        asyncio.run(llm_agent.run(lambda _: "whoami", make_client([])))


def test_agent_fails_loudly_on_a_server_error():
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(503)))
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(llm_agent.run(lambda _: "whoami", client))
