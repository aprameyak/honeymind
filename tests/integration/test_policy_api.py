def test_history_commands_drive_the_strategy():
    from api.main import _history_events
    from ml.features.extractor import normalize_action
    from models.schemas import DeceptionRequest

    req = DeceptionRequest(service="ssh", command="cat /opt/nectar/secrets.env", history=[{"command": "whoami"}])
    actions = [normalize_action(e["action"]) for e in _history_events(req)]
    assert actions == ["SYSTEM_DISCOVERY", "SYNTHETIC_SECRET_ACCESS"]
