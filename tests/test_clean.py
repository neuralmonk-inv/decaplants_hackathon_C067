"""Checks the brief asked for, plus the heat balance against the three pilots."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from decaos.clean import load_pack
from decaos.heat import evaluate
from decaos.medallion import BRONZE, GOLD, SILVER, write_medallion
from decaos.model import ProcessModel, optimise, predict_holdouts


def test_units_and_exclusions():
    pack = load_pack()
    by_id = {r["run_id"]: r for r in pack["silver"]}
    assert abs(by_id["L-005"]["T"] - 80.0) < 0.05
    assert "temp_was_fahrenheit" in by_id["L-005"]["flags"]
    assert abs(by_id["L-028"]["T"] - 75.0) < 0.05
    assert abs(by_id["L-009"]["cat"] - 0.5) < 1e-6
    assert abs(by_id["L-034"]["cat"] - 2.0) < 1e-6
    assert abs(by_id["L-038"]["impurity_pct"] - 0.437) < 1e-6
    assert by_id["L-015"]["include_in_fit"] is False
    assert by_id["L-026"]["include_in_fit"] is False
    assert by_id["L-017"]["yield_pct"] == 89.0
    assert by_id["L-017-dup"]["include_in_fit"] is False
    for run_id in ("L-041", "L-042", "L-043", "L-044", "L-045"):
        assert by_id[run_id]["origin"] == "eln"
        assert by_id[run_id]["include_in_fit"] is True


def test_medallion_files_keep_the_original_units():
    pack = load_pack()
    model = ProcessModel(pack)
    written = write_medallion(pack, model)
    assert written["silver"] == len(pack["silver"])
    assert written["holdouts"] == len(pack["holdouts"])
    bronze = (BRONZE / "lab_runs.csv").read_text(encoding="utf-8")
    assert "176 F" in bronze
    assert bronze.count("L-017,") == 2
    silver = (SILVER / "runs.csv").read_text(encoding="utf-8")
    assert "L-005" in silver
    assert "176 F" not in silver
    assert "L-017-dup" in silver
    gold = (GOLD / "runs.csv").read_text(encoding="utf-8")
    assert "PB-02" in gold
    assert "overshoot_C" in gold
    holdouts = (GOLD / "holdouts.csv").read_text(encoding="utf-8")
    assert "H01" in holdouts
    jackets = (SILVER / "pilot_jackets.csv").read_text(encoding="utf-8")
    assert "t_h" in jackets


def test_a_short_feed_leaves_a_hotter_cooling_loss():
    recipe = {"T": 74.0, "eq_B": 1.0, "solvent": 3.2, "t_dose": 3.25, "cat": 1.0}
    signed = evaluate("plant", recipe)
    rushed = evaluate("plant", {**recipe, "t_dose": 0.5})
    flask = evaluate("lab", recipe)
    assert signed["overshoot_C"] < 0.5
    assert signed["mtsr_C"] > recipe["T"] + 20
    assert rushed["mtsr_C"] > signed["mtsr_C"] + 15
    assert abs(flask["mtsr_C"] - signed["mtsr_C"]) < 0.05


def test_pilot_heat_matches_the_batch_records():
    pack = load_pack()
    pilots = {p["run_id"]: p for p in pack["pilots"]}
    assert abs(pilots["PB-02"]["T_max"] - 92.2) < 0.05
    assert pilots["PB-02"]["Tj_min"] < 26
    over = {pid: evaluate("pilot", row)["overshoot_C"] for pid, row in pilots.items()}
    assert 5.0 < over["PB-02"] < 9.5
    assert over["PB-01"] < 1.5
    assert over["PB-03"] < 1.5


def test_recipe_and_holdout_intervals():
    pack = load_pack()
    model = ProcessModel(pack)
    chosen = optimise(model)
    assert chosen["feasible"] is True
    cond = chosen["conditions"]
    pred = model.predict(cond, "plant")
    assert pred["yield_lo90"] >= 91.0
    assert pred["impurity_hi90"] <= 0.132
    assert pred["pd_hi90"] <= 9.0
    assert pred["overshoot_C"] <= 0.5
    assert cond["t_dose"] <= 4.0
    assert cond["solvent"] >= 3.0
    assert cond["T"] >= 74.0
    hot = None
    for row in predict_holdouts(model, pack["holdouts"]):
        assert row["yield_lo90"] <= row["yield_pct"] <= row["yield_hi90"]
        assert row["impurity_lo90"] <= row["impurity_pct"] <= row["impurity_hi90"] + 1e-9
        assert row["id"].startswith("H")
        if row["id"] == "H01":
            hot = row
    assert hot is not None and hot["overshoot_C"] > 40
    assert hot["yield_hi90"] - hot["yield_lo90"] > 12
    assert hot["yield_lo90"] < 88 < hot["yield_hi90"]
    assert hot["impurity_lo90"] > 0.15
    assert hot["impurity_hi90"] > 2.0


if __name__ == "__main__":
    test_units_and_exclusions()
    test_medallion_files_keep_the_original_units()
    test_pilot_heat_matches_the_batch_records()
    test_recipe_and_holdout_intervals()
    print("ok")
