"""Bronze stays as written. Silver is one unit system with flags."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from decaos.paths import DATA, EXPERIMENTS

# July runs that never reached the master sheet. ELN-0702.
ELN_ONLY = [
    {
        "run_id": "L-041",
        "date": "2026-07-02",
        "chemist": "MLB",
        "mass_A_g": 250.0,
        "solvent_vol_mL": 625.0,
        "eq_B": 1.0,
        "t_dose_h": 3.0,
        "cat": 2.0,
        "T": 90.0,
        "yield_pct": 94.5,
        "impurity_pct": 0.459,
        "unreacted_A_pct": 4.93,
        "pd_ppm": 9.5,
        "source_note": "ELN-0702, not on the master sheet",
    },
    {
        "run_id": "L-042",
        "date": "2026-07-03",
        "chemist": "TPN",
        "mass_A_g": 152.3,
        "solvent_vol_mL": 760.0,
        "eq_B": 1.1,
        "t_dose_h": 0.5,
        "cat": 2.0,
        "T": 85.0,
        "yield_pct": 99.8,
        "impurity_pct": 0.195,
        "unreacted_A_pct": 0.29,
        "pd_ppm": None,
        "source_note": "ELN-0702, not on the master sheet",
    },
    {
        "run_id": "L-043",
        "date": "2026-07-06",
        "chemist": "MLB",
        "mass_A_g": 197.4,
        "solvent_vol_mL": 690.0,
        "eq_B": 1.1,
        "t_dose_h": 0.5,
        "cat": 1.0,
        "T": 90.0,
        "yield_pct": 99.5,
        "impurity_pct": 0.337,
        "unreacted_A_pct": 0.28,
        "pd_ppm": 4.9,
        "source_note": "ELN-0702, not on the master sheet",
    },
    {
        "run_id": "L-044",
        "date": "2026-07-11",
        "chemist": "TPN",
        "mass_A_g": 200.0,
        "solvent_vol_mL": 700.0,
        "eq_B": 1.0,
        "t_dose_h": 1.0,
        "cat": 0.75,
        "T": 95.0,
        "yield_pct": 97.2,
        "impurity_pct": 0.275,
        "unreacted_A_pct": 2.97,
        "pd_ppm": None,
        "source_note": "ELN-0702, not on the master sheet",
    },
    {
        "run_id": "L-045",
        "date": "2026-07-14",
        "chemist": "SDA",
        "mass_A_g": 222.2,
        "solvent_vol_mL": 665.0,
        "eq_B": 1.0,
        "t_dose_h": 1.0,
        "cat": 1.0,
        "T": 80.0,
        "yield_pct": 95.1,
        "impurity_pct": 0.107,
        "unreacted_A_pct": 4.59,
        "pd_ppm": 4.5,
        "source_note": "ELN-0702, dropwise about 1 h",
    },
]


def _blank(value):
    return value is None or str(value).strip() == ""


def _float(value):
    if _blank(value):
        return None
    return float(str(value).strip())


def parse_temp_c(text):
    if _blank(text):
        return None, False
    raw = str(text).strip()
    fahrenheit = "f" in raw.lower() and "c" not in raw.lower()
    match = re.search(r"(\d+(?:\.\d+)?)", raw)
    if not match:
        return None, fahrenheit
    value = float(match.group(1))
    if fahrenheit:
        value = (value - 32.0) * 5.0 / 9.0
    return value, fahrenheit


def parse_cat_molpct(text):
    if _blank(text):
        return None, False
    raw = str(text).strip().lower()
    match = re.search(r"(\d+(?:\.\d+)?)", raw)
    if not match:
        return None, False
    value = float(match.group(1))
    as_eq = "eq" in raw
    if as_eq:
        value *= 100.0
    return value, as_eq


def parse_dose_h(text):
    if _blank(text):
        return None
    compact = re.sub(r"\s+", "", str(text).strip().lower())
    compact = compact.replace("dropwise~", "").replace("~", "")
    hours = re.fullmatch(r"(\d+(?:\.\d+)?)h", compact)
    if hours:
        return float(hours.group(1))
    minutes = re.fullmatch(r"(\d+(?:\.\d+)?)min", compact)
    if minutes:
        return float(minutes.group(1)) / 60.0
    return None


def parse_impurity(text):
    if _blank(text):
        return None, False
    value = float(str(text).strip())
    # L-038 was copied from a report that uses ppm. 4370 area% is not a real HPLC result.
    if value > 20:
        return value / 10000.0, True
    return value, False


def _run(
    *,
    run_id,
    fidelity,
    origin,
    T,
    eq_B,
    solvent,
    t_dose,
    cat,
    yield_pct,
    impurity_pct,
    unreacted_A_pct=None,
    T_max=None,
    Tj_min=None,
    pd_ppm=None,
    flags=None,
    include_in_fit=True,
    note="",
    trajectory=None,
    bronze_ref=None,
):
    flags = list(flags or [])
    needed = [T, eq_B, solvent, t_dose, cat, yield_pct, impurity_pct]
    if any(v is None for v in needed):
        include_in_fit = False
        if "incomplete" not in flags:
            flags.append("incomplete")
    if "wrong_solvent" in flags or "bad_catalyst_lot" in flags:
        include_in_fit = False
    return {
        "run_id": run_id,
        "fidelity": fidelity,
        "origin": origin,
        "T": T,
        "eq_B": eq_B,
        "solvent": solvent,
        "t_dose": t_dose,
        "cat": cat,
        "yield_pct": yield_pct,
        "impurity_pct": impurity_pct,
        "unreacted_A_pct": unreacted_A_pct,
        "T_max": T_max,
        "Tj_min": Tj_min,
        "pd_ppm": pd_ppm,
        "flags": flags,
        "include_in_fit": include_in_fit,
        "note": note,
        "trajectory": trajectory or [],
        "bronze_ref": bronze_ref,
    }


def _lab_from_csv_row(row, index):
    flags = []
    T, was_f = parse_temp_c(row.get("T_set"))
    if was_f:
        flags.append("temp_was_fahrenheit")
    cat, was_eq = parse_cat_molpct(row.get("cat_loading"))
    if was_eq:
        flags.append("cat_was_equivalents")
    impurity, was_ppm = parse_impurity(row.get("HPLC_imp_I_area%"))
    if was_ppm:
        flags.append("impurity_was_ppm")
    mass = _float(row.get("mass_A_g"))
    vol = _float(row.get("solvent_vol_mL"))
    solvent = (vol / mass) if mass and vol else None
    solvent_name = (row.get("solvent") or "").strip()
    comment = (row.get("comments") or "").strip()
    if solvent_name and solvent_name != "2-MeTHF":
        flags.append("wrong_solvent")
    if "24-118" in comment or "new supplier" in comment.lower():
        flags.append("bad_catalyst_lot")
    if "thick" in comment.lower() or (solvent is not None and solvent < 2.6):
        flags.append("slurry_risk")
    eq_B = _float(row.get("B_equiv"))
    if eq_B is None:
        flags.append("missing_eq_B")
    T_max, _ = parse_temp_c(row.get("Tmax_obs_C"))
    return _run(
        run_id=row.get("run_id"),
        fidelity="lab",
        origin="lab_sheet",
        T=T,
        eq_B=eq_B,
        solvent=solvent,
        t_dose=parse_dose_h(row.get("B_addition")),
        cat=cat,
        yield_pct=_float(row.get("HPLC_assay_yield_%")),
        impurity_pct=impurity,
        unreacted_A_pct=_float(row.get("unreacted_A_%")),
        T_max=T_max,
        pd_ppm=_float(row.get("Pd_ICP_ppm")),
        flags=flags,
        note=comment,
        bronze_ref=index,
    )


def load_lab_sheet(path: Path | None = None):
    path = path or DATA / "lab_runs.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    bronze = []
    for index, row in enumerate(rows):
        bronze.append(
            {
                "kind": "lab_row",
                "run_id": row.get("run_id"),
                "as_written": {k: (v if v != "" else None) for k, v in row.items()},
            }
        )
    grouped = {}
    for index, row in enumerate(rows):
        grouped.setdefault(row.get("run_id"), []).append((index, row))

    silver = []
    for run_id, items in grouped.items():
        if len(items) == 1:
            silver.append(_lab_from_csv_row(items[0][1], items[0][0]))
            continue
        # ELN-0620: the re-entered row may contain the typo, and the paper value
        # is the one to trust. Yield 98% with 11% unreacted A does not close.
        # Yield 89% does. Keep the row that obeys the mass balance.
        def _closes(item):
            y = _float(item[1].get("HPLC_assay_yield_%"))
            a = _float(item[1].get("unreacted_A_%"))
            if y is None or a is None:
                return False
            return y + a <= 103.0

        closing = [item for item in items if _closes(item)]
        kept = closing[0] if closing else items[0]
        dropped = [item for item in items if item is not kept]
        cleaned = _lab_from_csv_row(kept[1], kept[0])
        cleaned["flags"].append("mass_balance_kept")
        cleaned["note"] = (cleaned["note"] + " Duplicate L-017: kept the yield that closes with unreacted A.").strip()
        silver.append(cleaned)
        for index, row in dropped:
            ghost = _lab_from_csv_row(row, index)
            ghost["include_in_fit"] = False
            ghost["flags"].append("duplicate_dropped")
            ghost["run_id"] = f"{run_id}-dup"
            silver.append(ghost)
    return bronze, silver


def load_eln_only():
    runs = []
    for item in ELN_ONLY:
        solvent = item["solvent_vol_mL"] / item["mass_A_g"]
        flags = ["from_eln"]
        if solvent < 2.6:
            flags.append("slurry_risk")
        runs.append(
            _run(
                run_id=item["run_id"],
                fidelity="lab",
                origin="eln",
                T=item["T"],
                eq_B=item["eq_B"],
                solvent=solvent,
                t_dose=item["t_dose_h"],
                cat=item["cat"],
                yield_pct=item["yield_pct"],
                impurity_pct=item["impurity_pct"],
                unreacted_A_pct=item["unreacted_A_pct"],
                pd_ppm=item["pd_ppm"],
                flags=flags,
                note=item["source_note"],
            )
        )
    return runs


def _pilot_trajectory(text):
    points = []
    for line in text.splitlines():
        nums = re.findall(r"-?\d+\.\d+|-?\d+", line.strip())
        # Data lines are four numbers and nothing else: t, T, Tj, dosed%.
        if len(nums) == 4 and re.fullmatch(r"[\d.\s]+", line.strip()):
            t, T, Tj, dosed = map(float, nums)
            if 0 <= t <= 12 and -20 <= Tj <= 200 and 0 <= dosed <= 100:
                points.append({"t": t, "T": T, "Tj": Tj, "dosed": dosed})
    return points


def load_pilots(directory: Path | None = None):
    directory = directory or DATA / "pilot_batch_records"
    bronze = []
    silver = []
    for path in sorted(directory.glob("PB-*_batch_record.txt")):
        text = path.read_text(encoding="utf-8")
        bronze.append({"kind": "pilot_record", "run_id": path.name.split("_")[0], "as_written": text})
        trajectory = _pilot_trajectory(text)
        T_max = max(p["T"] for p in trajectory)
        Tj_min = min(p["Tj"] for p in trajectory)
        solvent = float(re.search(r"\(([0-9.]+)\s*L/kg\)", text).group(1))
        cat = float(re.search(r"Pd catalyst \.+ ([0-9.]+) mol%", text).group(1))
        setpoint = float(re.search(r"Setpoint \.+ ([0-9.]+)", text).group(1))
        eq_B = float(re.search(r"([0-9.]+)\s*eq", text).group(1))
        minutes = float(re.search(r"dosed over ([0-9.]+) min", text).group(1))
        ipc = re.search(
            r"P assay yield ([0-9.]+) %, I ([0-9.]+) area%, A ([0-9.]+) %",
            text,
        )
        pd = float(re.search(r"Pd \(ICP-MS\) ([0-9.]+) ppm", text).group(1))
        remarks = ""
        remark_match = re.search(r"Operator remarks:\s*(.*)", text)
        if remark_match:
            remarks = remark_match.group(1).strip()
        flags = []
        if T_max > setpoint + 2:
            flags.append("jacket_excursion")
        silver.append(
            _run(
                run_id=path.name.split("_")[0],
                fidelity="pilot",
                origin="batch_record",
                T=setpoint,
                eq_B=eq_B,
                solvent=solvent,
                t_dose=minutes / 60.0,
                cat=cat,
                yield_pct=float(ipc.group(1)),
                impurity_pct=float(ipc.group(2)),
                unreacted_A_pct=float(ipc.group(3)),
                T_max=T_max,
                Tj_min=Tj_min,
                pd_ppm=pd,
                flags=flags,
                note=remarks,
                trajectory=trajectory,
            )
        )
    return bronze, silver


def load_holdouts(path: Path | None = None):
    path = path or DATA / "holdout_plant_conditions.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    bronze = [{"kind": "holdout", "run_id": row["id"], "as_written": row} for row in rows]
    holdouts = []
    for row in rows:
        holdouts.append(
            {
                "run_id": row["id"],
                "fidelity": "plant",
                "T": float(row["T"]),
                "eq_B": float(row["eq_B"]),
                "solvent": float(row["solvent"]),
                "t_dose": float(row["t_dose"]),
                "cat": float(row["cat"]),
            }
        )
    return bronze, holdouts


def load_experiment_log(path: Path | None = None):
    path = path or EXPERIMENTS / "log.json"
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    runs = []
    for item in payload.get("runs", []):
        result = item.get("result") or {}
        if item.get("status") != "done" or not result:
            continue
        fidelity = "pilot" if item.get("scale") == "pilot" else "lab"
        cond = item["conditions"]
        runs.append(
            _run(
                run_id=f"X-{item.get('id')}",
                fidelity=fidelity,
                origin="api",
                T=float(cond["T"]),
                eq_B=float(cond["eq_B"]),
                solvent=float(cond["solvent"]),
                t_dose=float(cond["t_dose"]),
                cat=float(cond["cat"]),
                yield_pct=result.get("yield_pct"),
                impurity_pct=result.get("impurity_pct"),
                unreacted_A_pct=result.get("unreacted_A_pct"),
                T_max=result.get("T_max"),
                pd_ppm=result.get("pd_ppm"),
                flags=["from_api"],
                note=item.get("note") or "",
            )
        )
    return runs


def load_pack():
    lab_bronze, lab_silver = load_lab_sheet()
    eln = load_eln_only()
    pilot_bronze, pilots = load_pilots()
    hold_bronze, holdouts = load_holdouts()
    api_runs = load_experiment_log()
    silver = lab_silver + eln + pilots + api_runs
    issues = []
    for run in silver:
        if run["flags"]:
            issues.append(
                {
                    "run_id": run["run_id"],
                    "flags": run["flags"],
                    "include_in_fit": run["include_in_fit"],
                    "note": run["note"],
                }
            )
    return {
        "bronze": lab_bronze + [{"kind": "eln", "run_id": r["run_id"], "as_written": r["note"]} for r in eln] + pilot_bronze + hold_bronze,
        "silver": silver,
        "pilots": pilots,
        "holdouts": holdouts,
        "issues": issues,
        "fit_rows": [r for r in silver if r["include_in_fit"]],
    }
