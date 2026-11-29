"""Write the medallion into the repository.

Bronze is a copy of the source files, units unchanged. Silver is one unit
system. Gold is the heat balance, the cost, and pass or fail. The model still
fits from the source files. These tables are that same result, on disk.
"""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

from decaos.clean import ELN_ONLY
from decaos.model import predict_holdouts
from decaos.paths import DATA, ROOT

MEDALLION = DATA / "medallion"
BRONZE = MEDALLION / "bronze"
SILVER = MEDALLION / "silver"
GOLD = MEDALLION / "gold"

_KNOBS = ("T", "eq_B", "solvent", "t_dose", "cat")


def write_medallion(pack, model=None):
    """Refresh bronze and silver. Gold is written once a fitted model is passed in."""
    _reset(BRONZE)
    _reset(SILVER)
    _write_bronze()
    n_silver = _write_silver(pack)
    n_gold = 0
    n_hold = 0
    if model is not None:
        _reset(GOLD)
        n_gold, n_hold = _write_gold(pack, model)
    _write_catalog(gold=model is not None, n_silver=n_silver, n_gold=n_gold, n_hold=n_hold)
    return {"bronze": len(pack["bronze"]), "silver": n_silver, "gold": n_gold, "holdouts": n_hold}


def _reset(directory: Path):
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True)


def _write_bronze():
    shutil.copyfile(DATA / "lab_runs.csv", BRONZE / "lab_runs.csv")
    shutil.copyfile(DATA / "holdout_plant_conditions.csv", BRONZE / "holdout_plant_conditions.csv")
    pilots = BRONZE / "pilots"
    pilots.mkdir()
    for path in sorted((DATA / "pilot_batch_records").glob("PB-*_batch_record.txt")):
        shutil.copyfile(path, pilots / path.name)
    (BRONZE / "eln_0702.json").write_text(
        json.dumps(ELN_ONLY, indent=2) + "\n",
        encoding="utf-8",
    )


