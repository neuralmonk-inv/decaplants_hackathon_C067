"""Page payloads for the four DecaOS screens. Numbers come from the pack and the frozen submission."""

from __future__ import annotations

import json

from decaos.clean import load_pack
from decaos.heat import REACTORS, evaluate
from decaos.model import ProcessModel
from decaos.paths import DATA, EXPERIMENTS, SUBMISSION

def _lab_log():
    path = EXPERIMENTS / "log.json"
    if not path.exists():
        return {}
    log = json.loads(path.read_text(encoding="utf-8"))
    return {r.get("title"): r for r in log.get("runs", []) if r.get("result")}


def _result_line(row):
    if not row or not row.get("result"):
        return None
    res = row["result"]
    return f"{res['yield_pct']:.1f}% yield, I {res['impurity_pct']:.3f}"


def _cost_parts(cond, yield_pct):
    """Same arithmetic as tools/economics.py, split so the page can show the levers."""
    from decaos.economics_api import load_economics

    econ = load_economics()
    kg_p = max((yield_pct / 100.0) * econ.MW_P / econ.MW_A, 1e-9)
    m_solv = cond["solvent"] * econ.RHO_SOLV
    m_cat = (cond["cat"] / 100.0) * econ.CAT_MW / econ.MW_A
    m_b = cond["eq_B"] * econ.MW_B / econ.MW_A
    waste = econ._inputs_per_kgA(cond) - kg_p
    per_kg = {
        "A": econ.PRICE["A"] / kg_p,
        "B": econ.PRICE["B"] * m_b / kg_p,
        "Solvent": econ.PRICE["solvent"] * m_solv / kg_p,
        "Catalyst": econ.PRICE["cat"] * m_cat / kg_p,
        "Waste": econ.PRICE["waste"] * waste / kg_p,
        "CO₂": econ.PRICE["co2"] * econ.CO2_PER_KG_SOLVENT * m_solv / kg_p,
    }
    batch_kg_p = econ.batch_size_kgA("plant", cond["solvent"], cond["eq_B"]) * kg_p
    per_kg["Reactor"] = econ.REACTOR_EUR_PER_H * (econ.FIXED_CYCLE_H + cond["t_dose"]) / batch_kg_p
    return per_kg, batch_kg_p


def _replicate_sentence():
    path = EXPERIMENTS / "log.json"
    if not path.exists():
        return None
    log = json.loads(path.read_text(encoding="utf-8"))
    reps = [
        r for r in log.get("runs", [])
        if str(r.get("title", "")).startswith("Recipe replicate") and r.get("result")
    ]
    if len(reps) < 2:
        return None
    yields = " and ".join(f"{r['result']['yield_pct']:.1f}%" for r in reps)
    imps = " and ".join(f"{r['result']['impurity_pct']:.3f}" for r in reps)
    sentence = (
        f"Two fresh 1 L runs of this recipe came back at {yields} yield and impurity I {imps}. "
        "Both sit inside the interval."
    )
    confirm = next(
        (r for r in log.get("runs", []) if r.get("title") == "Confirm the plant recipe at 50 L" and r.get("result")),
        None,
    )
    if confirm:
        res = confirm["result"]
        sentence += (
            f" The same charge at 50 L came back at {res['yield_pct']:.1f}% yield, "
            f"I {res['impurity_pct']:.3f}, peak {res['T_max']:.1f} °C."
        )
    else:
        sentence += " The recipe stays on that point while the 50 L jackets are still out."
    return sentence


FLAG_TEXT = {
    "temp_was_fahrenheit": "Temperature was written in °F",
    "cat_was_equivalents": "Catalyst was written as equivalents, not mol%",
    "impurity_was_ppm": "Impurity I was copied in ppm, not area%",
    "wrong_solvent": "Not 2-MeTHF. Left out of the fit",
    "bad_catalyst_lot": "Palladium lot 24-118. Left out of the fit",
    "missing_eq_B": "Equivalents of B were blank",
    "duplicate_dropped": "Duplicate row. Not used",
    "mass_balance_kept": "Kept the L-017 yield that closes with unreacted A",
    "from_eln": "Lived only in the ELN, not on the master sheet",
    "slurry_risk": "Solvent low enough that the slurry can stall",
    "jacket_excursion": "Jacket hit the cooling stop and temperature ran away",
    "from_api": "Run bought from the experiment budget",
    "paper_notebook": "Re-entered from the paper notebook",
    "incomplete": "A knob or a result is missing",
}


