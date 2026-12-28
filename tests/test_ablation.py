import numpy as np

from experiments.ablation import _flood, _similar_to_many, representations
from ml.embeddings.service import HashEmbeddingProvider
from ml.security.quarantine import find_suspicious


def test_similarity_defense_keeps_the_first_copies_and_distinct_rows():
    matrix = np.array([[1.0, 0.0]] * 8 + [[0.0, 1.0]])
    assert _similar_to_many(matrix, 0.99) == {5, 6, 7}


def test_flood_copies_differ_enough_to_pass_the_command_set_rule():
    flood = _flood(0)
    held = find_suspicious([r["events"] for r in flood])
    assert len(flood) == 40 and len(held) < len(flood) / 2


def test_combined_representation_appends_the_embedding():
    represent = representations({"hash": HashEmbeddingProvider()})
    rows = _flood(0, 3)
    width = represent["behavior"](rows).shape[1] + represent["hash"](rows).shape[1]
    assert represent["behavior+hash"](rows).shape == (3, width)
