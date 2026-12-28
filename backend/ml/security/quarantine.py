from __future__ import annotations

import numpy as np

from deception.engine import is_injection


def _commands(events: list[dict]) -> frozenset[str]:
    return frozenset(e["action"].strip().lower() for e in events if e.get("action_type") == "command")


def _similar(a: frozenset[str], b: frozenset[str], threshold: float) -> bool:
    return bool(a or b) and len(a & b) / len(a | b) >= threshold


def near_duplicates(vectors: list[list[float]], cosine: float, max_similar: int = 5) -> set[int]:
    matrix = np.asarray(vectors, dtype=np.float64)
    matrix = matrix / np.clip(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12, None)
    kept: list[int] = []
    held = set()
    for i, row in enumerate(matrix):
        if int(np.sum(matrix[kept] @ row >= cosine)) >= max_similar:
            held.add(i)
        else:
            kept.append(i)
    return held


def command_text(events: list[dict]) -> str:
    return " ; ".join(e["action"] for e in events)


def find_suspicious(
    sessions: list[list[dict]],
    max_similar: int = 5,
    similarity: float = 0.8,
    vectors: list[list[float]] | None = None,
    cosine: float = 0.995,
) -> dict[int, str]:
    reasons = {
        i: "prompt_injection"
        for i, events in enumerate(sessions)
        if any(is_injection(e["action"]) for e in events)
    }
    groups: list[tuple[frozenset[str], list[int]]] = []
    for i, events in enumerate(sessions):
        commands = _commands(events)
        for seed, members in groups:
            if _similar(seed, commands, similarity):
                members.append(i)
                break
        else:
            groups.append((commands, [i]))
    for _, members in groups:
        if len(members) > max_similar:
            for i in members[max_similar:]:
                reasons.setdefault(i, "flooding")
    if vectors is not None and len(vectors):
        for i in sorted(near_duplicates(vectors, cosine, max_similar)):
            reasons.setdefault(i, "similar_embeddings")
    return reasons
