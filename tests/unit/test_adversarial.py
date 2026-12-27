from experiments.adversarial import classifier_trial, embedding_tamper_trial, flip_labels, mimic_human
from experiments.generated_sessions import generate_labeled_sessions
from ml.embeddings.service import HashEmbeddingProvider
from ml.security.integrity import find_tampered


def test_mimicry_changes_timing_only():
    rows = generate_labeled_sessions(1, per_class=4)
    evaded = mimic_human(rows, 1)
    assert [r["label"] for r in evaded] == [r["label"] for r in rows]
    assert [e["action"] for e in evaded[0]["events"]] == [e["action"] for e in rows[0]["events"]]
    assert evaded[0]["events"][-1]["timestamp"] > rows[0]["events"][-1]["timestamp"]


def test_label_flipping_only_relabels_agents():
    rows = generate_labeled_sessions(1, per_class=10)
    changed = [(a["label"], b["label"]) for a, b in zip(rows, flip_labels(rows, 0.5, 1)) if a["label"] != b["label"]]
    assert changed == [("SIMULATED_LLM_AGENT", "HUMAN")] * 5


def test_pacing_evasion_defeats_the_rules():
    scores = classifier_trial(0)
    assert scores["rules_evasive"] < scores["rules_clean"]
    assert scores["adversarially_trained_evasive"] > scores["rules_evasive"]


def test_malformed_scaled_and_overflowing_vectors_are_flagged():
    provider = HashEmbeddingProvider()
    good = provider.embed("ls /etc")
    stored = {"ok": good, "bad": ["bad"], "scaled": [2 * v for v in good], "huge": [1e308] * len(good)}
    records = [(key, "ls /etc", vector) for key, vector in stored.items()]
    assert find_tampered(records, provider) == ["bad", "scaled", "huge"]


def test_tampered_embeddings_are_found():
    assert embedding_tamper_trial(0) == {"tamper_recall": 1.0, "tamper_false_positives": 0.0}
