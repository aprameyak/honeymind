from experiments.generated_sessions import generate_labeled_sessions
from ml.classification.learned import recorded_agent_sessions, trained_classifier
from ml.features.extractor import extract_features, normalize_action


def test_recorded_sessions_cover_two_models():
    assert recorded_agent_sessions("qwen3.5") and recorded_agent_sessions("llama3.2")


def test_classify_matches_predict():
    model = trained_classifier()
    row = generate_labeled_sessions(7, per_class=1)[0]
    semantic = [normalize_action(e["action"], e["action_type"]) for e in row["events"]]
    result = model.classify(extract_features(row["events"]), semantic)
    assert result.label == model.predict([row])[0]
    assert abs(sum(result.likelihoods.values()) - 1) < 0.01
