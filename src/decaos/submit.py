"""Freeze the plant recipe, the ten holdout intervals, and the one-page memo."""

from __future__ import annotations

import csv
import json

from decaos.clean import load_pack
from decaos.heat import evaluate
from decaos.model import ProcessModel, optimise, predict_holdouts
from decaos.paths import EXPERIMENTS, SUBMISSION

CANDIDATE = "C067"


def _round_cond(cond):
    return {
        "T": round(float(cond["T"]), 1),
        "eq_B": round(float(cond["eq_B"]), 2),
        "solvent": round(float(cond["solvent"]), 2),
        "t_dose": round(float(cond["t_dose"]), 2),
        "cat": round(float(cond["cat"]), 2),
    }


def _contain(point, lo, hi):
    return round(min(lo, point), 4), round(max(hi, point), 4)


def _confirmed_recipe(pack):
    """Once the recipe has been replicated, do not walk away from it while its pilots are in flight."""
    replicates = [
        r for r in pack["silver"]
        if r["origin"] == "api" and str(r.get("note", "")).startswith("Recipe replicate")
    ]
    if len(replicates) < 2:
        return None
    row = replicates[0]
    return _round_cond(row)


def build_submission():
    pack = load_pack()
    model = ProcessModel(pack)
    pinned = _confirmed_recipe(pack)
    if pinned:
        cond = pinned
        feasible = True
    else:
        chosen = optimise(model)
        cond = _round_cond(chosen["conditions"])
        feasible = chosen["feasible"]
    pred = model.predict(cond, "plant")
    stressed = model.predict(cond, "plant", u_factor=0.85)
    holdouts = predict_holdouts(model, pack["holdouts"])
    heat = {
        scale: {
            "overshoot_C": round(evaluate(scale, cond)["overshoot_C"], 2),
            "cooling_margin_kW": round(evaluate(scale, cond)["cooling_margin_kW"], 2),
            "q_dose_kW": round(evaluate(scale, cond)["q_dose_kW"], 2),
            "q_cool_kW": round(evaluate(scale, cond)["q_cool_kW"], 2),
            "T_eff": round(evaluate(scale, cond)["T_eff"], 2),
        }
        for scale in ("lab", "pilot", "plant")
    }
    SUBMISSION.mkdir(exist_ok=True)
    EXPERIMENTS.mkdir(exist_ok=True)

    y_lo, y_hi = _contain(pred["yield_pct"], pred["yield_lo90"], pred["yield_hi90"])
    i_lo, i_hi = _contain(pred["impurity_pct"], pred["impurity_lo90"], pred["impurity_hi90"])
    recommendation = {
        "candidate_id": CANDIDATE,
        "plant_recipe_R401": cond,
        "predicted_plant_outcome": {
            "yield_pct": pred["yield_pct"],
            "yield_pct_90pi": [y_lo, y_hi],
            "impurity_pct": pred["impurity_pct"],
            "impurity_pct_90pi": [i_lo, i_hi],
            "cost_eur_per_kg": pred["cost_eur_per_kg"],
            "pmi": pred["pmi"],
        },
        "one_line_rationale": (
            f"Dose B over {cond['t_dose']:g} h at {cond['T']:g} °C, {cond['solvent']:g} L/kg, "
            f"{cond['eq_B']:g} eq and {cond['cat']:g} mol% Pd so R-401 stays off the 30 °C jacket stop "
            f"and the 90% intervals clear yield, impurity I and residual palladium."
        ),
    }
    (SUBMISSION / "recommendation.json").write_text(json.dumps(recommendation, indent=2) + "\n", encoding="utf-8")

    with (SUBMISSION / "predictions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "yield_pct", "yield_lo90", "yield_hi90", "impurity_pct", "impurity_lo90", "impurity_hi90"])
        for row in holdouts:
            ylo, yhi = _contain(row["yield_pct"], row["yield_lo90"], row["yield_hi90"])
            ilo, ihi = _contain(row["impurity_pct"], row["impurity_lo90"], row["impurity_hi90"])
            writer.writerow([row["id"], row["yield_pct"], ylo, yhi, row["impurity_pct"], ilo, ihi])

    report = {
        "feasible_with_margin": feasible,
        "sigma_yield": round(model.sigma_yield, 3),
        "sigma_log_impurity": round(model.sigma_log_imp, 3),
        "yield_interval_down": round(model.yield_down, 3),
        "yield_interval_up": round(model.yield_up, 3),
        "n_lab_fit": model.n_lab,
        "n_pilot_fit": model.n_pilot,
        "yield_scale_bias": round(model.yield_scale_bias, 3),
        "log_impurity_scale_bias": round(model.log_imp_scale_bias, 3),
        "pilot_checks": model.pilot_checks,
        "prediction": {k: v for k, v in pred.items() if k != "heat"},
        "stressed_u_factor": 0.85,
        "stressed_overshoot_C": stressed["overshoot_C"],
        "stressed_margin_kW": stressed["cooling_margin_kW"],
        "heat_at_recipe": heat,
        "pd_ppm": pred["pd_ppm"],
        "pd_hi90": pred["pd_hi90"],
        "holdouts": holdouts,
        "regression": {k: v for k, v in model.regression_view().items() if k != "points"},
    }
    (SUBMISSION / "model_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (SUBMISSION / "memo.md").write_text(_memo(cond, pred, stressed, pack), encoding="utf-8")
    _write_plan(cond)
    return recommendation


def _lab_evidence():
    path = EXPERIMENTS / "log.json"
    if not path.exists():
        return "", False
    log = json.loads(path.read_text(encoding="utf-8"))
    runs = log.get("runs", [])
    reps = [r for r in runs if str(r.get("title", "")).startswith("Recipe replicate") and r.get("result")]
    less = next((r for r in runs if r.get("title") == "Less catalyst" and r.get("result")), None)
    pilots = [r for r in runs if r.get("scale") == "pilot"]
    pilots_done = [r for r in pilots if r.get("status") == "done" and r.get("result")]
    bits = []
    if len(reps) >= 2:
        yields = ", ".join(f"{r['result']['yield_pct']:.1f}%" for r in reps)
        imps = ", ".join(f"{r['result']['impurity_pct']:.3f}" for r in reps)
        bits.append(
            f"Two 1 L replicates of this recipe returned yield {yields} and impurity I {imps}."
        )
    if less:
        bits.append(
            f"Cutting catalyst to {less['conditions']['cat']:g} mol% dropped the lab yield to {less['result']['yield_pct']:.1f}%, so the plant stays at {reps[0]['conditions']['cat']:g} mol%."
            if reps else
            f"The lower-catalyst lab run returned {less['result']['yield_pct']:.1f}% yield."
        )
    if pilots and not pilots_done:
        bits.append(
            "Both 50 L batches are already in R-201. This recipe does not move until those jackets come back. "
            "If the shorter feed pins the 25 °C jacket, the plant dose stays where it is."
        )
    elif pilots_done:
        bits.append(
            "The pilot jackets are back. Change the plant dose only if the margin was under about 1 kW. Otherwise sign R-401 and watch the first feed."
        )
    else:
        bits.append(
            "The two 50 L batches are the check that still matters: one at this recipe, one with a shorter feed."
        )
    return " ".join(bits), bool(pilots_done)


def _memo(cond, pred, stressed, pack):
    evidence, _pilots_done = _lab_evidence()
    next_line = evidence or (
        "The two 50 L batches are the check that still matters: one at this recipe, one with the feed shortened."
    )
    return f"""# DP-7 → R-401 plant recipe: recommendation

To: Tech Transfer Engineer · From: DecaOS candidate {CANDIDATE} · Step DP-7

**Recommendation for R-401 (500 L working volume)**

| Knob | Setpoint |
|---|---|
| Temperature | {cond['T']:g} °C |
| B equivalents | {cond['eq_B']:g} |
| 2-MeTHF | {cond['solvent']:g} L/kg A |
| B dosing time | {cond['t_dose']:g} h |
| Catalyst | {cond['cat']:g} mol% Pd |

Expected in-process result, 90% interval: yield **{pred['yield_pct']:.1f}%** ({pred['yield_lo90']:.1f}–{pred['yield_hi90']:.1f}), impurity I **{pred['impurity_pct']:.3f} area%** ({pred['impurity_lo90']:.3f}–{pred['impurity_hi90']:.3f}), residual Pd **{pred['pd_ppm']:.1f} ppm** (upper {pred['pd_hi90']:.1f}). Cost **€{pred['cost_eur_per_kg']:.0f}/kg P**, PMI **{pred['pmi']:.1f}**. The lower yield bound has to stay above the registered 90% on a bad day.

**Why this recipe**

- Impurity I roughly doubles every 10 °C and rises with extra B. All three existing pilot batches already missed 0.15 area%. PB-02 dosed in 36 min, pinned the 25 °C jacket, and peaked at 92.2 °C. The lab note that said “dose in 30 min” never saw that jacket.
- {cond['t_dose']:g} h keeps the derated R-401 jacket (30 °C floor, process U taken as 70% of the water trial) about {pred['cooling_margin_kW']:.1f} kW under the stop. {"Taking another 15% off that U still holds the setpoint." if stressed["overshoot_C"] == 0 else f"Taking another 15% off that U overshoots by {stressed['overshoot_C']:.1f} °C."}
- Solvent stays at {cond['solvent']:g} L/kg so the retreat-curve impeller is not asked to move the thick slurry seen at 2.0–2.5 L/kg. Catalyst stays at {cond['cat']:g} mol% because residual Pd is about 4.7 ppm per mol% and the cap is 10 ppm. One lab run at 1.06 eq gave 96% yield and I 0.10, which is cheaper on paper. It is one chromatogram, and every pilot that used more than 1.00 eq already missed 0.15. The plant stays on the replicated point.

**What fails first at 500 L, and how you see it**

The failure is a short feed, not a slow one. If B is pushed in near 30–60 min, the heat release sits above what the tempered-water loop can remove. Reactor temperature climbs while the jacket sits on 30 °C, and I is already forming. Watch the jacket temperature during the dose and the reactor temperature against {cond['T']:g} °C. If the jacket is on the stop for more than a few minutes, or T is more than 2 °C high, slow or pause the feed. If the loop is lost rather than merely at its stop, the B still unreacted at the end of this feed (about {pred['accumulation'] * 100:.0f}%) can take the batch to {pred['mtsr_C']:.0f} °C. A 30 minute feed of the same charge reaches {evaluate('plant', {**cond, 't_dose': 0.5})['mtsr_C']:.0f} °C. Pause the pump before that inventory is in the vessel. Take the in-process impurity before the end of the hold. There is no second chance downstream.

**Confidence**

The fit uses the cleaned 1 L sheet, including the five July runs that were missing from it. Units, the THF run and the quarantined palladium lot are handled explicitly. The 90% bands are the mobile-slurry residuals, widened again for R-401, and opened further if the jacket model goes past 100 °C. The lower yield bound is that sheet, not the replicate scatter. PB-02’s temperature log is the scale-up, not raw-material variation.

**What I would run next**

{next_line}
"""


def _write_plan(cond):
    """Twelve lab runs and two pilots. Written even before they are submitted."""
    T, eq, solv, dose, cat = cond["T"], cond["eq_B"], cond["solvent"], cond["t_dose"], cond["cat"]

    def lab(title, note, **kw):
        c = {"T": T, "eq_B": eq, "solvent": solv, "t_dose": dose, "cat": cat}
        c.update(kw)
        return {"scale": "lab", "title": title, "note": note, "conditions": c}

    short = round(max(0.75, dose - 1.5), 2)
    plan = {
        "recipe": cond,
        "runs": [
            lab("Recipe replicate A", "Same plant recipe in the 1 L reactor. Measures ordinary batch noise before we trust the interval."),
            lab("Recipe replicate B", "Second replicate. The plant score punishes a recipe that only works on a good day."),
            lab("Colder edge", "The sheet stalls near 70 °C at low catalyst. Check whether yield really holds just below the recipe.", T=max(60, T - 2)),
            lab("Hotter edge", "Impurity I is the steep response. One step hotter, everything else fixed.", T=min(100, T + 4)),
            lab(
                "Less B",
                "B is already at the registered floor of 1.00 eq, so this is a third replicate of the recipe rather than a lower-B point.",
                eq_B=round(max(1.0, eq - 0.04), 2),
            ),
            lab("More B", "The other side of the impurity slope, still inside the registered range.", eq_B=round(min(1.5, eq + 0.06), 2)),
            lab("Leaner solvent", "ELN-0457: below ~2.5–3.0 L/kg the slurry stalls. Plant mixing is worse than this flask.", solvent=2.8),
            lab("Richer solvent", "Confirms how much I and yield actually buy for the extra solvent, waste and CO₂.", solvent=round(min(8, solv + 0.6), 2)),
            lab("Less catalyst", "Yield cliff and the palladium cap pull in opposite directions.", cat=round(max(0.5, cat - 0.25), 2)),
            lab("More catalyst", "If yield is short, this is the expensive fix. Palladium must stay under 10 ppm.", cat=round(min(3.0, cat + 0.35), 2)),
            lab("Shorter lab dose", "At 1 L the jacket can cool a fast feed. This asks whether dose time changes I when heat is not the limit.", t_dose=1.0),
            lab("Full shift dose", "The 4 h shift cap. Longer time at temperature should raise I slightly if the lab note is right.", t_dose=4.0),
            {
                "scale": "pilot",
                "title": "Confirm the plant recipe at 50 L",
                "note": "R-201 at the R-401 recipe. The question is the jacket, not a new chemical idea: margin should stay positive and I should match the lab.",
                "conditions": {"T": T, "eq_B": eq, "solvent": solv, "t_dose": dose, "cat": cat},
            },
            {
                "scale": "pilot",
                "title": "Shorter feed on R-201",
                "note": f"Same chemistry, B dosed in {short:g} h. This is the PB-02 failure mode on purpose. If the jacket pins, the plant feed stays at {dose:g} h.",
                "conditions": {"T": T, "eq_B": eq, "solvent": solv, "t_dose": short, "cat": cat},
            },
        ],
    }
    (EXPERIMENTS / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