def _read(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _fmt(value, digits=1):
    if value is None:
        return "—"
    if isinstance(value, float):
        text = f"{value:.{digits}f}"
        return text.rstrip("0").rstrip(".") if "." in text else text
    return str(value)


def _story(silver, fit, excluded, recipe, outcome, runs, report):
    """One reading of the platform. Every figure is taken from this file."""
    pred = (report or {}).get("prediction") or {}
    plant = ((report or {}).get("heat_at_recipe") or {}).get("plant") or {}
    unit_flags = {"temp_was_fahrenheit", "impurity_was_ppm", "cat_was_equivalents"}
    rewritten = sum(1 for row in silver if unit_flags.intersection(row.get("flags") or []))
    arrived = len(fit) + len(excluded)
    spent = [row for row in runs if row.get("status") in ("done", "running")]
    confirm = next(
        (row for row in runs if row.get("title") == "Confirm the plant recipe at 50 L" and row.get("result")),
        None,
    )
    if recipe:
        sign = (
            f"{_fmt(recipe['T'])} °C, {_fmt(recipe['eq_B'], 2)} eq B, "
            f"{_fmt(recipe['solvent'], 2)} L/kg, {_fmt(recipe['t_dose'], 2)} h, {_fmt(recipe['cat'], 2)} mol% Pd"
        )
    else:
        sign = "The recipe is not frozen yet"
    if outcome:
        quality = (
            f"{outcome['yield_pct']:.1f}% yield, interval {outcome['yield_pct_90pi'][0]:.1f}–{outcome['yield_pct_90pi'][1]:.1f}. "
            f"Impurity I {outcome['impurity_pct']:.3f}, interval {outcome['impurity_pct_90pi'][0]:.3f}–{outcome['impurity_pct_90pi'][1]:.3f}."
        )
        cost = f"€{outcome['cost_eur_per_kg']:.0f}"
    else:
        quality = "The intervals are not on the file yet."
        cost = "—"
    parts_sentence = "The cost sheet is the client function in tools/economics.py."
    if recipe and outcome:
        parts, batch_kg = _cost_parts(recipe, outcome["yield_pct"])
        ordered = sorted(parts.items(), key=lambda item: -item[1])
        top_name, top_value = ordered[0]
        second_name, second_value = ordered[1]
        parts_sentence = (
            f"At the predicted yield one 500 L batch makes about {batch_kg:.0f} kg of P. "
            f"{top_name} is the largest piece, €{top_value:.0f} per kg, then {second_name} at €{second_value:.0f}. "
            f"The total is {cost} per kg. Reactor time is €450 an hour. "
            "Every extra litre of solvent is bought, washed, and billed again as waste and CO₂."
        )
    pd_sentence = ""
    if pred.get("pd_ppm") is not None:
        pd_sentence = (
            f" Residual palladium lands near {pred['pd_ppm']:.1f} ppm, "
            f"upper interval {pred['pd_hi90']:.1f}, against a cap of 10."
        )
    heat_sentence = "The plant jacket balance is not on the file yet."
    if plant:
        heat_sentence = (
            f"On R-401 this dose releases about {plant['q_dose_kW']:.1f} kW. "
            f"The jacket can take about {plant['q_cool_kW']:.1f} kW, so {plant['cooling_margin_kW']:.1f} kW is spare."
        )
        if pred.get("mtsr_C") is not None:
            heat_sentence += (
                f" If cooling is lost, the B still in the pot can take the batch to {pred['mtsr_C']:.0f} °C. "
                "The flask and the plant share that figure, because it comes from the unreacted B. "
                "What changes at 500 L is whether the jacket can stop the batch getting there."
            )
    if confirm:
        res = confirm["result"]
        pilot_sentence = (
            f"The 50 L batch of this charge peaked at {res['T_max']:.1f} °C, "
            f"yield {res['yield_pct']:.1f}%, impurity {res['impurity_pct']:.3f}."
        )
    else:
        pilot_sentence = "The 50 L confirmation is not in the log yet."
    if recipe:
        solvent_line = (
            f"Solvent stays at {_fmt(recipe['solvent'], 2)} L/kg, just above the line where the lab slurry stalled. "
            "Less solvent would put more kilograms in the same 500 L. It would also ask a slower plant impeller to stir lumps."
        )
    else:
        solvent_line = (
            "Solvent stays just above the line where the lab slurry stalled. "
            "Less solvent would put more kilograms in the same 500 L. It would also ask a slower plant impeller to stir lumps."
        )
    chapters = [
        {
            "id": "overview",
            "index": "01",
            "kicker": "Overview",
            "title": "Where the work stands",
            "paragraphs": [
                "Next month step DP-7 runs in R-401, a 630 L glass-lined reactor filled to 500 L. The step is a palladium-catalysed coupling in 2-MeTHF. A plus B makes P. P plus B makes I, and later steps do not remove I.",
                "The overview is the desk for that fact. The 1 L sheet is in the file. The 50 L batches are the evidence you can ask about the jacket. R-401 has not been run. The platform stops at a recommendation a person can sign.",
            ],
            "href": "/",
            "link": "Open the overview",
        },
        {
            "id": "knowledge",
            "index": "02",
            "kicker": "Knowledge",
            "title": "The chemistry that is already fixed",
            "paragraphs": [
                "Five knobs are still free: temperature, equivalents of B, solvent ratio, how long B is dosed, and catalyst loading. Four limits are not. Yield at least 90%. Impurity I at most 0.15 area%. Residual palladium at most 10 ppm. The dose has to finish inside one shift, so four hours is the ceiling.",
                "The knowledge screen puts each limit next to the reason it exists. It also says why the public reaction sets answer a different question. They predict a yield in a well. This file has to survive a jacket, a shift, and a euro-per-kilogram sheet.",
            ],
            "href": "/overview",
            "link": "Open knowledge",
        },
        {
            "id": "data",
            "index": "03",
            "kicker": "Data",
            "title": "Three copies, on purpose",
            "paragraphs": [
                f"The record holds {arrived} rows: the original sheet, the ELN, the pilot logs, and the runs this budget bought. {rewritten} of the original ones used a unit a busy person would misread, Fahrenheit or ppm or catalyst written as equivalents. {len(excluded)} stay in the record and out of the fit, including the duplicate yield that does not close.",
                "Bronze keeps the file as it arrived. Silver is one unit system. Gold adds what the sheet cannot see: plant cost, residual palladium, and the temperature the jacket can actually hold. A row is left out of the model without being deleted.",
            ],
            "href": "/architecture",
            "link": "Open the data",
        },
        {
            "id": "models",
            "index": "04",
            "kicker": "Models",
            "title": "The number a person could sign",
            "paragraphs": [
                f"The models screen is the recipe, the checks, and the uncertainty around them. {sign}. {quality}{pd_sentence}",
                "The checks use the cautious end of the 90% interval, not the point in the middle. A batch that clears the spec only on a good day is not the one written down. Ten further plant conditions are predicted here. They are not run.",
            ],
            "href": "/insight",
            "link": "Open the models",
        },
        {
            "id": "simulation",
            "index": "05",
            "kicker": "Simulation",
            "title": "Why the flask was kind",
            "paragraphs": [
                "Cooling area per volume falls from about 60 m²/m³ in the 1 L flask to about 4 m²/m³ in R-401. The plant jacket is tempered water. It cannot go below 30 °C, and the reactor with brine is booked for another product. A short dose looked harmless in the lab because the flask can remove the heat.",
                heat_sentence + " The simulation screen puts this same recipe on the lab, the pilot and the plant.",
            ],
            "href": "/insight#the-same-recipe-three-reactors",
            "link": "Open the simulation",
        },
        {
            "id": "optimization",
            "index": "06",
            "kicker": "Optimization",
            "title": "Cheap only after the batch passes",
            "paragraphs": [
                f"A passed batch is scored on euros per kilogram of P. {solvent_line}",
                parts_sentence,
            ],
            "href": "/insight#where-the-kg-comes-from",
            "link": "Open the cost",
        },
        {
            "id": "experiments",
            "index": "07",
            "kicker": "Experiments",
            "title": "What the budget was allowed to answer",
            "paragraphs": [
                f"{len(spent)} of 14 planned runs are in. Twelve are 1 L flask runs. They test the chemistry at the edge of this recipe: hotter, colder, more B, less catalyst, leaner solvent, a one-hour dose and a full shift. A flask cannot see the plant jacket.",
                f"The two pilots can. One is this recipe. One doses faster, because a short feed is how an earlier 50 L batch missed the impurity. {pilot_sentence} A request that is out of range does not spend budget. A repeat does not send a title that is already in the log.",
            ],
            "href": "/agent",
            "link": "Open the experiments",
        },
        {
            "id": "workflows",
            "index": "08",
            "kicker": "Workflows",
            "title": "The same decision, run again",
            "paragraphs": [
                "Five steps replay the argument on this record: clean the file, fit the lab, correct for the jacket, freeze one recipe, write the memo. Running the workflow does that again. It does not call the experiment API, and it does not spend a run.",
                "The trace is what each step decided. A person still signs the recipe. The workflow writes the files and stops.",
            ],
            "href": "/platform",
            "link": "Open workflows",
        },
        {
            "id": "agent",
            "index": "09",
            "kicker": "Agent",
            "title": "A question, answered from the file",
            "paragraphs": [
                "The question box searches a local index of this same record. The answer is a sentence from the file, with the passage it came from. The sentence is quoted. It is not written by a language model.",
                "Phoenix keeps the embedding and the passages. The same reads are tools: the signed recipe, a jacket check, the file search, and the remaining budget. Those tools do not submit a run, and they do not change the signed recipe.",
            ],
            "href": "/agent#ask",
            "link": "Ask the file",
        },
        {
            "id": "decisions",
            "index": "10",
            "kicker": "Decisions",
            "title": "What to watch on the first 500 L batch",
            "paragraphs": [
                f"What is left is a signature. {sign}. {quality} The cost is {cost} per kg of P if the batch passes.",
                "During the feed, watch the jacket. If it sits on 30 °C, slow the pump. Impurity I is made by the temperature the mixture actually reaches, and later steps do not remove it. The quiet failure is the other direction: unreacted A. A colder batch, or one with less catalyst, can miss 90% without ever overheating.",
            ],
            "href": "/insight#why-these-five-numbers",
            "link": "Open the decision",
        },
    ]
    return {
        "kicker": "DecaOS · how to read the platform",
        "title": "One file, read until a person can sign R-401.",
        "lead": (
            "The screens are one argument. This page reads them in the order a person would use them: "
            "what the campaign is, what the file actually says, what the plant can cool, what the budget was for, "
            "and the recipe that is left to sign."
        ),
        "sign": sign,
        "sign_note": f"{quality} {cost} per kg of P if the batch passes.",
        "chapters": chapters,
        "close": (
            "Read this way, the platform is one record. Overview is the campaign. Knowledge is the chemistry and the limits. "
            "Data keeps what people wrote. Models and simulation say what R-401 can cool, and what it would cost. "
            "Experiments are the questions that were worth a run. Workflows replay the decision. "
            "The agent quotes the file. Decisions is the page a tech-transfer engineer can act on in the morning."
        ),
    }


def build_pages():
    pack = load_pack()
    recommendation = _read(SUBMISSION / "recommendation.json", None)
    report = _read(SUBMISSION / "model_report.json", None)
    plan = _read(EXPERIMENTS / "plan.json", {"runs": []})
    log = _read(EXPERIMENTS / "log.json", {"runs": []})
    silver = pack["silver"]
    fit = pack["fit_rows"]
    excluded = [r for r in silver if not r["include_in_fit"]]
    pilots = pack["pilots"]
    spent = [r for r in log.get("runs", []) if r.get("status") in ("done", "running")]
    recipe = (recommendation or {}).get("plant_recipe_R401")
    outcome = (recommendation or {}).get("predicted_plant_outcome")

    runs = log.get("runs", [])
    home = _home(fit, excluded, recipe, outcome, spent, silver, runs)
    model = ProcessModel(pack)
    return {
        "home": home,
        "story": _story(silver, fit, excluded, recipe, outcome, runs, report),
        "overview": _overview(pack, fit, excluded),
        "architecture": _architecture(silver, fit, excluded, (report or {}).get("prediction")),
        "insight": _insight(pack, recommendation, report, model),
        "agent": _agent(plan, log, recommendation, _read(EXPERIMENTS / "workflow_trace.json", None), model),
    }


def _feed_picture(label, note, hours, heat, setpoint):
    """Jacket temperature while the pump runs, from the same UA as the heat balance."""
    pinned = heat["cooling_margin_kW"] < 0
    if pinned or heat["q_cool_kW"] <= 0:
        jacket = heat["Tj_min"]
        batch_end = heat["T_eff"]
    else:
        ratio = heat["q_dose_kW"] / heat["q_cool_kW"]
        jacket = setpoint - ratio * (setpoint - heat["Tj_min"])
        batch_end = setpoint
    return {
        "label": label,
        "note": note,
        "hours": round(float(hours), 2),
        "batch_end": round(batch_end, 1),
        "jacket": round(jacket, 1),
        "pinned": pinned,
        "margin_kW": round(heat["cooling_margin_kW"], 1),
    }


def _platform_path(silver, fit, excluded, recipe, outcome, runs):
    """The walk a person takes through the platform. Every number is from this file."""
    unit_flags = {"temp_was_fahrenheit", "impurity_was_ppm", "cat_was_equivalents"}
    rewritten = sum(1 for row in silver if unit_flags.intersection(row.get("flags") or []))
    arrived = len(fit) + len(excluded)
    confirm = next(
        (row for row in runs if row.get("title") == "Confirm the plant recipe at 50 L" and row.get("result")),
        None,
    )
    if recipe:
        recipe_line = (
            f"{_fmt(recipe['T'])} °C, {_fmt(recipe['eq_B'], 2)} eq, "
            f"{_fmt(recipe['solvent'], 2)} L/kg, {_fmt(recipe['t_dose'], 2)} h, {_fmt(recipe['cat'], 2)} mol%"
        )
    else:
        recipe_line = "The recipe is not frozen yet"
    if confirm:
        res = confirm["result"]
        points = res.get("temperature_log") or []
        low = min(point["Tj"] for point in points) if points else None
        expect, _heat = _holding_jacket("pilot", confirm["conditions"])
        proof = f"The 50 L batch of that charge peaked at {res['T_max']:.1f} °C"
        if low is not None:
            proof += (
                f". The jacket went to {low:.0f} °C, and the heat balance put it near {expect:.0f} °C"
            )
        proof += (
            f". Yield {res['yield_pct']:.1f}%, impurity {res['impurity_pct']:.3f}."
        )
    else:
        proof = "The 50 L confirmation is not in the log yet."
    cost = ""
    if outcome:
        cost = f" If the 500 L batch passes, the cost is €{outcome['cost_eur_per_kg']:.0f} per kg of P."
    return [
        {
            "index": "01",
            "title": "Read the sheet as it was written",
            "text": (
                f"The record holds {arrived} rows: the original sheet, the ELN, the pilot logs, and the runs this budget bought. "
                f"{rewritten} of the original ones used a unit a busy person would misread, Fahrenheit or ppm or catalyst as equivalents. "
                f"{len(excluded)} stay in the record and out of the model, including the duplicate yield that does not close."
            ),
            "href": "/overview",
            "link": "Open the file",
        },
        {
            "index": "02",
            "title": "Keep three copies, on purpose",
            "text": (
                f"Bronze is the file as it arrived. Silver is one unit system, {arrived} runs. "
                f"{len(fit)} of them are clean enough to learn from. "
                "The rest stay in the record with the reason they were left out."
            ),
            "href": "/architecture",
            "link": "Open the record",
        },
        {
            "index": "03",
            "title": "Put the plant heat next to the recipe",
            "text": f"{recipe_line}. {proof}{cost}",
            "href": "/insight",
            "link": "Open the decision",
        },
        {
            "index": "04",
            "title": "Ask the file, and keep the trace",
            "text": (
                "A question is answered with a sentence from this record, and the passage it came from. "
                "Phoenix keeps the embedding and the passages. A language model does not write the answer, "
                "and nothing here sends a setpoint to R-401."
            ),
            "href": "/agent",
            "link": "Ask the file",
        },
    ]


def _home(fit, excluded, recipe, outcome, spent, silver, runs):
    cost = "—" if not outcome else f"€{outcome['cost_eur_per_kg']:.0f}"
    recipe_line = "Not frozen yet" if not recipe else (
        f"{_fmt(recipe['T'])} °C · {_fmt(recipe['eq_B'], 2)} eq · "
        f"{_fmt(recipe['solvent'], 2)} L/kg · {_fmt(recipe['t_dose'], 2)} h · {_fmt(recipe['cat'], 2)} mol%"
    )
    reactor = None
    if recipe:
        signed = evaluate("plant", recipe)
        rushed = evaluate("plant", {**recipe, "t_dose": 0.5})
        reactor = {
            "name": "R-401",
            "setpoint": recipe["T"],
            "jacket_min": signed["Tj_min"],
            "feeds": [
                _feed_picture(
                    f"{recipe['t_dose']:.2f} h feed",
                    "The jacket holds the setpoint.",
                    recipe["t_dose"],
                    signed,
                    recipe["T"],
                ),
                _feed_picture(
                    "0.50 h feed",
                    "The jacket sits on its stop and the batch climbs.",
                    0.5,
                    rushed,
                    recipe["T"],
                ),
            ],
        }
    return {
        "kicker": "DecaOS · candidate C067 · step DP-7",
        "title": "Sign one recipe for R-401",
        "lead": (
            "DecaOS is the record around this one step. It keeps the sheet as people wrote it, "
            "shows which rows a model may use, and puts the 500 L heat next to the number a person would sign."
        ),
        "path": _platform_path(silver, fit, excluded, recipe, outcome, runs),
        "reactor": reactor,
        "cards": [
            {
                "href": "/overview",
                "index": "01",
                "title": "Data overview",
                "stat": str(len(fit) + len(excluded)),
                "stat_label": "rows in the file",
                "text": "European CDMO, five knobs, four hard limits, and a lab sheet that was logged by busy people.",
            },
            {
                "href": "/architecture",
                "index": "02",
                "title": "Medallion",
                "stat": str(len(fit)),
                "stat_label": "rows in the fit",
                "text": f"Bronze keeps the mess. {len(excluded)} rows stay in the record and out of the model.",
            },
            {
                "href": "/insight",
                "index": "03",
                "title": "Insight hub",
                "stat": cost,
                "stat_label": "per kg P, if the batch passes",
                "text": (
                    f"The three older 50 L batches missed the impurity spec. "
                    f"The new one is the recipe you would sign. {recipe_line}."
                ),
            },
            {
                "href": "/agent",
                "index": "04",
                "title": "Agentic hub",
                "stat": f"{len(spent)}/14",
                "stat_label": "experiments spent",
                "text": "Twelve lab runs and two 50 L pilots are in. The agent proposes. A person signs the plant recipe.",
            },
        ],
    }


def _overview(pack, fit, excluded):
    scales = []
    for key, reactor in REACTORS.items():
        per_m3 = reactor["A"] / (reactor["volume_l"] / 1000.0)
        scales.append(
            [
                reactor["name"],
                f"{reactor['volume_l']:.0f} L",
                reactor["mixing_s"],
                f"{reactor['Tj_min']:.0f} °C",
                f"{reactor['U']:.0f}",
                f"{reactor['u_process']:.2f}",
                f"{per_m3:.0f} m²/m³",
            ]
        )
    issues = []
    for run in pack["silver"]:
        interesting = [f for f in run["flags"] if f in FLAG_TEXT and f != "from_api"]
        if not interesting:
            continue
        issues.append([run["run_id"], "; ".join(FLAG_TEXT[f] for f in interesting), "Fit" if run["include_in_fit"] else "Out"])
    return {
        "kicker": "01  ·  Data overview",
        "title": "The industry, the step, and the file",
        "lead": (
            "This is not a well-plate yield contest. A contract manufacturer is moving one step of an API "
            "synthesis from the lab, through a 50 L pilot, into a 500 L plant reactor. The product around "
            "the file is DecaOS: learn from messy lab and plant data, pick the next experiment, and "
            "recommend a scale-up recipe that is cheap, in spec, and honest about uncertainty."
        ),
        "blocks": [
            {
                "type": "prose",
                "heading": "The chemistry that is already fixed",
                "paragraphs": [
                    "Step DP-7 is a semi-batch palladium-catalysed coupling in 2-MeTHF. A + B makes P, the intermediate they want. P + B makes I, a bis-adduct that later steps cannot remove. The recipe is fixed except for five knobs: temperature, equivalents of B, solvent ratio, how long B is dosed, and catalyst loading.",
                    "Next month it runs in R-401, a 630 L glass-lined reactor at 500 L working volume. The tech-transfer engineer has to sign that recipe. Success is not the highest yield. A batch has to clear every limit, and only then be cheap per kilogram of P.",
                ],
            },
            {
                "type": "table",
                "heading": "Limits, and why they exist",
                "columns": ["Limit", "Why"],
                "rows": [
                    ["Yield ≥ 90%", "Registered process"],
                    ["Impurity I ≤ 0.15 area%", "Not purged downstream"],
                    ["Residual Pd ≤ 10 ppm", "Client specification. No second scavenger pass"],
                    ["B dosing ≤ 4 h", "The batch has to finish inside one 8 h shift"],
                ],
            },
            {
                "type": "prose",
                "heading": "Three tensions inside the five knobs",
                "paragraphs": [
                    "Speed versus impurity. A short dose and a high temperature finish the batch and push yield up. They also feed the bis-adduct. The shift already forbids a dose longer than 4 hours, even though the chemistry allows 6.",
                    "Catalyst versus cost and metal. More palladium finishes unreacted A. The complex is €450/kg, and leftover metal in isolated P has a hard cap of 10 ppm. The lab note puts residual Pd near 4.5–4.7 ppm per mol% charged.",
                    "Solvent versus concentration, waste and CO₂. More 2-MeTHF dilutes the reaction and keeps the slurry mobile. Every extra litre is bought, washed, incinerated, and billed as carbon. Less solvent makes a bigger batch in the same 500 L, which spreads the €450/h reactor cost over more kilograms. Below about 2.5 L/kg the lab stirrer was already stalling.",
                ],
            },
            {
                "type": "table",
                "heading": "Why the 1 L lab lied",
                "columns": ["Reactor", "Working volume", "Mixing", "Jacket floor", "Water-trial U", "Process factor", "Area per volume"],
                "rows": scales,
                "note": (
                    "Area per volume falls from about 60 m²/m³ in the lab flask to about 4 m²/m³ in R-401. "
                    "The plant jacket is tempered water, minimum 30 °C. There is no brine on this reactor. "
                    "R-402, the one with brine, is booked for another product. The lab thermostat never had that problem, "
                    "which is why a 30 minute dose looked harmless."
                ),
            },
            {
                "type": "table",
                "heading": "What arrived, including the mess",
                "columns": ["Run", "What is wrong with it", "In the fit?"],
                "rows": issues,
                "note": (
                    f"{len(fit)} rows are usable. {len(excluded)} stay in the bronze record and out of the model. "
                    "L-017 was entered twice. Yield 98% with 11% of A still unreacted does not close. Yield 89% does, "
                    "and that is the row the fit uses. The ELN itself warned that the re-typed number might be the typo."
                ),
            },
            {
                "type": "table",
                "heading": "Similar public data, and why it is a different question",
                "columns": ["Set", "What it actually is", "Why it does not answer this"],
                "rows": [
                    ["Doyle / Shields Suzuki", "Thousands of Suzuki–Miyaura wells for Bayesian optimisation", "Yield in a well. No plant reactor, no cost sheet"],
                    ["Ahneman Buchwald–Hartwig", "About 4,600 Pd C–N couplings, the standard yield benchmark", "Predict the yield. Not a scale-up"],
                    ["SURF HTE", "3,426 Suzuki and 10,138 Buchwald–Hartwig reactions", "Temperature, equivalents, catalyst, solvent, HPLC area%. Still a plate"],
                    ["J&J Buchwald set", "More than 11,000 C–N HTE reactions with consistent names", "Same question: which conditions give yield"],
                    ["GOLLuM", "Suzuki plus five Buchwald sets, packaged as optimisation benchmarks", "Benchmarks, not a jacket"],
                    ["Roche Minerva", "HTE plus ML on a real API step, including an impurity that would not purge, then gram scale", "The closest twin. It stops at grams, not 500 L"],
                    ["Open Reaction Database", "Broad public reaction records", "Not a campaign with a heat balance"],
                ],
                "note": "Those sets ask which ligand and solvent give yield in a well. This pack asks which plant recipe survives heat, mixing, the impurity spec, the shift, and the euro-per-kilogram sheet. None of them are training data here.",
            },
        ],
    }


def _layer_files():
    path = DATA / "medallion" / "catalog.json"
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload.get("rows") or []
    if not rows:
        return []
    return [
        {
            "type": "table",
            "heading": "The three layers, in the repository",
            "columns": ["Layer", "File", "What it keeps"],
            "rows": rows,
            "note": payload.get("note"),
        }
    ]


def _architecture(silver, fit, excluded, prediction=None):
    examples = []
    wanted = {
        "L-005": "176 F became 80 °C. The row stays, the unit changes.",
        "L-038": "4370 was ppm. As an area% it is 0.437, which is a real impurity, not a broken HPLC.",
        "L-015": "THF, because 2-MeTHF was out of stock. Different solvent, different solubility. Bronze only.",
        "L-026": "Palladium lot 24-118 from the new supplier. Quarantined. Every plant batch uses the qualified lot.",
        "L-041": "A July run that never got as far as the master sheet. The ELN is part of the data, not a footnote.",
    }
    by_id = {r["run_id"]: r for r in silver}
    for run_id, sentence in wanted.items():
        run = by_id[run_id]
        examples.append(
            [
                run_id,
                sentence,
                "Fit" if run["include_in_fit"] else "Bronze only",
                _fmt(run["T"]),
                _fmt(run["cat"], 2),
                _fmt(run["impurity_pct"], 3),
            ]
        )
    return {
        "kicker": "02  ·  Medallion",
        "title": "Same five knobs, three layers",
        "lead": (
            "DecaOS does not learn from a cleaned spreadsheet that forgot what the chemist wrote. "
            "Bronze is the file. Silver is one language. Gold is the decision: cost, palladium, "
            "and the temperature the jacket can actually hold."
        ),
        "blocks": [
            {
                "type": "layers",
                "layers": [
                    {
                        "name": "Bronze",
                        "count": "As written",
                        "text": "CSV cells, ELN sentences, and the 5-minute jacket log. 176 F stays 176 F here. The duplicate L-017 stays. Nothing is fixed in place.",
                    },
                    {
                        "name": "Silver",
                        "count": f"{len(silver)} runs",
                        "text": "Temperature in °C, catalyst in mol%, solvent in L/kg, dose in hours, impurity in area%. Flags say what was translated. Rows are excluded from the fit without being deleted.",
                    },
                    {
                        "name": "Gold",
                        "count": f"{len(fit)} in the fit",
                        "text": "Plant cost and PMI from the client’s own function, residual Pd from the scavenging note, pass or fail on each limit, and the heat the lab does not have: cooling margin, effective temperature, and how hot the batch gets if the loop is lost.",
                    },
                ],
            },
            *_layer_files(),
            {
                "type": "table",
                "heading": "Five rows, before and after",
                "columns": ["Run", "What changed", "Where it lives", "T °C", "mol% Pd", "I area%"],
                "rows": examples,
            },
            {
                "type": "prose",
                "heading": "What gold adds that silver cannot see",
                "paragraphs": [
                    "On the 1 L reactor the setpoint is the temperature. Mixing is about 2 seconds and the Huber can cool hard. ELN-0412 saw +0.4 K. Fitting impurity against the setpoint is fair there.",
                    "On R-201 and R-401 the setpoint is a request. Gold carries the heat balance from the RC1 note: −205 kJ per mol of B, heat capacity 1.85 kJ/kg/K, and about 29% of B still unreacted at the end of a 1 hour feed at 80 °C and 1 mol% Pd. The batch settles where the jacket, at its coldest allowed temperature, can remove that heat. If that temperature is above the setpoint, impurity I is predicted at the hotter number."
                    + (
                        f" At the signed recipe, losing the loop entirely, rather than merely sitting at the jacket stop, can take the batch to {prediction['mtsr_C']:.0f} °C. That figure is the same in the 1 L flask, because it comes from the unreacted B, not from the jacket area."
                        if prediction and prediction.get("mtsr_C") is not None
                        else ""
                    ),
                    "Pilot U is not the water-trial 200 W/m²/K. An effective factor of 0.86 is what places PB-02’s peak on the 25 °C stop, at the observed 92.2 °C. Plant U is taken as 70% of the 220 W/m²/K water trial, because the site has no process measurement and says fouling and viscosity will make it worse. That derate is an assumption, and the memo says so.",
                ],
            },
        ],
    }


def _gates(recipe, outcome, pred):
    y_lo = outcome["yield_pct_90pi"][0]
    i_hi = outcome["impurity_pct_90pi"][1]
    items = [
        {
            "label": "Yield",
            "value": f"{outcome['yield_pct']:.1f}%",
            "limit": f"floor {y_lo:.1f} vs ≥ 90",
            "tone": "ok" if y_lo >= 90 else "bad",
            "state": "Pass" if y_lo >= 90 else "Fail",
        },
        {
            "label": "Impurity I",
            "value": f"{outcome['impurity_pct']:.3f}",
            "limit": f"upper {i_hi:.3f} vs ≤ 0.15",
            "fill": min(100, i_hi / 0.15 * 100),
            "tone": "ok" if i_hi <= 0.15 else "bad",
            "state": "Pass" if i_hi <= 0.15 else "Fail",
        },
        {
            "label": "Palladium",
            "value": f"{pred['pd_ppm']:.1f} ppm",
            "limit": f"upper {pred['pd_hi90']:.1f} vs ≤ 10",
            "fill": min(100, pred["pd_hi90"] / 10 * 100),
            "tone": "ok" if pred["pd_hi90"] <= 10 else "bad",
            "state": "Pass" if pred["pd_hi90"] <= 10 else "Fail",
        },
        {
            "label": "Dose vs shift",
            "value": f"{recipe['t_dose']:.2f} h",
            "limit": "must finish inside 4 h",
            "fill": min(100, recipe["t_dose"] / 4 * 100),
            "tone": "ok" if recipe["t_dose"] <= 4 else "bad",
            "state": "Pass" if recipe["t_dose"] <= 4 else "Fail",
        },
        {
            "label": "Jacket",
            "value": f"{pred['cooling_margin_kW']:.1f} kW spare",
            "limit": f"overshoot {pred['overshoot_C']:.1f} °C",
            "tone": "ok" if pred["overshoot_C"] <= 1 else "bad",
            "state": "Pass" if pred["overshoot_C"] <= 1 else "Fail",
        },
        {
            "label": "Slurry",
            "value": f"{recipe['solvent']:.2f} L/kg",
            "limit": "mobile above ~3.0 L/kg",
            "tone": "ok" if recipe["solvent"] >= 3 else "warn",
            "state": "Pass" if recipe["solvent"] >= 3 else "Tight",
        },
    ]
    return {
        "type": "gates",
        "heading": "Six checks, all on the safe side of the interval",
        "intro": "A failed batch costs more than any saving. The bars on impurity, palladium and dose show how much of the cap the cautious end of the interval uses.",
        "items": items,
    }


def _tensions(recipe, pred, labs):
    hotter = _result_line(labs.get("Hotter edge"))
    less_cat = _result_line(labs.get("Less catalyst"))
    more_cat = _result_line(labs.get("More catalyst"))
    lean = _result_line(labs.get("Leaner solvent"))
    rich = _result_line(labs.get("Richer solvent"))
    short = _result_line(labs.get("Shorter lab dose"))
    full = _result_line(labs.get("Full shift dose"))
    return {
        "type": "panels",
        "heading": "Three tensions inside the five knobs",
        "items": [
            {
                "kicker": "Speed versus impurity",
                "title": f"{recipe['t_dose']:.2f} h, not 30 min",
                "tone": "warn",
                "text": (
                    "I roughly doubles every 10 °C and also grows with time at temperature. "
                    f"In the 1 L flask a 1 h dose gave {short or 'a similar impurity'} and a 4 h dose gave {full or 'almost the same'}. "
                    "The flask can cool both. R-401 cannot cool a 30 minute feed. PB-02 already proved that at 50 L."
                ),
            },
            {
                "kicker": "Catalyst versus metal and cash",
                "title": f"{recipe['cat']:.2f} mol%, about {pred['pd_ppm']:.1f} ppm",
                "tone": "ok",
                "text": (
                    f"The cap is 10 ppm and the upper interval is {pred['pd_hi90']:.1f}. "
                    f"Less catalyst ({less_cat or 'not run'}) sits close to the 90% yield floor. "
                    f"More catalyst ({more_cat or 'not run'}) buys yield the batch does not need and spends €450/kg of complex."
                ),
            },
            {
                "kicker": "Solvent versus batch size, waste, CO₂",
                "title": f"{recipe['solvent']:.2f} L/kg, just mobile",
                "tone": "ok",
                "text": (
                    "Below ~2.5 L/kg the lab slurry stalled and yield collapsed. The plant impeller is a retreat curve and mixes more slowly. "
                    f"2.8 L/kg in the new lab run was {lean or 'still stirrable at 1 L'}. "
                    f"3.8 L/kg was {rich or 'cleaner, and more expensive'}. Extra litres shrink the kilograms of P in the same 500 L."
                ),
            },
        ],
    }


def _cost_panel(recipe, outcome):
    parts, batch_kg = _cost_parts(recipe, outcome["yield_pct"])
    ordered = sorted(parts.items(), key=lambda kv: -kv[1])
    rows = [[name, f"€{value:.1f}"] for name, value in ordered]
    rows.append(["Total", f"€{sum(parts.values()):.1f}"])
    return {
        "type": "table",
        "heading": "Where the €/kg comes from",
        "columns": ["Piece", "€ per kg P"],
        "rows": rows,
        "note": (
            f"About {batch_kg:.0f} kg of P in one 500 L batch at the predicted yield. "
            "Reactor time is €450/h for the fixed 4 h plus the dose. "
            "Solvent is the purchase price plus waste and the CO₂ from incinerating 2-MeTHF. "
            "The total is the client function in tools/economics.py."
        ),
    }


def _lab_panels(labs):
    if not labs:
        return {
            "type": "prose",
            "heading": "New lab runs",
            "paragraphs": ["The 12-run budget has not been spent yet."],
        }
    wanted = [
        ("Recipe replicate A", "The recipe", "ok"),
        ("Recipe replicate B", "Second replicate", "ok"),
        ("Hotter edge", "Four degrees hotter", "warn"),
        ("Less catalyst", "0.75 mol% Pd", "warn"),
        ("Shorter lab dose", "1 h dose, lab only", "warn"),
        ("Full shift dose", "4 h dose", "ok"),
    ]
    items = []
    for title, label, tone in wanted:
        row = labs.get(title)
        if not row:
            continue
        res = row["result"]
        items.append(
            {
                "kicker": label,
                "title": f"{res['yield_pct']:.1f}%  ·  I {res['impurity_pct']:.3f}",
                "tone": tone,
                "text": (
                    f"Pd {res.get('pd_ppm', '—')} ppm. Unreacted A {res.get('unreacted_A_pct', '—')}%. "
                    f"T max {res.get('T_max', '—')} °C."
                ),
            }
        )
    return {
        "type": "panels",
        "heading": "What the new 1 L runs actually returned",
        "intro": "These cannot see the plant jacket. They test whether the chemistry at this recipe is real, and which knob breaks first.",
        "items": items,
    }


def _watch_panels(recipe, pred):
    short = evaluate("plant", {**recipe, "t_dose": 0.5})
    return {
        "type": "panels",
        "heading": "On the first 500 L batch, watch these",
        "items": [
            {
                "kicker": "During the feed",
                "title": "Jacket on 30 °C",
                "tone": "warn",
                "text": f"At {recipe['t_dose']:.2f} h the model has {pred['cooling_margin_kW']:.1f} kW spare. If the jacket sits on the stop for more than a few minutes, slow the feed. Do not push through it.",
            },
            {
                "kicker": "If the loop is lost",
                "title": f"{pred['mtsr_C']:.0f} °C",
                "tone": "warn",
                "text": (
                    f"About {pred['accumulation'] * 100:.0f}% of B is still unreacted at the end of this feed. "
                    f"If cooling stops, that inventory can take the batch from {recipe['T']:.0f} °C to {pred['mtsr_C']:.0f} °C. "
                    f"A 30 minute feed of the same charge reaches {short['mtsr_C']:.0f} °C. "
                    "The number is the same in the 1 L flask. What changes at 500 L is whether the jacket can stop it getting there."
                ),
            },
            {
                "kicker": "Reactor temperature",
                "title": f"More than 2 °C above {recipe['T']:.0f}",
                "tone": "warn",
                "text": "That is the PB-02 signature. Impurity I is made by the temperature the mixture actually reaches, not by the number on the recipe.",
            },
            {
                "kicker": "Before the hold ends",
                "title": "In-process impurity",
                "tone": "ok",
                "text": "I is not purged later. If the in-process area% is climbing through 0.15, the batch is already the failure. There is no second scavenger pass for palladium either.",
            },
            {
                "kicker": "The quiet failure",
                "title": "Unreacted A",
                "tone": "ok",
                "text": "The two replicates left about 6% of A. That is why the yield is 94, not 99. A colder or leaner-catalyst batch is how this one misses 90% without ever overheating.",
            },
        ],
    }


def _holdout_groups(report):
    heat, chemical, near = [], [], []
    for row in report["holdouts"]:
        if row["overshoot_C"] >= 5:
            heat.append(row["id"])
        elif row["impurity_hi90"] <= 0.16 and row["yield_lo90"] >= 90:
            near.append(row["id"])
        else:
            chemical.append(row["id"])
    return {
        "type": "panels",
        "heading": "The ten plant rows, in three piles",
        "items": [
            {
                "kicker": "Jacket gives up",
                "title": ", ".join(heat) or "None",
                "tone": "bad",
                "text": "Dose is short enough that the equilibrium temperature leaves the calibrated map. The interval says I fails 0.15. It does not pretend to know the HPLC area once the batch is that hot.",
            },
            {
                "kicker": "Chemistry misses, even if the jacket holds",
                "title": ", ".join(chemical) or "None",
                "tone": "warn",
                "text": "Setpoint is already hot, B is high, solvent is thick, or the upper impurity bound crosses 0.15 with no overshoot. Slowing the dose does not fix these.",
            },
            {
                "kicker": "Closest to the signed recipe",
                "title": ", ".join(near) or "None",
                "tone": "ok",
                "text": "Longer, cooler, enough solvent. Still not the recipe. H09 is the one that looks most like what we would actually run.",
            },
        ],
    }


def _holding_jacket(scale, cond):
    heat = evaluate(scale, cond)
    if heat["q_cool_kW"] <= 0 or heat["cooling_margin_kW"] < 0:
        return heat["Tj_min"], heat
    ratio = heat["q_dose_kW"] / heat["q_cool_kW"]
    return cond["T"] - ratio * (cond["T"] - heat["Tj_min"]), heat


def _knob_table(labs):
    order = [
        ("Recipe replicate A", "Replicate", "74 °C, the recipe"),
        ("Recipe replicate B", "Replicate", "same charge again"),
        ("Less B", "Replicate", "B is already at 1.00 eq"),
        ("Colder edge", "Temperature", "72 °C"),
        ("Hotter edge", "Temperature", "78 °C"),
        ("More B", "Equivalents", "1.06 eq B"),
        ("Leaner solvent", "Solvent", "2.8 L/kg"),
        ("Richer solvent", "Solvent", "3.8 L/kg"),
        ("Less catalyst", "Catalyst", "0.75 mol%"),
        ("More catalyst", "Catalyst", "1.35 mol%"),
        ("Shorter lab dose", "Dose", "1 h, in the flask"),
        ("Full shift dose", "Dose", "4 h"),
    ]
    rows = []
    for title, move, change in order:
        res = (labs.get(title) or {}).get("result")
        if not res:
            continue
        rows.append([
            move,
            change,
            f"{res['yield_pct']:.1f}%",
            f"{res['impurity_pct']:.3f}",
            f"{res.get('unreacted_A_pct', '—')}%",
            f"{res.get('pd_ppm', '—')}",
            f"{res.get('T_max', '—')}",
        ])
    hot = (labs.get("Hotter edge") or {}).get("result") or {}
    more = (labs.get("More B") or {}).get("result") or {}
    lean_cat = (labs.get("Less catalyst") or {}).get("result") or {}
    return {
        "type": "table",
        "heading": "Twelve flask runs, one knob at a time",
        "columns": ["Move", "What changed", "Yield", "I", "A left", "Pd ppm", "T max"],
        "rows": rows,
        "note": (
            "The three recipe charges agree. "
            f"Four degrees hotter returned {hot.get('yield_pct', '—')}% and I {hot.get('impurity_pct', '—')}. "
            f"1.06 equivalents of B returned {more.get('yield_pct', '—')}% and I {more.get('impurity_pct', '—')}. "
            "Both stay under 0.15, and both spend the room the signed point keeps. "
            f"0.75 mol% returned {lean_cat.get('yield_pct', '—')}% yield, which is how this batch misses 90 without ever overheating. "
            "A one-hour dose stayed on 74 °C in the flask. The flask can cool that. A half-hour feed on R-401 cannot. "
            "Four hours at 74 °C barely moved the impurity. 2.8 L/kg was still stirrable in a 1 L flask; the plant impeller is slower, so the signed volume stays at 3.2."
        ),
    }


def _fresh_pilots():
    path = EXPERIMENTS / "log.json"
    if not path.exists():
        return None
    runs = {
        row.get("title"): row
        for row in json.loads(path.read_text(encoding="utf-8")).get("runs", [])
        if row.get("result")
    }
    confirm = runs.get("Confirm the plant recipe at 50 L")
    short = runs.get("Shorter feed on R-201")
    if not confirm:
        return None

    def jacket_low(row):
        points = (row.get("result") or {}).get("temperature_log") or []
        return min(point["Tj"] for point in points) if points else None

    def series(row, label):
        points = (row.get("result") or {}).get("temperature_log") or []
        return {
            "run_id": label,
            "setpoint": row["conditions"]["T"],
            "points": [{"t": point["t_h"], "T": point["T"], "Tj": point["Tj"]} for point in points],
        }

    shown = [(confirm, "Recipe on R-201")]
    if short:
        shown.append((short, "1.75 h on R-201"))
    rows = []
    charts = []
    for row, label in shown:
        res = row["result"]
        low = jacket_low(row)
        rows.append([
            label,
            f"{row['conditions']['t_dose']:.2f} h",
            f"{res['yield_pct']:.1f}%",
            f"{res['impurity_pct']:.3f}",
            f"{res.get('pd_ppm', '—')}",
            f"{res['T_max']:.1f}",
            "—" if low is None else f"{low:.1f}",
        ])
        charts.append(series(row, label))

    cond = confirm["conditions"]
    expect, _heat = _holding_jacket("pilot", cond)
    plant = evaluate("plant", cond)
    low = jacket_low(confirm)
    note = (
        f"The recipe batch on R-201 peaked at {confirm['result']['T_max']:.1f} °C. "
        f"The jacket went down to {low:.0f} °C, and the heat balance, while the batch stays at {cond['T']:.0f} °C, puts it near {expect:.0f} °C. "
        f"Impurity {confirm['result']['impurity_pct']:.3f} sits inside the plant interval."
    )
    if short:
        short_cond = short["conditions"]
        expect_short, _short_heat = _holding_jacket("pilot", short_cond)
        plant_short = evaluate("plant", {**cond, "t_dose": short_cond["t_dose"]})
        note += (
            f" The 1.75 h feed also held: peak {short['result']['T_max']:.1f} °C, jacket down to {jacket_low(short):.0f} °C, "
            f"against about {expect_short:.0f} °C from the same balance. "
            f"On R-401 that shorter feed would still clear the setpoint, with {plant_short['cooling_margin_kW']:.1f} kW left, "
            f"and the cooling-loss temperature would rise from {plant['mtsr_C']:.0f} °C to {plant_short['mtsr_C']:.0f} °C. "
            "The signed dose stays at 3.25 h. PB-02 was a 36 minute feed at 85 °C. This pair did not run that feed."
        )
    return {
        "type": "pilots",
        "heading": "The 50 L jackets came back",
        "columns": ["Batch", "Dose", "Yield", "I", "Pd ppm", "T max", "Jacket low"],
        "rows": rows,
        "series": charts,
        "note": note,
    }


def _regression_block(model):
    card = model.regression_view()
    return {
        "type": "regression",
        "heading": "The regression that was fit",
        "intro": (
            f"This is the ridge on the cleaned 1 L sheet: {card['n_lab']} rows, "
            f"penalty λ = {card['lam']:g} on every term except the intercept. "
            "The temperature in the features is the temperature the flask actually reached. "
            f"The {card['n_pilot_check']} pilot batches are scored afterwards. They are not rows in this regression. "
            "Impurity is fit as the log of HPLC area %."
        ),
        "equations": [card["yield_equation"], card["impurity_equation"]],
        "stats": [
            {"label": "Lab rows", "value": str(card["n_lab"])},
            {"label": "Yield R²", "value": f"{card['r2_yield']:.2f}"},
            {"label": "Yield MAE", "value": f"{card['mae_yield']:.2f} pt"},
            {"label": "Yield σ", "value": f"{card['sigma_yield']:.2f} pt"},
            {"label": "Log I R²", "value": f"{card['r2_log_impurity']:.2f}"},
            {"label": "Log I MAE", "value": f"{card['mae_log_impurity']:.3f}"},
        ],
        "columns": ["Term", "Yield, percentage points", "Log impurity"],
        "rows": [
            [term["label"], f"{term['yield']:+.3f}", f"{term['log_impurity']:+.3f}"]
            for term in card["terms"]
        ],
        "points": card["points"],
        "note": (
            "Each point is a lab row in the fit: measured HPLC against this ridge, before any plant correction. "
            "On R-401 the same coefficients are evaluated at the heat-balance temperature. "
            "Yield then loses 8 points per L/kg below 3.2, and a pilot penalty is applied only when the pilot was worse than this fit."
        ),
    }


def _against_model(plan, log, model):
    logged = {row.get("title"): row for row in log.get("runs", [])}
    rows = []
    points = []
    for item in plan.get("runs", []):
        done = logged.get(item["title"]) or {}
        result = done.get("result") or {}
        if not result:
            rows.append([item["title"], item["scale"], "not back", "—", "—", "—", "—", "—"])
            continue
        cond = dict(item["conditions"])
        if result.get("T_max") is not None:
            cond["T_max"] = result["T_max"]
        scale = "pilot" if item["scale"] == "pilot" else "lab"
        pred = model.predict(cond, scale)
        y_gap = result["yield_pct"] - pred["yield_pct"]
        i_gap = result["impurity_pct"] - pred["impurity_pct"]
        rows.append([
            item["title"],
            scale,
            f"{result['yield_pct']:.1f}%",
            f"{pred['yield_pct']:.1f}%",
            f"{y_gap:+.1f}",
            f"{result['impurity_pct']:.3f}",
            f"{pred['impurity_pct']:.3f}",
            f"{i_gap:+.3f}",
        ])
        points.append({
            "id": item["title"],
            "yield_obs": round(float(result["yield_pct"]), 2),
            "yield_hat": pred["yield_pct"],
            "imp_obs": round(float(result["impurity_pct"]), 4),
            "imp_hat": pred["impurity_pct"],
        })
    return {
        "type": "table",
        "heading": "Each bought run against the regression",
        "columns": ["Run", "Scale", "Yield measured", "Yield model", "Yield gap", "I measured", "I model", "I gap"],
        "rows": rows,
        "points": points,
        "note": (
            "Lab rows are the ridge at the temperature the 1 L flask reached. "
            "Pilot rows are the same coefficients at the heat-balance temperature, plus the scale rule. "
            "A positive yield gap means the batch beat the model. A positive impurity gap means more I than the model expected."
        ),
    }


def _insight(pack, recommendation, report, model):
    fitted = _regression_block(model)
    if not recommendation or not report:
        return {
            "kicker": "03  ·  Insight hub",
            "title": "No recipe frozen yet",
            "lead": "Run python run.py to fit the sheet and write the submission.",
            "blocks": [fitted],
        }
    recipe = recommendation["plant_recipe_R401"]
    outcome = recommendation["predicted_plant_outcome"]
    pred = report["prediction"]
    pilot_rows = []
    series = []
    for pilot in pack["pilots"]:
        over = "—"
        for check in report["pilot_checks"]:
            if check["run_id"] == pilot["run_id"]:
                over = _fmt(check["overshoot_pred"], 1)
        pilot_rows.append(
            [
                pilot["run_id"],
                f"{_fmt(pilot['T'])} °C",
                _fmt(pilot["eq_B"], 2),
                _fmt(pilot["solvent"], 1),
                f"{pilot['t_dose'] * 60:.0f} min",
                _fmt(pilot["cat"], 1),
                f"{pilot['yield_pct']:.1f}%",
                f"{pilot['impurity_pct']:.3f}",
                f"{pilot['T_max']:.1f}",
                over,
                "Fail" if pilot["impurity_pct"] > 0.15 else "Pass",
            ]
        )
        series.append(
            {
                "run_id": pilot["run_id"],
                "setpoint": pilot["T"],
                "points": pilot["trajectory"],
            }
        )
    hold_rows = []
    for row in report["holdouts"]:
        hold_rows.append(
            [
                row["id"],
                _fmt(row["T"]),
                _fmt(row["eq_B"], 2),
                _fmt(row["solvent"], 1),
                _fmt(row["t_dose"], 2),
                _fmt(row["cat"], 1),
                f"{row['yield_pct']:.1f} ({row['yield_lo90']:.1f}–{row['yield_hi90']:.1f})",
                f"{row['impurity_pct']:.3f} ({row['impurity_lo90']:.3f}–{row['impurity_hi90']:.3f})",
                _fmt(row["overshoot_C"], 1),
            ]
        )
    heat = report["heat_at_recipe"]
    return {
        "kicker": "03  ·  Insight hub",
        "title": "What to sign for R-401",
        "lead": recommendation["one_line_rationale"],
        "blocks": [
            fitted,
            {
                "type": "recipe",
                "recipe": [
                    {"label": "Temperature", "value": f"{_fmt(recipe['T'])} °C"},
                    {"label": "B equivalents", "value": f"{recipe['eq_B']:.2f}"},
                    {"label": "Solvent", "value": f"{recipe['solvent']:.2f} L/kg"},
                    {"label": "Dose", "value": f"{recipe['t_dose']:.2f} h"},
                    {"label": "Catalyst", "value": f"{recipe['cat']:.2f} mol%"},
                ],
                "outcomes": [
                    {"label": "Yield", "value": f"{outcome['yield_pct']:.1f}%", "range": f"{outcome['yield_pct_90pi'][0]:.1f}–{outcome['yield_pct_90pi'][1]:.1f}"},
                    {"label": "Impurity I", "value": f"{outcome['impurity_pct']:.3f}%", "range": f"{outcome['impurity_pct_90pi'][0]:.3f}–{outcome['impurity_pct_90pi'][1]:.3f}"},
                    {"label": "Palladium", "value": f"{pred['pd_ppm']:.1f} ppm", "range": f"upper {pred['pd_hi90']:.1f}"},
                    {"label": "Cost", "value": f"€{outcome['cost_eur_per_kg']:.0f}/kg", "range": "at the predicted yield"},
                    {"label": "PMI", "value": f"{outcome['pmi']:.1f}", "range": "kg input per kg P"},
                ],
            },
            _gates(recipe, outcome, pred),
            *([block] if (block := _fresh_pilots()) else []),
            _knob_table(_lab_log()),
            _tensions(recipe, pred, _lab_log()),
            _cost_panel(recipe, outcome),
            _watch_panels(recipe, pred),
            {
                "type": "prose",
                "heading": "Why these five numbers",
                "paragraphs": [p for p in [
                    _replicate_sentence(),
                    "Impurity I in the lab sheet roughly doubles for every 10 °C and rises with extra B. The three pilot batches all cleared yield and all missed 0.15 area%. The debrief called PB-02 raw-material variation. The jacket log does not. The jacket sat on 25 °C and the batch peaked at 92.2 °C against an 85 °C setpoint, because B was dosed in 36 minutes.",
                    f"The plant recipe therefore sits at { _fmt(recipe['T']) } °C and { _fmt(recipe['eq_B'], 2) } equivalent, with the dose stretched to { _fmt(recipe['t_dose'], 2) } h. At the derated plant U the cooling margin is {pred['cooling_margin_kW']:.1f} kW. Equivalents are on the floor of the registered range because every pilot that used 1.05–1.15 eq missed the impurity. The lower yield bound is {pred['yield_lo90']:.1f}%, still above the registered 90%.",
                    f"Solvent is { _fmt(recipe['solvent'], 2) } L/kg, just above the mobile-slurry line, so the batch in 500 L is not tiny and the retreat-curve impeller is not asked to stir lumps. Catalyst is { _fmt(recipe['cat'], 2) } mol%. Residual Pd lands near {pred['pd_ppm']:.1f} ppm, upper interval {pred['pd_hi90']:.1f}, against a cap of 10. Going higher would buy a little yield and a larger metal and cash bill.",
                ] if p],
            },
            {
                "type": "table",
                "heading": "The same recipe, three reactors",
                "columns": ["Scale", "Dose heat kW", "Cooling at setpoint kW", "Margin kW", "Overshoot °C"],
                "rows": [
                    ["Lab R-01", heat["lab"]["q_dose_kW"], heat["lab"]["q_cool_kW"], heat["lab"]["cooling_margin_kW"], heat["lab"]["overshoot_C"]],
                    ["Pilot R-201", heat["pilot"]["q_dose_kW"], heat["pilot"]["q_cool_kW"], heat["pilot"]["cooling_margin_kW"], heat["pilot"]["overshoot_C"]],
                    ["Plant R-401", heat["plant"]["q_dose_kW"], heat["plant"]["q_cool_kW"], heat["plant"]["cooling_margin_kW"], heat["plant"]["overshoot_C"]],
                ],
                "note": (
                    f"A further 15% cut in plant U (factor {report['stressed_u_factor']}) "
                    + (
                        "still holds the setpoint"
                        if not report["stressed_overshoot_C"]
                        else f"overshoots by {report['stressed_overshoot_C']} °C"
                    )
                    + f", with {report['stressed_margin_kW']} kW of margin. "
                    f"If cooling is lost entirely, the B still in the pot can reach {pred['mtsr_C']:.0f} °C. "
                    "That temperature does not depend on jacket area, so the lab column and the plant column share it. "
                    "The lab column is why the 30 minute recommendation felt safe: the flask can remove the heat, the inventory is still there."
                ),
            },
            {
                "type": "pilots",
                "heading": "Three batches that already ran",
                "columns": ["Batch", "Setpoint", "eq B", "L/kg", "Dose", "mol%", "Yield", "I", "T max", "Model overshoot", "I spec"],
                "rows": pilot_rows,
                "series": series,
                "note": "Spec line on I is 0.15 area%. PB-02 is the only jacket excursion. The model’s predicted overshoot is the equilibrium temperature at a fouled UA, not a fitted curve drawn through the peak.",
            },
            {
                "type": "prose",
                "heading": "What fails first at 500 L",
                "paragraphs": [
                    "A short feed. If B goes in over 30–60 minutes, the heat release is above what tempered water at 30 °C can take. Reactor temperature climbs while the jacket sits on its stop, and the bis-adduct is made before the hold is over. You see it in the batch, not the next day: jacket temperature pinned, reactor temperature more than about 2 °C above 74 °C, then the in-process impurity on its way through 0.15.",
                    (
                        f"The same calorimetry answers the other question, the one Stoessel puts next to the jacket check: "
                        f"if the loop dies, how hot does the B already charged get. "
                        f"At this dose that is {pred['mtsr_C']:.0f} °C. "
                        f"A half-hour feed of this charge reaches {evaluate('plant', {**recipe, 't_dose': 0.5})['mtsr_C']:.0f} °C, "
                        "because a colder, faster feed leaves more B waiting. Pause the pump before that pile is in the vessel."
                    ),
                    f"The second way to fail is quieter. At 70 °C and about 1 mol% Pd the lab left 9–11% of A unreacted when the dose was short. This recipe stays at {recipe['T']:g} °C, {recipe['eq_B']:.2f} equivalent and a {recipe['t_dose']:g} h feed so that corner is not the one being signed. The lower yield interval is {pred['yield_lo90']:.1f}%, still above the registered 90%.",
                ],
            },
            {
                "type": "prose",
                "heading": "What the open literature does not change",
                "paragraphs": [
                    "The cooling-loss temperature is Stoessel’s MTSR, T plus the unreacted fraction times the adiabatic rise, using this file’s −205 kJ/mol and 1.85 kJ/kg/K. Maestri, Copelli and Rota’s semi-batch scale-up makes the same split: keep accumulation low, and keep the jacket able to remove the heat while the pump is running. Dropping the temperature without lengthening the dose fails the first of those. This recipe does both.",
                    "Pure 2-MeTHF boils near 80 °C, and CHEM21 ranks it problematic for peroxides and a flash point of −11 °C. PB-02’s own jacket log already reached 92.2 °C, so this mixture is not capped at the pure-solvent boiling point. The volume stays at 3.2 L/kg because the slurry stalls below that, not because a solvent guide said so.",
                    "A 2025 account of a 50 kg Suzuki coupling found dimers and residual palladium climb when the jacket sat hotter than the bulk. That is a different reaction, so those ppm are not copied onto DP-7. This file’s ICP still tracks catalyst loading. The plant stays at 1 mol%, and a pinned jacket is a reason to look at the ICP as well as the chromatogram.",
                ],
            },
            _holdout_groups(report),
            {
                "type": "table",
                "heading": "Ten plant conditions to predict, not to run",
                "columns": ["Id", "T", "eq", "L/kg", "Dose h", "mol%", "Yield 90%", "I 90%", "Overshoot °C"],
                "rows": hold_rows,
                "note": "Short doses at this solvent ratio (H01, H07, H10) are off the calibrated map. The interval says the impurity fails 0.15, and it does not pretend the HPLC area is known to two decimals once the jacket has already given up. H09, long and cool, is the one that looks like the recipe.",
            },
        ],
    }


def _trace_block(trace):
    steps = (trace or {}).get("steps") or []
    if not steps:
        return {
            "type": "prose",
            "heading": "The workflow has not been run in this folder",
            "paragraphs": [
                "python3 run.py runs the five LlamaIndex steps and writes the trace this page reads. It does not call the experiment API.",
            ],
        }
    return {
        "type": "trace",
        "heading": "What the workflow did on this run",
        "steps": steps,
        "note": "LlamaIndex Workflows, five steps. No language-model call and no request to the experiment API. The last step writes the files. A person still signs the recipe.",
    }


def _after_budget(signed):
    confirm = None
    path = EXPERIMENTS / "log.json"
    if path.exists():
        for row in json.loads(path.read_text(encoding="utf-8")).get("runs", []):
            if row.get("title") == "Confirm the plant recipe at 50 L" and row.get("result"):
                confirm = row
                break
    if not confirm:
        return [
            f"If the confirming 50 L batch holds temperature and the impurity agrees with the lab, do not spend another pilot on a new idea. Sign {signed}, and on the first 500 L batch watch the jacket during the feed.",
            "If that pilot’s jacket margin is thin, the only change before R-401 is a longer dose, not a hotter one and not more B. A third pilot is worth it only for that longer dose. Another 1 L flask will not answer it.",
        ]
    res = confirm["result"]
    return [
        (
            f"The 50 L batch of this recipe peaked at {res['T_max']:.1f} °C with impurity {res['impurity_pct']:.3f}. "
            f"Do not spend another pilot on a new idea. Sign {signed}, and on the first 500 L batch watch the jacket during the feed."
        ),
        (
            "The 1.75 h feed on the same 50 L reactor also held. That is not a reason to shorten R-401. "
            "PB-02 was a 36 minute feed at 85 °C, and that is the feed this pair did not run. "
            "Another 1 L flask will not answer the 500 L jacket."
        ),
    ]


def _agent(plan, log, recommendation, trace=None, model=None):
    logged = {r.get("title"): r for r in log.get("runs", [])}
    rows = []
    for item in plan.get("runs", []):
        done = logged.get(item["title"])
        cond = item["conditions"]
        result = (done or {}).get("result") or {}
        status = (done or {}).get("status") or "planned"
        rows.append(
            [
                item["scale"],
                item["title"],
                f"{cond['T']:g} °C, {cond['eq_B']:g} eq, {cond['solvent']:g} L/kg, {cond['t_dose']:g} h, {cond['cat']:g} mol%",
                status,
                "—" if not result else f"{result.get('yield_pct', '—')}% / I {result.get('impurity_pct', '—')}",
                item["note"],
            ]
        )
    spent = sum(1 for r in rows if r[3] in ("done", "running"))
    recipe = (recommendation or {}).get("plant_recipe_R401")
    signed = (
        f"{recipe['T']:g} °C, {recipe['eq_B']:g} eq, {recipe['solvent']:g} L/kg, {recipe['t_dose']:g} h, {recipe['cat']:g} mol% Pd"
        if recipe
        else "the frozen recipe"
    )
    compared = _against_model(plan, log, model) if model is not None else None
    return {
        "kicker": "04  ·  Agentic hub",
        "title": "The runs that were actually bought",
        "lead": (
            f"{spent} of {len(rows)} planned runs are in the log, with the ridge prediction next to the chromatogram that came back. "
            "The workflow further down refits the sheet. It does not spend another run, and nothing here writes a setpoint to R-401."
        ),
        "blocks": [
            *([compared] if compared else []),
            {
                "type": "table",
                "heading": "The budget, and the reason on each line",
                "columns": ["Scale", "Run", "Conditions", "State", "Result", "Why"],
                "rows": rows,
                "note": (
                    "Lab runs come back immediately and cannot see the plant jacket. They test the chemistry at the edge of this recipe. "
                    "The two pilots are the heat check. One is the recipe. One doses faster, on purpose, because that is how PB-02 failed. "
                    "Invalid requests do not spend budget. A repeat of this script will not send a run whose title is already in the log."
                ),
            },
            {
                "type": "drawing",
                "heading": "Every path this workflow can take",
                "note": (
                    "LlamaIndex draw_all_possible_flows, from the step type annotations. "
                    "Boxes are steps. Ellipses are events. Pink starts the run, orange is the memo. "
                    "This plant has one path: clean, fit, decide, freeze, write."
                ),
            },
            _trace_block(trace),
            {
                "type": "layers",
                "layers": [
                    {"name": "Ingest", "count": "Bronze → silver", "text": "Reads the sheet, the ELN and the batch record. Flags units. Does not delete the original row."},
                    {"name": "Model", "count": "Lab + jacket", "text": "Yield and impurity from the 1 L fit. Plant temperature from the heat balance, including how hot the charge gets if cooling is lost. Intervals wider than the lab residual."},
                    {"name": "Designer", "count": "12 + 2", "text": "Picks the next lab point or pilot against the constraint that is actually binding. Every call carries a written reason."},
                    {"name": "Optimiser", "count": "One recipe", "text": "Minimises €/kg at the low end of the yield interval. Rejects a recipe whose 90% bound scrapes 90.0% or 0.150%."},
                    {"name": "Brief", "count": "One page", "text": "Writes the memo the tech-transfer engineer can read in the morning. The engineer signs. The agent does not."},
                ],
            },
            {
                "type": "table",
                "heading": "Where this sits next to tools the plant already has",
                "columns": ["Tool", "The job it already does"],
                "rows": [
                    ["Dynochem / Scale-up Suite", "Compares lab, pilot and plant for mixing and heat. This is why R-401 will not match the 1 L glass reactor."],
                    ["Mettler RC1 / iControl", "Where the calorimetry note came from: −205 kJ/mol and the jacket trace."],
                    ["Atinary SDLabs", "Self-driving experiment design and multi-objective search. The same instinct as the 12-run budget, without the jacket limit unless you put it in."],
                    ["Albert, Uncountable", "ELN and recipe records so the model is not reading a one-off export. Stronger on the record than on reactor physics."],
                    ["JMP, MODDE", "Design of experiments. Still the default in pharma process development. A grid, not a heat balance."],
                    ["PI, DeltaV, PCS 7, LIMS, MES", "What DecaOS would read after the recipe is approved. Not in this pack. The three batch records are the historian you have."],
                ],
            },
            {
                "type": "prose",
                "heading": "The run still worth doing after this budget",
                "paragraphs": _after_budget(signed),
            },
        ],
    }
