import asyncio

from deception.shared import SharedActorState


def test_other_services_are_visible_and_bounded():
    state = SharedActorState(max_sources=2, max_actions=3)
    for i in range(5):
        state.record("a", "api", f"GET /{i}", "api_call")
    state.record("a", "ssh", "whoami", "command")
    assert [e["action"] for e in state.elsewhere("a", "ssh")] == ["GET /3", "GET /4"]
    state.record("b", "http", "GET /", "http_request")
    state.record("c", "http", "GET /", "http_request")
    assert [row["source"] for row in state.summary()] == ["b", "c"]


def test_a_secret_read_on_the_api_shapes_the_ssh_policy(monkeypatch):
    from api import main
    from ml.features.extractor import extract_features
    from models.schemas import DeceptionRequest

    shared = SharedActorState()
    shared.record("10.0.0.5", "api", "GET /v1/secrets/mirror", "artifact_access")
    monkeypatch.setattr(main, "shared_actors", shared)
    req = DeceptionRequest(service="ssh", command="whoami", behavior_hints={"source": "10.0.0.5"})
    assert extract_features(main._history_events(req))["deception_interaction_count"] == 1


def test_decoys_report_the_source_and_keep_one_session():
    from honeypots.api import app as api_decoy

    token = api_decoy.SOURCE.set("10.0.0.5")
    try:
        assert api_decoy.session_of(None) == api_decoy.session_of(None)
        sent = []

        class Client:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, json, headers):
                sent.append(json)

        original, api_decoy.httpx.AsyncClient = api_decoy.httpx.AsyncClient, Client
        try:
            asyncio.run(api_decoy.emit({"metadata": {"artifact": "x"}}))
        finally:
            api_decoy.httpx.AsyncClient = original
        assert sent[0]["metadata"] == {"artifact": "x", "source": "10.0.0.5"}
    finally:
        api_decoy.SOURCE.reset(token)


def test_artifact_routes_are_classified():
    from ml.features.extractor import normalize_action

    assert normalize_action("GET /v1/config", "artifact_access") == "CONFIG_DISCOVERY"
    assert normalize_action("GET /v1/secrets/mirror", "artifact_access") == "SYNTHETIC_SECRET_ACCESS"


def test_ingest_survives_losing_the_race_to_create_a_session():
    import uuid

    from sqlalchemy.exc import IntegrityError

    from models.schemas import EventIngest
    from services.analysis import TelemetryService

    winner = type("Row", (), {"id": uuid.uuid4(), "actor_label": None, "ended_at": None})()

    class Racing:
        def __init__(self):
            self.lookups = 0
            self.rolled_back = False

        async def get(self, model, key):
            self.lookups += 1
            return None if self.lookups == 1 else winner

        def add(self, row):
            pass

        async def flush(self):
            raise IntegrityError("insert", {}, Exception("duplicate"))

        async def rollback(self):
            self.rolled_back = True

        async def commit(self):
            pass

        async def refresh(self, row):
            pass

    db = Racing()
    payload = EventIngest(session_id=winner.id, service="api", action_type="api_call", action="GET /v1/hosts")
    session, _ = asyncio.run(TelemetryService(db).ingest(payload))
    assert session is winner and db.rolled_back
