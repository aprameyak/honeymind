import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = ["README.md", "ARCHITECTURE.md", "datasets/README.md"]
TOKEN = re.compile(r"`([A-Za-z0-9_./-]+)`")


def looks_like_path(token: str) -> bool:
    if token.startswith("http") or token.startswith("/"):
        return False
    return "/" in token or token.endswith((".py", ".md", ".json", ".yml", ".yaml", ".txt", ".example"))


def test_docs_paths_exist():
    missing = []
    for name in FILES:
        text = (ROOT / name).read_text()
        for token in TOKEN.findall(text):
            if not looks_like_path(token):
                continue
            if not (ROOT / token).exists():
                missing.append(f"{name}: {token}")
    assert missing == []
