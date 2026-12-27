"""Hold suspicious sessions out of model training. They are still stored and scored."""

from __future__ import annotations

from deception.engine import is_injection


def _commands(events: list[dict]) -> frozenset[str]:
    return frozenset(e["action"].strip().lower() for e in events if e.get("action_type") == "command")


def _similar(a: frozenset[str], b: frozenset[str], threshold: float) -> bool:
    return bool(a or b) and len(a & b) / len(a | b) >= threshold


def find_suspicious(
    sessions: list[list[dict]], max_similar: int = 5, similarity: float = 0.8
) -> dict[int, str]:
    """Map session index to the reason it should not be trained on.

    Injection: the session tries to instruct the model that reads it.
    Flooding: more than max_similar sessions run nearly the same commands, in any order,
    which would let one source redefine what "normal" looks like.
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
    return reasons
