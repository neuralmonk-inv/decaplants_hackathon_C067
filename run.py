#!/usr/bin/env python3
"""Rebuild the recommendation, holdout intervals and memo. Does not call the API."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from decaos.agent_flow import run_agent_sync  # noqa: E402


def main():
    result = run_agent_sync()
    recipe = result["recipe"]
    out = result["outcome"]
    print("LlamaIndex workflow:", " → ".join(step["name"] for step in result["steps"]))
    print("R-401 recipe:", recipe)
    print(
        f"yield {out['yield_pct']} {out['yield_pct_90pi']}  "
        f"I {out['impurity_pct']} {out['impurity_pct_90pi']}  "
        f"€/kg {out['cost_eur_per_kg']}  PMI {out['pmi']}"
    )
    print("wrote submission/recommendation.json, predictions.csv, memo.md, experiments/workflow_trace.json, data/medallion/")


if __name__ == "__main__":
    main()
