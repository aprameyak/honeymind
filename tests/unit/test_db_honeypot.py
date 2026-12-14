import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "honeypots" / "db"))

from app import TABLES


def test_synthetic_tables_only():
    assert set(TABLES) == {"users", "orders", "credentials"}
    assert TABLES["credentials"][0]["secret"].startswith("nk_lab_synth")
