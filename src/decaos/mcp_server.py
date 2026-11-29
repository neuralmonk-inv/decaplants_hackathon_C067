"""MCP tools for the plant file. Read only.

Mounted on the FastAPI app at /mcp. A client can read the signed recipe,
check a jacket, and ask the file. None of these tools submit a run or
rewrite the recipe.
"""

from __future__ import annotations

import json

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

mcp = MCPServer(
    "DecaOS DP-7",
    instructions=(
        "You are reading the DP-7 plant file for reactor R-401. "
        "The signed recipe is fixed. These tools do not submit a lab or pilot run, "
        "do not write a setpoint, and do not change the recipe. "
        "Use heat_check to see a jacket. Use ask_plant_file for anything the sheet, "
        "the ELN, or the batch record should answer. If the file does not contain it, say so."
    ),
)

_BOUNDS = {
    "T": (60.0, 100.0, "°C"),
    "eq_B": (1.0, 1.5, "eq"),
    "solvent": (2.0, 8.0, "L/kg"),
    "t_dose": (0.5, 6.0, "h"),
    "cat": (0.5, 3.0, "mol%"),
}


def _round(value, digits):
    return round(float(value), digits)


def _recipe_file():
    from decaos.paths import SUBMISSION

    path = SUBMISSION / "recommendation.json"
    if not path.exists():
        raise ValueError("submission/recommendation.json is not in this folder. Run python run.py first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _check_condition(scale, T, eq_B, solvent, t_dose, cat):
    if scale not in ("lab", "pilot", "plant"):
        raise ValueError("scale is lab, pilot, or plant.")
    cond = {"T": T, "eq_B": eq_B, "solvent": solvent, "t_dose": t_dose, "cat": cat}
    for key, (low, high, unit) in _BOUNDS.items():
        value = float(cond[key])
        if value < low or value > high:
            raise ValueError(f"{key} must stay between {low:g} and {high:g} {unit}.")
        cond[key] = value
    return cond


@mcp.tool()
def signed_recipe() -> dict:
    """Return the R-401 recipe a person has already signed. Does not change it."""
    written = _recipe_file()
    recipe = written["plant_recipe_R401"]
    outcome = written["predicted_plant_outcome"]
    return {
        "candidate_id": written.get("candidate_id"),
        "recipe": recipe,
        "outcome": outcome,
        "rationale": written.get("one_line_rationale"),
        "mutable": False,
    }


@mcp.tool()
def heat_check(scale: str, T: float, eq_B: float, solvent: float, t_dose: float, cat: float) -> dict:
    """Jacket margin, overshoot and cooling-loss temperature for one condition.

    scale is lab (R-01), pilot (R-201), or plant (R-401). This does not sign
    the recipe and does not submit a run.
    """
    from decaos.heat import evaluate

    cond = _check_condition(scale, T, eq_B, solvent, t_dose, cat)
    result = evaluate(scale, cond)
    signed = _recipe_file()["plant_recipe_R401"]
    same = all(abs(cond[key] - float(signed[key])) < 1e-6 for key in signed)
    return {
        "scale": result["scale"],
        "reactor": result["reactor"],
        "conditions": cond,
        "cooling_margin_kW": _round(result["cooling_margin_kW"], 3),
        "overshoot_C": _round(result["overshoot_C"], 2),
        "T_eff": _round(result["T_eff"], 2),
        "q_dose_kW": _round(result["q_dose_kW"], 3),
        "q_cool_kW": _round(result["q_cool_kW"], 3),
        "accumulation": _round(result["accumulation"], 3),
        "mtsr_C": _round(result["mtsr_C"], 1),
        "Tj_min": result["Tj_min"],
        "matches_signed_recipe": same and scale == "plant",
        "signed": False,
    }


@mcp.tool()
def ask_plant_file(question: str, layer: str = "") -> dict:
    """Answer from the plant file. layer is bronze, silver, gold, decision, reference, or empty.

    The answer is quoted from retrieved passages. This does not call a language model.
    """
    from decaos.rag import ask

    chosen = layer.strip() or None
    found = ask(question, layer=chosen)
    return {
        "question": found["question"],
        "answer": found["answer"],
        "grounded": found["grounded"],
        "citations": found["citations"],
    }


@mcp.tool()
def experiment_budget() -> dict:
    """Remaining lab and pilot budget. Reads YOUR_TOKEN.txt on this machine and does not submit a run."""
    from decaos.live import account

    status = account()
    return {key: value for key, value in status.items() if "token" not in key.lower() or key == "note"}


@mcp.tool()
def workflow_trace() -> dict:
    """The five steps from the last offline workflow run. Does not start a new run."""
    from decaos.paths import EXPERIMENTS

    path = EXPERIMENTS / "workflow_trace.json"
    if not path.exists():
        return {
            "ran": False,
            "note": "python run.py writes this trace. That command does not call the MCP server.",
        }
    written = json.loads(path.read_text(encoding="utf-8"))
    return {
        "ran": True,
        "engine": written.get("engine"),
        "recipe": written.get("recipe"),
        "steps": written.get("steps") or [],
    }


mcp_http = mcp.streamable_http_app(
    streamable_http_path="/",
    json_response=True,
    stateless_http=True,
    host="127.0.0.1",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=["127.0.0.1:*", "localhost:*", "[::1]:*", "api:*"],
        allowed_origins=[
            "http://127.0.0.1:*",
            "http://localhost:*",
            "http://[::1]:*",
            "http://api:*",
        ],
    ),
)
