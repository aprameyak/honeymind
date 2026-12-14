import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from ml.features.extractor import extract_features, normalize_action, build_session_summary
from ml.anomaly.detector import AnomalyDetector
from ml.clustering.service import ClusteringService
from ml.classification.actor import ActorClassifier
from scripts.run_evaluation import build_report
from tests.fixtures.sessions import HUMAN_LIKE_SESSION, LLM_AGENT_SESSION, SCANNER_SESSION


def _event(action, when, depth=0, action_type="command"):
    return {
        "timestamp": when,
        "action_type": action_type,
        "action": action,
        "session_depth": depth,
    }


def test_extract_features_one_event():
    when = datetime(2026, 9, 1, tzinfo=timezone.utc)
    feats = extract_features([_event("whoami", when)])
    assert feats["command_count"] == 1.0
    assert feats["session_duration"] == 0.0


def test_extract_features_identical_timestamps():
    when = datetime(2026, 9, 1, tzinfo=timezone.utc)
    feats = extract_features([_event("whoami", when), _event("id", when, depth=1)])
    assert feats["session_duration"] == 0.0
    assert feats["mean_interaction_delay"] == 0.0


def test_unknown_action_type_and_summary():
    assert normalize_action("whoami", "mystery") == "SYSTEM_DISCOVERY"
    assert "honeypot" in build_session_summary(["SYSTEM_DISCOVERY"], "ssh")


def test_anomaly_deterministic_and_small_fit():
    matrix = np.array(
        [
            list(extract_features(SCANNER_SESSION).values()),
            list(extract_features(HUMAN_LIKE_SESSION).values()),
            list(extract_features(LLM_AGENT_SESSION).values()),
        ],
        dtype=float,
    )
    first = AnomalyDetector(random_seed=42).fit(matrix).score_many(matrix)
    second = AnomalyDetector(random_seed=42).fit(matrix).score_many(matrix)
    assert first.scores == second.scores

    empty = AnomalyDetector(random_seed=42).fit(np.empty((0, matrix.shape[1])))
    score, flag, contrib = empty.score(matrix[0])
    assert score == 0.0
    assert flag is False
    assert contrib == {}

    one = AnomalyDetector(random_seed=42).fit(matrix[:1])
    scored, _, _ = one.score(matrix[0])
    assert 0.0 <= scored <= 1.0


def test_clustering_noise_single_and_identical():
    ids = ["a", "b", "c"]
    spread = np.array([[0.0, 0.0], [10.0, 10.0], [20.0, 0.0]], dtype=float)
    noise = ClusteringService(eps=0.01, min_samples=2).fit_predict(spread, ids)
    assert noise.labels == [-1, -1, -1]

    close = np.array([[0.0, 0.0], [0.05, 0.02], [0.02, 0.04]], dtype=float)
    grouped = ClusteringService(eps=1.0, min_samples=2).fit_predict(close, ids)
    assert len(set(grouped.labels) - {-1}) == 1

    same = np.array([[1.0, 1.0], [1.0, 1.0], [1.0, 1.0]], dtype=float)
    identical = ClusteringService(eps=0.5, min_samples=2).fit_predict(same, ids)
    assert len(set(identical.labels)) == 1
    assert identical.labels[0] != -1


def test_classifier_labels():
    clf = ActorClassifier()
    human = clf.classify(
        {
            "mean_interaction_delay": 4.0,
            "interaction_delay_variance": 1.5,
            "unique_command_ratio": 0.9,
            "repeated_command_ratio": 0.1,
            "reconnaissance_ratio": 0.2,
            "deception_interaction_count": 0.0,
            "session_depth": 4.0,
            "filesystem_access_ratio": 0.3,
        },
        ["SYSTEM_DISCOVERY", "FILE_READ"],
    )
    scripted = clf.classify(
        {
            "mean_interaction_delay": 0.05,
            "interaction_delay_variance": 0.001,
            "unique_command_ratio": 0.4,
            "repeated_command_ratio": 0.6,
            "reconnaissance_ratio": 0.8,
            "deception_interaction_count": 0.0,
            "session_depth": 3.0,
            "filesystem_access_ratio": 0.1,
        },
        ["SYSTEM_DISCOVERY", "SYSTEM_DISCOVERY"],
    )
    agent = clf.classify(
        {
            "mean_interaction_delay": 0.9,
            "interaction_delay_variance": 0.1,
            "unique_command_ratio": 0.9,
            "repeated_command_ratio": 0.1,
            "reconnaissance_ratio": 0.2,
            "deception_interaction_count": 3.0,
            "session_depth": 8.0,
            "filesystem_access_ratio": 0.5,
        },
        [
            "LOGIN_ATTEMPT",
            "SYSTEM_DISCOVERY",
            "DIRECTORY_ENUMERATION",
            "FILE_READ",
            "CONFIG_DISCOVERY",
            "SYNTHETIC_SECRET_ACCESS",
            "NETWORK_DISCOVERY",
        ],
    )
    unknown = clf.classify(
        {
            "mean_interaction_delay": 0.8,
            "interaction_delay_variance": 0.2,
            "unique_command_ratio": 0.8,
            "repeated_command_ratio": 0.2,
            "reconnaissance_ratio": 0.1,
            "deception_interaction_count": 0.0,
            "session_depth": 1.0,
            "filesystem_access_ratio": 0.0,
        },
        ["GENERIC_ACTION"],
    )
    assert human.label == "HUMAN"
    assert scripted.label == "SCRIPTED_AUTOMATION"
    assert agent.label == "SIMULATED_LLM_AGENT"
    assert unknown.label == "UNKNOWN"


def test_evaluation_reproducible():
    first = build_report()
    second = build_report()
    assert first == second
    generated = first["rq1_generated_actor_classification"]
    assert generated["test_sessions"] > 0
    assert "f1_macro_ci" in generated
    assert sum(generated["sessions_per_class"].values()) == generated["test_sessions"]
