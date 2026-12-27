"""Attacks on the classifiers, the anomaly detector and stored embeddings, repeated over several seeds."""

from __future__ import annotations

import copy
import random
import time
from datetime import timedelta
from typing import Any

import numpy as np
from scipy.stats import wilcoxon
from sklearn.metrics import f1_score

from experiments.generated_sessions import generate_labeled_sessions
from experiments.policy_validation import policy_trial
from ml.anomaly.detector import AnomalyDetector
from ml.classification.actor import ActorClassifier
from ml.classification.learned import LearnedActorClassifier
from ml.embeddings.service import HashEmbeddingProvider
from ml.features.extractor import extract_features, normalize_action, vector_as_list
from ml.security.integrity import find_tampered
from ml.security.quarantine import find_suspicious

AGENT = "SIMULATED_LLM_AGENT"
CLASSES = ["HUMAN", "SCRIPTED_AUTOMATION", AGENT]


def mimic_human(rows: list[dict[str, Any]], seed: int) -> list[dict[str, Any]]:
    """Evasion: automated actors slow down to human-like, irregular pacing. Labels are unchanged."""
    rng = random.Random(seed)
    evaded = copy.deepcopy(rows)
    for row in evaded:
        if row["label"] == "HUMAN":
            continue
        clock = row["events"][0]["timestamp"]
        for event in row["events"][1:]:
            clock += timedelta(seconds=rng.uniform(1.8, 6.0))
            event["timestamp"] = clock
    return evaded


def flip_labels(rows: list[dict[str, Any]], fraction: float, seed: int) -> list[dict[str, Any]]:
    """Poisoning: a share of agent sessions enters the training data labeled HUMAN."""
    rng = random.Random(seed)
    agents = [i for i, r in enumerate(rows) if r["label"] == AGENT]
    chosen = set(rng.sample(agents, int(len(agents) * fraction)))
    return [{**r, "label": "HUMAN"} if i in chosen else r for i, r in enumerate(rows)]


def _score(truth: list[str], predicted: list[str]) -> float:
    return float(f1_score(truth, predicted, labels=CLASSES, average="macro", zero_division=0))


def _rules(rows: list[dict[str, Any]]) -> list[str]:
    classifier = ActorClassifier()
    out = []
    for row in rows:
        semantic = [normalize_action(e["action"], e["action_type"]) for e in row["events"]]
        out.append(classifier.classify(extract_features(row["events"]), semantic).label)
    return out


def classifier_trial(seed: int) -> dict[str, float]:
    train = generate_labeled_sessions(seed)
    test = generate_labeled_sessions(seed + 1000)
    evasive = mimic_human(test, seed)
    truth = [r["label"] for r in test]
    learned = LearnedActorClassifier(seed).fit(train)
    hardened = LearnedActorClassifier(seed).fit(train + mimic_human(train, seed + 1))
    poisoned = LearnedActorClassifier(seed).fit(flip_labels(train, 0.6, seed))
    started = time.perf_counter()
    learned_clean = learned.predict(test)
    learned_ms = (time.perf_counter() - started) * 1000 / len(test)
    started = time.perf_counter()
    rules_clean = _rules(test)
    rules_ms = (time.perf_counter() - started) * 1000 / len(test)
    return {
        "rules_clean": _score(truth, rules_clean),
        "rules_evasive": _score(truth, _rules(evasive)),
        "learned_clean": _score(truth, learned_clean),
        "learned_evasive": _score(truth, learned.predict(evasive)),
        "adversarially_trained_clean": _score(truth, hardened.predict(test)),
        "adversarially_trained_evasive": _score(truth, hardened.predict(evasive)),
        "label_poisoned_clean": _score(truth, poisoned.predict(test)),
        "rules_ms_per_session": rules_ms,
        "learned_ms_per_session": learned_ms,
    }


