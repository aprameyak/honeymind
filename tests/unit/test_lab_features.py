import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from deception.evolver import FileStructureEvolver
from deception.engine import DeceptionEngine
from deception.llm import CachedLLMProvider
from events.bus import kafka_enabled, publish_event
from experiments.policy_compare import compare_policies
from actors.llm.lab_agent import LabAgent
from tests.fixtures.sessions import SCANNER_SESSION, LLM_AGENT_SESSION


def test_kafka_disabled_by_default(monkeypatch):
    monkeypatch.delenv("KAFKA_ENABLED", raising=False)
    assert kafka_enabled() is False
    assert publish_event({"session_id": "s"}) is False


def test_evolver_is_deterministic():
    files = {"/tmp/old.txt": "a", "/opt/nectar/secrets.env": "b", "/etc/hostname": "web-01"}
    visits = {"/opt/nectar/secrets.env": 3, "/etc/hostname": 1}
    first = FileStructureEvolver(seed=42).evolve(files, visits)
    second = FileStructureEvolver(seed=42).evolve(files, visits)
    assert first == second
    assert first != files or "/opt/nectar/secrets.env" in first


def test_llm_provider_falls_back_without_endpoint():
    provider = CachedLLMProvider(api_key="", model="local", base_url="", timeout=0.2)
    assert provider.complete("system", "user") == ""
    engine = DeceptionEngine(provider)
    result = engine.generate_response("s-llm", "not-a-real-command")
    assert "command not found" in result.response


def test_lab_agent_suspicion_stops():
    agent = LabAgent()
    agent.observe("same output", 12)
    agent.observe("same output", 12)
    agent.observe("same output synthetic", 12)
    agent.observe("same output", 12)
    assert agent.should_stop()
    assert agent.next_command("recon") == "exit"


def test_policy_compare_reports_runs(tmp_path):
    report = compare_policies([SCANNER_SESSION, LLM_AGENT_SESSION], str(tmp_path / "q.json"))
    assert report["runs"] == 2
    assert "rule_based_decoy_hit_rate" in report
    assert "qlearning_decoy_hit_rate" in report
