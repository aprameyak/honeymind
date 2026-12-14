import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from deception.swarm import SwarmCoordinator
from experiments.lab_loop import run_lab_loop
from ml.classification.judgment import judge_session
from tests.fixtures.sessions import LLM_AGENT_SESSION, SCANNER_SESSION


def test_swarm_nodes_share_one_table(tmp_path):
    swarm = SwarmCoordinator(mode="qlearning", qtable_path=str(tmp_path / "shared.json"))
    swarm.register("node-a", "ssh")
    swarm.register("node-b", "http")
    state = {"session_depth": 4, "semantic_actions": ["SYSTEM_DISCOVERY"], "deception_mode": "adaptive"}
    first = swarm.decide("node-a", "s1", state, {"session_depth": 4, "reconnaissance_ratio": 0.5})
    second = swarm.decide("node-b", "s2", state, {"session_depth": 4, "reconnaissance_ratio": 0.5})
    assert first.strategy
    assert second.strategy
    assert swarm.shared_table() is swarm.policy.qlearning.q_table
    assert set(swarm.nodes) == {"node-a", "node-b"}


def test_judgment_and_lab_loop():
    judged = judge_session(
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
        ["CONFIG_DISCOVERY", "SYNTHETIC_SECRET_ACCESS", "NETWORK_DISCOVERY"],
        suspicion=0.2,
    )
    assert judged["label"] == "SIMULATED_LLM_AGENT"
    assert judged["adapt_deception"] is True
    result = run_lab_loop(LLM_AGENT_SESSION, ["deploy", "deploy", "Linux web-01"])
    assert result["commands"] == len(LLM_AGENT_SESSION)
    assert result["strategy"]
    scanner = run_lab_loop(SCANNER_SESSION)
    assert scanner["judgment"]["label"] in {"HUMAN", "SCRIPTED_AUTOMATION", "SIMULATED_LLM_AGENT", "UNKNOWN"}
