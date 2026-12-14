from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request


class CachedLLMProvider:
    def __init__(self, api_key: str, model: str, base_url: str, timeout: float = 4.0) -> None:
        self.api_key = api_key
        self.model = model or "local"
        self.base_url = (base_url or "").rstrip("/")
        self.timeout = timeout
        self.cache: dict[str, str] = {}

    def complete(self, system: str, user: str) -> str:
        if not self.base_url:
            return ""
        key = hashlib.sha256(f"{system}\n{user}".encode()).hexdigest()
        if key in self.cache:
            return self.cache[key]
        body = json.dumps(
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            }
        ).encode()
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}" if self.api_key else "",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode())
            text = payload["choices"][0]["message"]["content"]
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError, OSError):
            return ""
        if not isinstance(text, str):
            return ""
        self.cache[key] = text
        return text


def build_llm_provider(provider: str, api_key: str, model: str, base_url: str):
    if not provider or provider == "none":
        return None
    return CachedLLMProvider(api_key=api_key, model=model, base_url=base_url)
