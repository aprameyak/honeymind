import numpy as np

from experiments.ablation import _flood, representations
from ml.embeddings.service import HashEmbeddingProvider
from ml.security.quarantine import find_suspicious, near_duplicates


def test_similarity_defense_keeps_the_first_copies_and_distinct_rows():
    matrix = np.array([[1.0, 0.0]] * 8 + [[0.0, 1.0]])
    assert near_duplicates(matrix, 0.99) == {5, 6, 7}


def test_flood_copies_differ_enough_to_pass_the_command_set_rule():
    flood = _flood(0)
    held = find_suspicious([r["events"] for r in flood])
    assert len(flood) == 40 and len(held) < len(flood) / 2


def test_combined_representation_appends_the_embedding():
    represent = representations({"hash": HashEmbeddingProvider()})
    rows = _flood(0, 3)
    width = represent["behavior"](rows).shape[1] + represent["hash"](rows).shape[1]
    assert represent["behavior+hash"](rows).shape == (3, width)


def test_embeddings_quarantine_copies_the_command_rule_misses():
    sessions = [[{"action_type": "command", "action": f"cmd{i}"}] for i in range(8)]
    assert find_suspicious(sessions) == {}
    held = find_suspicious(sessions, vectors=[[1.0, 0.0]] * 8)
    assert held == {5: "similar_embeddings", 6: "similar_embeddings", 7: "similar_embeddings"}


def test_overlapping_similar_rows_cannot_exceed_the_limit():
    angles = np.radians([-7, 4, -2, 4])
    matrix = np.column_stack([np.cos(angles), np.sin(angles)])
    assert near_duplicates(matrix, 0.99, max_similar=2) == {2}
