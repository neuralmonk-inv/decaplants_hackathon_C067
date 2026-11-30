"""The LlamaIndex workflow freezes the replicated recipe and does not touch the API."""

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from decaos.agent_flow import iter_agent


async def _collect():
    return [event async for event in iter_agent()]


def test_workflow_pins_the_replicated_recipe():
    events = asyncio.run(_collect())
    names = [event["name"] for event in events if event["type"] == "step"]
    result = events[-1]["result"]
    assert events[0]["type"] == "start"
    assert events[-1]["type"] == "done"
    assert names == [step["name"] for step in result["steps"]]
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
