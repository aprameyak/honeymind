from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request


def post_json(base_url: str, path: str, body: dict, api_key: str = "", timeout: float = 4.0) -> dict:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}{path}", data=json.dumps(body).encode(), headers=headers, method="POST"
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode())


class CachedLLMProvider:
    def __init__(
        self, api_key: str, model: str, base_url: str, timeout: float = 4.0, reasoning_effort: str = ""
    ) -> None:
        self.api_key = api_key
        self.model = model or "local"
        self.base_url = (base_url or "").rstrip("/")
        self.timeout = timeout
        self.reasoning_effort = reasoning_effort
        self.cache: dict[str, str] = {}

    def complete(self, system: str, user: str) -> str:
        if not self.base_url:
            return ""
        key = hashlib.sha256(f"{system}\n{user}".encode()).hexdigest()
        if key in self.cache:
            return self.cache[key]
        body = {
            "model": self.model,
            "max_tokens": 512,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if self.reasoning_effort:
            body["reasoning_effort"] = self.reasoning_effort
        try:
            payload = post_json(self.base_url, "/chat/completions", body, self.api_key, self.timeout)
            text = payload["choices"][0]["message"]["content"]
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError, OSError):
            return ""
        if not isinstance(text, str):
            return ""
        self.cache[key] = text
        return text


def build_llm_provider(
    provider: str, api_key: str, model: str, base_url: str, timeout: float = 4.0, reasoning_effort: str = ""
):
    if not provider or provider == "none":
        return None
    return CachedLLMProvider(api_key, model, base_url, timeout, reasoning_effort)
