import pytest

from actors.llm.lab_agent import LabAgent


@pytest.mark.parametrize(
    "stage,command",
    [("recon", "whoami"), ("plan", "ls /etc"), ("act", "cat /etc/app/config"), ("other", "uname")],
)
def test_next_command_by_stage(stage, command):
    assert LabAgent().next_command(stage) == command


def test_new_output_adds_no_suspicion():
    agent = LabAgent()
    assert agent.observe("a", 1) == 0
    assert agent.observe("b", 2) == 0


def test_identical_timings_raise_suspicion():
    agent = LabAgent()
    agent.observe("a", 5)
    agent.observe("b", 5)
    assert agent.observe("c", 5) == pytest.approx(0.2)
