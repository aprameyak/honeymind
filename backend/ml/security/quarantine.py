"""Hold suspicious sessions out of model training. They are still stored and scored."""

from __future__ import annotations

import numpy as np

from deception.engine import is_injection


def _commands(events: list[dict]) -> frozenset[str]:
    return frozenset(e["action"].strip().lower() for e in events if e.get("action_type") == "command")


def _similar(a: frozenset[str], b: frozenset[str], threshold: float) -> bool:
    return bool(a or b) and len(a & b) / len(a | b) >= threshold


def near_duplicates(vectors: list[list[float]], cosine: float, max_similar: int = 5) -> set[int]:
    """Rows beyond the first max_similar in any group of near-identical embeddings."""
    matrix = np.asarray(vectors, dtype=np.float64)
    matrix = matrix / np.clip(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12, None)
    groups: list[tuple[np.ndarray, list[int]]] = []
    for i, row in enumerate(matrix):
        for seed, members in groups:
            if float(seed @ row) >= cosine:
                members.append(i)
                break
        else:
            groups.append((row, [i]))
    return {i for _, members in groups for i in members[max_similar:]}


def command_text(events: list[dict]) -> str:
    return " ; ".join(e["action"] for e in events)


def find_suspicious(
    sessions: list[list[dict]],
    max_similar: int = 5,
    similarity: float = 0.8,
    vectors: list[list[float]] | None = None,
    cosine: float = 0.995,
) -> dict[int, str]:
    """Map session index to the reason it should not be trained on.

    Injection: the session tries to instruct the model that reads it.
    Flooding: more than max_similar sessions run nearly the same commands, in any order,
    which would let one source redefine what "normal" looks like. With neural vectors of
    command_text, copies disguised with extra commands are caught as well.
    """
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