def _cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def _csv(path: Path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        for row in rows:
            writer.writerow([_cell(value) for value in row])


def _write_silver(pack):
    header = [
        "run_id",
        "fidelity",
        "origin",
        "T_C",
        "eq_B",
        "solvent_L_per_kg",
        "t_dose_h",
        "cat_molpct",
        "yield_pct",
        "impurity_area_pct",
        "unreacted_A_pct",
        "T_max_C",
        "Tj_min_C",
        "pd_ppm",
        "flags",
        "include_in_fit",
        "note",
        "bronze_ref",
    ]
    rows = []
    jackets = []
    for run in pack["silver"]:
        rows.append(
            [
                run["run_id"],
                run["fidelity"],
                run["origin"],
                run["T"],
                run["eq_B"],
                run["solvent"],
                run["t_dose"],
                run["cat"],
                run["yield_pct"],
                run["impurity_pct"],
                run["unreacted_A_pct"],
                run["T_max"],
                run["Tj_min"],
                run["pd_ppm"],
                "|".join(run["flags"]),
                run["include_in_fit"],
                run["note"],
                run["bronze_ref"],
            ]
        )
        for point in run["trajectory"]:
            jackets.append([run["run_id"], point["t"], point["T"], point["Tj"], point["dosed"]])
    _csv(SILVER / "runs.csv", header, rows)
    _csv(
        SILVER / "pilot_jackets.csv",
        ["run_id", "t_h", "T_C", "Tj_C", "B_dosed_pct"],
        jackets,
    )
    return len(rows)


def _write_gold(pack, model):
    header = [
        "run_id",
        "fidelity",
        "include_in_fit",
        "T_C",
        "eq_B",
        "solvent_L_per_kg",
        "t_dose_h",
        "cat_molpct",
        "observed_yield_pct",
        "observed_impurity_pct",
        "observed_T_max_C",
        "T_eff_C",
        "overshoot_C",
        "mtsr_C",
        "cooling_margin_kW",
        "q_dose_kW",
        "q_cool_kW",
        "pred_yield_pct",
        "yield_lo90",
        "yield_hi90",
        "pred_impurity_pct",
        "impurity_lo90",
        "impurity_hi90",
        "pred_pd_ppm",
        "pd_lo90",
        "pd_hi90",
        "cost_eur_per_kg",
        "pmi",
        "pass_yield",
        "pass_impurity",
        "pass_pd",
        "pass_dose",
        "pass_heat",
        "pass_solvent",
        "all_pass",
    ]
    rows = []
    for run in pack["silver"]:
        base = [
            run["run_id"],
            run["fidelity"],
            run["include_in_fit"],
            run["T"],
            run["eq_B"],
            run["solvent"],
            run["t_dose"],
            run["cat"],
            run["yield_pct"],
            run["impurity_pct"],
            run["T_max"],
        ]
        if any(run[key] is None for key in _KNOBS):
            rows.append(base + [""] * (len(header) - len(base)))
            continue
        pred = model.predict(
            {
                "T": run["T"],
                "eq_B": run["eq_B"],
                "solvent": run["solvent"],
                "t_dose": run["t_dose"],
                "cat": run["cat"],
                "T_max": run.get("T_max"),
            },
            run["fidelity"] if run["fidelity"] in ("lab", "pilot", "plant") else "lab",
        )
        passed = pred["passes"]
        rows.append(
            base
            + [
                pred["T_eff"],
                pred["overshoot_C"],
                pred["mtsr_C"],
                pred["cooling_margin_kW"],
                pred["q_dose_kW"],
                pred["q_cool_kW"],
                pred["yield_pct"],
                pred["yield_lo90"],
                pred["yield_hi90"],
                pred["impurity_pct"],
                pred["impurity_lo90"],
                pred["impurity_hi90"],
                pred["pd_ppm"],
                pred["pd_lo90"],
                pred["pd_hi90"],
                pred["cost_eur_per_kg"],
                pred["pmi"],
                passed["yield"],
                passed["impurity"],
                passed["pd"],
                passed["dose"],
                passed["heat"],
                passed["solvent"],
                pred["all_pass"],
            ]
        )
    _csv(GOLD / "runs.csv", header, rows)

    hold_header = [
        "id",
        "T_C",
        "eq_B",
        "solvent_L_per_kg",
        "t_dose_h",
        "cat_molpct",
        "T_eff_C",
        "overshoot_C",
        "mtsr_C",
        "pred_yield_pct",
        "yield_lo90",
        "yield_hi90",
        "pred_impurity_pct",
        "impurity_lo90",
        "impurity_hi90",
        "pass_yield",
        "pass_impurity",
        "pass_heat",
        "all_pass",
    ]
    hold_rows = []
    for row in predict_holdouts(model, pack["holdouts"]):
        passed = row["passes"]
        hold_rows.append(
            [
                row["id"],
                row["T"],
                row["eq_B"],
                row["solvent"],
                row["t_dose"],
                row["cat"],
                row["T_eff"],
                row["overshoot_C"],
                row["mtsr_C"],
                row["yield_pct"],
                row["yield_lo90"],
                row["yield_hi90"],
                row["impurity_pct"],
                row["impurity_lo90"],
                row["impurity_hi90"],
                passed["yield"],
                passed["impurity"],
                passed["heat"],
                all(passed.values()),
            ]
        )
    _csv(GOLD / "holdouts.csv", hold_header, hold_rows)
    return len(rows), len(hold_rows)


def _write_catalog(gold, n_silver, n_gold, n_hold):
    pilot_names = ", ".join(path.stem.split("_")[0] for path in sorted((BRONZE / "pilots").glob("PB-*.txt")))
    rows = [
        ["Bronze", _rel(BRONZE / "lab_runs.csv"), "Sheet cells, including 176 F and both L-017 lines."],
        ["Bronze", _rel(BRONZE / "eln_0702.json"), "July runs as the notebook wrote them, in mL and grams."],
        ["Bronze", _rel(BRONZE / "pilots"), f"Jacket logs as written: {pilot_names}."],
        ["Bronze", _rel(BRONZE / "holdout_plant_conditions.csv"), "Ten plant conditions. No results."],
        ["Silver", _rel(SILVER / "runs.csv"), f"{n_silver} runs. °C, mol%, L/kg, hours, area%. Flags keep the translation."],
        ["Silver", _rel(SILVER / "pilot_jackets.csv"), "Pilot logs in hours and °C."],
    ]
    if gold:
        rows.append(
            ["Gold", _rel(GOLD / "runs.csv"), f"{n_gold} runs with jacket margin, the cooling-loss temperature, predicted intervals, cost on the plant scale, and pass or fail."]
        )
        rows.append(
            ["Gold", _rel(GOLD / "holdouts.csv"), f"{n_hold} plant intervals. These are predictions, not batches that ran."]
        )
    payload = {
        "rows": rows,
        "note": (
            "Bronze is a copy. Silver and gold are derived. "
            "python run.py rewrites this directory from the source files."
        ),
    }
    MEDALLION.mkdir(parents=True, exist_ok=True)
    (MEDALLION / "catalog.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()
