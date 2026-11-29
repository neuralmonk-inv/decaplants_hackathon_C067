"""The LlamaIndex workflow freezes the replicated recipe and does not touch the API."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from decaos.agent_flow import run_agent_sync


def test_workflow_pins_the_replicated_recipe():
    result = run_agent_sync()
    names = [step["name"] for step in result["steps"]]
    assert names == ["Ingest", "Model", "Designer", "Optimiser", "Brief"]
    recipe = result["recipe"]
    assert recipe["T"] == 74.0
    assert recipe["eq_B"] == 1.0
    assert recipe["solvent"] == 3.2
    assert recipe["t_dose"] == 3.25
    assert recipe["cat"] == 1.0
    assert result["outcome"]["yield_pct"] >= 90
    assert result["outcome"]["impurity_pct_90pi"][1] <= 0.15
    trace = (ROOT / "experiments" / "workflow_trace.json").read_text(encoding="utf-8")
    assert "llama-index-workflows" in trace
    assert "experiment API" in trace


if __name__ == "__main__":
    test_workflow_pins_the_replicated_recipe()
    print("ok")
