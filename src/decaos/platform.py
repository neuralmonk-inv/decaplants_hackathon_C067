"""Reusable platform catalog and project health for the DecaOS UI.

The DP-7 project has real deterministic implementations for data cleaning,
endpoint statistics, heat balance, economics, optimisation and uncertainty.
The catalog makes those capabilities discoverable without pretending that
unavailable mechanistic data or external credentials exist.
"""

from __future__ import annotations

import json
from pathlib import Path

from decaos.clean import load_pack
from decaos.model import ProcessModel
from decaos.paths import DATA, DOCS, EXPERIMENTS, ROOT, SUBMISSION


def _json(path: Path, default=None):
    if not path.exists():
        return {} if default is None else default
    return json.loads(path.read_text(encoding="utf-8"))


def _stale_check():
    outputs = [SUBMISSION / "memo.md", SUBMISSION / "model_report.json", SUBMISSION / "recommendation.json"]
    inputs = [
        DATA / "lab_runs.csv",
        DATA / "holdout_plant_conditions.csv",
        DOCS / "equipment.md",
        DOCS / "materials_and_economics.md",
        EXPERIMENTS / "log.json",
    ]
    inputs += list((DATA / "eln").glob("*"))
    inputs += list((DATA / "pilot_batch_records").glob("*"))
    existing_outputs = [p for p in outputs if p.exists()]
    existing_inputs = [p for p in inputs if p.exists()]
    if not existing_outputs or not existing_inputs:
        return {"status": "unknown", "label": "Evidence state unavailable", "detail": "Required project artifacts are missing."}
    newest_input = max(p.stat().st_mtime for p in existing_inputs)
    oldest_output = min(p.stat().st_mtime for p in existing_outputs)
    stale = newest_input > oldest_output
    return {
        "status": "attention" if stale else "current",
        "label": "Decision package needs refresh" if stale else "Decision package is current",
        "detail": "New evidence is newer than at least one signed artifact." if stale else "All tracked evidence predates the decision package.",
    }


def current_decision():
    """The decision currently on disk, in the shape the workflow page renders."""
    trace = _json(EXPERIMENTS / "workflow_trace.json", {})
    report = _json(SUBMISSION / "model_report.json", {})
    recommendation = _json(SUBMISSION / "recommendation.json", {})
    steps = trace.get("steps") or []
    recipe = trace.get("recipe") or recommendation.get("plant_recipe_R401") or {}
    if not steps and not recipe:
        return None
    return {
        "engine": trace.get("engine") or "llama-index-workflows",
        "steps": steps,
        "recipe": recipe,
        "prediction": report.get("prediction") or {},
        "outcome": recommendation.get("predicted_plant_outcome") or {},
        "rationale": recommendation.get("one_line_rationale") or "",
        "stressed_margin_kW": report.get("stressed_margin_kW"),
        "stressed_overshoot_C": report.get("stressed_overshoot_C"),
        "wrote": [
            "submission/recommendation.json",
            "submission/predictions.csv",
            "submission/memo.md",
        ],
    }


