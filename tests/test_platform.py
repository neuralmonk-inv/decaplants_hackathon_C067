"""Platform catalog exposes real capabilities and honest scientific gaps."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from decaos.platform import build_platform


def test_platform_catalog():
    platform = build_platform()
    assert platform["summary"]["project"] == "DP-7 → R-401"
    assert platform["summary"]["live_engines"] >= 5
    assert any(engine["id"] == "heat" and engine["status"] == "live" for engine in platform["engines"])
    assert any(engine["id"] == "kinetics" and engine["status"] == "data-gap" for engine in platform["engines"])
    assert any(tool["name"] == "simulate_reactor" and tool["status"] == "live" for tool in platform["tools"])
    assert any(connector["name"] == "PubChem" and connector["status"] != "connected" for connector in platform["connectors"])
    assert len(platform["workflow"]) == 8
    assert platform["last_run"]["recipe"]["T"] == 74.0
    assert [step["name"] for step in platform["last_run"]["steps"]] == [
        "Ingest",
        "Model",
        "Designer",
        "Optimiser",
        "Brief",
    ]


if __name__ == "__main__":
    test_platform_catalog()
    print("ok")