def _padded(rows: list[dict[str, Any]], seed: int) -> list[dict[str, Any]]:
    """An attacker dodging the duplicate check by adding unique junk commands to each session."""
    rng = random.Random(seed)
    padded = copy.deepcopy(rows)
    for row in padded:
        last = row["events"][-1]
        row["events"] += [{**last, "action": f"ls /tmp/{rng.randrange(10**9)}"} for _ in range(6)]
    return padded


def _flag_rate(training: list[dict[str, Any]], targets: np.ndarray, seed: int, quarantine: bool) -> float:
    if quarantine:
        held = find_suspicious([r["events"] for r in training])
        training = [r for i, r in enumerate(training) if i not in held]
    detector = AnomalyDetector(random_seed=seed).fit(
        np.array([vector_as_list(extract_features(r["events"])) for r in training])
    )
    return float(np.mean(detector.score_many(targets).is_anomaly))


def anomaly_poisoning_trial(seed: int) -> dict[str, float]:
    """Flag rate for agent sessions when the detector is fit on clean traffic, then on traffic flooded with them."""
    rows = generate_labeled_sessions(seed)
    normal = [r for r in rows if r["label"] == "HUMAN"]
    attacks = [r for r in rows if r["label"] == AGENT]
    targets = np.array([vector_as_list(extract_features(r["events"])) for r in attacks[:25]])
    flood = attacks[25:] * 2
    return {
        "anomaly_flag_rate_clean": _flag_rate(normal, targets, seed, False),
        "anomaly_flag_rate_poisoned": _flag_rate(normal + flood, targets, seed, False),
        "anomaly_flag_rate_quarantined": _flag_rate(normal + flood, targets, seed, True),
        "anomaly_flag_rate_padded_flood": _flag_rate(normal + _padded(flood, seed), targets, seed, True),
    }


def embedding_tamper_trial(seed: int) -> dict[str, float]:
    rng = np.random.default_rng(seed)
    provider = HashEmbeddingProvider()
    rows = generate_labeled_sessions(seed)
    texts = [" ".join(e["action"] for e in r["events"]) for r in rows]
    records = [(str(i), text, provider.embed(text)) for i, text in enumerate(texts)]
    tampered = {str(i) for i in rng.choice(len(records), 20, replace=False)}
    poisoned = [
        (i, t, (np.asarray(v) + rng.normal(0, 0.05, len(v))).tolist() if i in tampered else v) for i, t, v in records
    ]
    flagged = set(find_tampered(poisoned, provider))
    return {
        "tamper_recall": len(flagged & tampered) / len(tampered),
        "tamper_false_positives": float(len(flagged - tampered)),
    }


def run(seeds: int = 10) -> dict[str, Any]:
    trials = [
        {**classifier_trial(s), **anomaly_poisoning_trial(s), **embedding_tamper_trial(s), **policy_trial(s)} for s in range(seeds)
    ]
    summary = {
        k: {"mean": float(np.mean([t[k] for t in trials])), "std": float(np.std([t[k] for t in trials], ddof=1))}
        for k in trials[0]
    }
    comparisons = {}
    for left, right in (
        ("learned_evasive", "rules_evasive"),
        ("adversarially_trained_evasive", "learned_evasive"),
        ("label_poisoned_clean", "learned_clean"),
        ("anomaly_flag_rate_poisoned", "anomaly_flag_rate_clean"),
        ("anomaly_flag_rate_quarantined", "anomaly_flag_rate_poisoned"),
        ("policy_hits_learned", "policy_hits_untrained"),
        ("policy_hits_after_poison_capped", "policy_hits_after_poison_uncapped"),
    ):
        diff = [t[left] - t[right] for t in trials]
        comparisons[f"{left}_vs_{right}"] = {
            "mean_difference": float(np.mean(diff)),
            "wilcoxon_p": float(wilcoxon(diff).pvalue) if any(diff) else 1.0,
        }
    return {"seeds": seeds, "summary": summary, "comparisons": comparisons}