def build_platform():
    report = _json(SUBMISSION / "model_report.json")
    recommendation = _json(SUBMISSION / "recommendation.json")
    prediction = report.get("prediction", {})
    fitted = ProcessModel(load_pack()).regression_view()
    recipe = recommendation.get("plant_recipe_R401", {})
    yield_floor = prediction.get("yield_lo90")
    internal_floor = 91.0
    guardrail = {
        "status": "attention" if yield_floor is not None and yield_floor < internal_floor else "clear",
        "label": "Internal guardrail needs reconciliation" if yield_floor is not None and yield_floor < internal_floor else "Internal guardrail clears",
        "detail": f"Registered specification is 90%; internal search guardrail is {internal_floor:.0f}%; current lower bound is {yield_floor:.2f}%." if yield_floor is not None else "No prediction interval is available.",
    }

    engines = [
        {"id": "statistics", "name": "Statistical modelling", "status": "live", "question": "What outcome should we expect?", "implementation": "Ridge on the 1 L sheet", "result": f"Yield R² {fitted['r2_yield']:.2f} · log impurity R² {fitted['r2_log_impurity']:.2f}", "evidence": f"{fitted['yield_equation']} {fitted['impurity_equation']}", "limitation": "Endpoint prediction on lab rows only. Pilots check it. They are not in the fit. Not a mechanistic kinetic model."},
        {"id": "thermodynamics", "name": "Thermodynamics", "status": "partial", "question": "What energy can the reaction release?", "implementation": "Measured RC1 enthalpy", "result": "205 kJ/mol B", "evidence": "ELN-0412 calorimetry", "limitation": "No general mixture property package connected."},
        {"id": "heat", "name": "Heat & mass balance", "status": "live", "question": "Can the target reactor remove the heat?", "implementation": "Semi-batch energy balance", "result": f"+{prediction.get('cooling_margin_kW', '—')} kW margin", "evidence": "RC1 + R-401 + pilot calibration", "limitation": "Plant process U is an engineering assumption."},
        {"id": "kinetics", "name": "Kinetic modelling", "status": "data-gap", "question": "How does composition change over time?", "implementation": "Empirical accumulation only", "result": "Mechanistic fit blocked", "evidence": "Endpoint HPLC only", "limitation": "Needs concentration-time data at multiple temperatures."},
        {"id": "optimisation", "name": "Constrained optimisation", "status": "live", "question": "Which candidate is robust and economical?", "implementation": "Grid + local search", "result": "2,880+ candidates screened", "evidence": "Quality + heat + cost + six gates", "limitation": "Bounded to supported DP-7 design space."},
        {"id": "uncertainty", "name": "Uncertainty analysis", "status": "live", "question": "How much should we trust the prediction?", "implementation": "Residual PI + scale multiplier", "result": f"{yield_floor}–{prediction.get('yield_hi90', '—')}% yield", "evidence": "Mobile-slurry residual calibration", "limitation": "1.35× plant multiplier is conservative, not coverage-proven."},
        {"id": "economics", "name": "Cost & sustainability", "status": "live", "question": "What does a passing batch cost?", "implementation": "Client scoring function", "result": f"€{prediction.get('cost_eur_per_kg', '—')}/kg · PMI {prediction.get('pmi', '—')}", "evidence": "Materials + waste + time + yield", "limitation": "Uses supplied static price basis."},
    ]

    return {
        "summary": {"project": "DP-7 → R-401", "live_engines": sum(e["status"] == "live" for e in engines), "total_engines": len(engines), "recipe": recipe, "prediction": prediction},
        "health": [_stale_check(), guardrail],
        "connectors": [
            {"name": "Customer ELN / CSV", "kind": "Proprietary evidence", "status": "connected", "use": "Experiments, calorimetry and failures", "records": "59 bronze records"},
            {"name": "Pilot & equipment files", "kind": "Engineering evidence", "status": "connected", "use": "Scale-up and reactor limits", "records": "5 pilot records · 3 reactors"},
            {"name": "PubChem", "kind": "Public properties", "status": "available", "use": "Compound identity and properties", "records": "Connector contract ready"},
            {"name": "NIST WebBook", "kind": "Thermophysical data", "status": "available", "use": "Thermodynamic properties", "records": "Connector contract ready"},
            {"name": "Open Reaction Database", "kind": "Reaction data", "status": "available", "use": "Structured reaction records", "records": "ORD-compatible schema planned"},
            {"name": "Literature / patents", "kind": "Scientific evidence", "status": "available", "use": "Prior art and supporting evidence", "records": "Credential/network connection required"},
        ],
        "graph": {
            "center": {"name": "Reaction DP-7", "type": "reaction"},
            "nodes": [
                {"name": "Materials", "detail": "A · B · Pd · 2-MeTHF", "type": "entity"},
                {"name": "Experiments", "detail": "54 lab · 5 pilot", "type": "evidence"},
                {"name": "Equipment", "detail": "R-01 · R-201 · R-401", "type": "equipment"},
                {"name": "Properties", "detail": "Cp · ΔH · density", "type": "property"},
                {"name": "Models", "detail": "quality · heat · cost", "type": "model"},
                {"name": "Documents", "detail": "ELN · batch · memo", "type": "document"},
            ],
        },
        "engines": engines,
        "tools": [
            {"name": "profile_dataset", "status": "live", "output": "quality flags + eligible rows"},
            {"name": "fit_regression", "status": "live", "output": "versioned coefficients + residuals"},
            {"name": "simulate_reactor", "status": "live", "output": "heat, overshoot, MTSR, margin"},
            {"name": "run_optimization", "status": "live", "output": "ranked feasible candidates"},
            {"name": "estimate_uncertainty", "status": "live", "output": "90% prediction intervals"},
            {"name": "calculate_cost", "status": "live", "output": "€/kg + PMI"},
            {"name": "search_evidence", "status": "live", "output": "cited Qdrant passages"},
            {"name": "propose_experiment", "status": "live", "output": "ranked approval queue"},
            {"name": "fit_kinetics", "status": "blocked", "output": "requires time-series data"},
            {"name": "query_properties", "status": "connector", "output": "public connector required"},
        ],
        "models": [
            {"id": "quality-ridge", "version": "3.0.0", "category": "statistics", "validation": f"{fitted['n_lab']} lab rows", "plant": False, "summary": f"λ {fitted['lam']:g}. Yield R² {fitted['r2_yield']:.2f}, residual σ {fitted['sigma_yield']:.2f} points. Log impurity R² {fitted['r2_log_impurity']:.2f}.", "equation": fitted["yield_equation"]},
            {"id": "batch-heat-balance", "version": "1.0.0", "category": "process engineering", "validation": "pilot calibrated", "plant": False},
            {"id": "cost-of-goods", "version": "2.0.0", "category": "economics", "validation": "challenge scorer", "plant": True},
            {"id": "prediction-interval", "version": "1.0.0", "category": "uncertainty", "validation": "residual calibrated", "plant": False},
        ],
        "applications": [
            {"name": "Recipe Optimizer", "status": "live", "detail": "Quality, cost, heat and robustness"},
            {"name": "Experiment Planner", "status": "live", "detail": "14-run approval-controlled plan"},
            {"name": "Scale-Up Simulator", "status": "live", "detail": "1 L → 50 L → 500 L comparison"},
            {"name": "Process Safety Studio", "status": "partial", "detail": "Cooling loss, MTSR and deviation checks"},
            {"name": "Cost Optimizer", "status": "live", "detail": "Materials, waste, time and throughput"},
            {"name": "Tech Transfer Studio", "status": "live", "detail": "Evidence-backed decision package"},
        ],
        "last_run": current_decision(),
        "workflow": [
            {"id": "load", "name": "Load experiments", "detail": "ELN + CSV + pilot records", "tools": ["search_experiments"]},
            {"id": "validate", "name": "Validate data", "detail": "Units · duplicates · provenance", "tools": ["profile_dataset"]},
            {"id": "model", "name": "Fit statistical model", "detail": "Predict endpoint quality", "tools": ["fit_regression"]},
            {"id": "simulate", "name": "Simulate reactor", "detail": "Physical constraints", "tools": ["simulate_reactor"]},
            {"id": "optimise", "name": "Optimize candidates", "detail": "Quality + cost + uncertainty", "tools": ["run_optimization", "calculate_cost"]},
            {"id": "evidence", "name": "Sufficient evidence?", "detail": "Critique + stopping rule", "tools": ["estimate_uncertainty"]},
            {"id": "experiment", "name": "Propose experiment", "detail": "Human approval → new evidence", "tools": ["propose_experiment"]},
            {"id": "review", "name": "Review recommendation", "detail": "Engineer approval → decision package", "tools": ["generate_transfer_report"]},
        ],
        "project_root": str(ROOT.name),
    }
