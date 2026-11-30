"""Lab chemistry, corrected by the temperature the jacket can actually hold.

Yield and impurity are fit on the 1 L sheet, where the setpoint is the
temperature the mixture saw. Pilot rows are scored at their measured peak
temperature. Plant rows use the heat-balance temperature, not the setpoint.
"""

from __future__ import annotations

import math

from decaos.economics_api import load_economics
from decaos.heat import evaluate
from decaos.linalg import dot, mean, ridge, robust_sigma

Z90 = 1.64485
# ELN-0518: 4.5–4.7 ppm Pd in isolated P per mol% charged, a bit higher when dilute.
PD_PER_MOLPCT = 4.65
# Retreat-curve plant agitator. ELN-0457 says 3.0 L/kg is mobile in the lab
# and gives no number for the plant, so yield is penalised below 3.2 L/kg
# only at plant scale. This is an assumption, not a fitted coefficient.
PLANT_SOLVENT_FLOOR = 3.2
PLANT_THICK_YIELD_PER_L = 8.0
RIDGE_LAMBDA = 3.0
# Centred on a mobile lab point so the intercept is a yield, not an extrapolation.
TERM_LABELS = [
    "Intercept, at 80 °C, 1.10 eq, 3.5 L/kg, 1.5 h, 1.0 mol%",
    "Temperature, per 10 °C above 80",
    "B equivalents, per 0.10 above 1.10",
    "Solvent, per L/kg above 3.5",
    "Dosing time, per hour above 1.5",
    "Catalyst, per mol% above 1.0",
    "Thick slurry, (max(0, 3.0 − L/kg))²",
    "Hot tail, per °C above 95",
]
TERM_CODES = [
    "1",
    "(T−80)/10",
    "(eqB−1.10)/0.10",
    "(L/kg−3.5)",
    "(h−1.5)",
    "(mol%−1)",
    "max(0, 3−L/kg)²",
    "max(0, T−95)",
]


def _features(T, eq_B, solvent, t_dose, cat):
    return [
        1.0,
        (T - 80.0) / 10.0,
        (eq_B - 1.1) / 0.1,
        solvent - 3.5,
        t_dose - 1.5,
        cat - 1.0,
        max(0.0, 3.0 - solvent) ** 2,
        max(0.0, T - 95.0),
    ]


def _clip(value, lo, hi):
    return max(lo, min(hi, value))


def _r2(targets, residuals):
    if len(targets) < 2:
        return 0.0
    mu = mean(targets)
    total = sum((y - mu) ** 2 for y in targets)
    if total <= 1e-12:
        return 0.0
    return 1.0 - sum(r * r for r in residuals) / total


def _quantile(xs, p):
    ordered = sorted(xs)
    if not ordered:
        return 0.0
    if len(ordered) == 1:
        return ordered[0]
    k = (len(ordered) - 1) * p
    i = int(k)
    frac = k - i
    return ordered[i] * (1.0 - frac) + ordered[min(i + 1, len(ordered) - 1)] * frac


class ProcessModel:
    def __init__(self, pack):
        self.economics = load_economics()
        lab = [r for r in pack["fit_rows"] if r["fidelity"] == "lab"]
        pilots = [r for r in pack["fit_rows"] if r["fidelity"] == "pilot"]
        api_pilot = [r for r in pack["fit_rows"] if r["fidelity"] == "pilot" and r["origin"] == "api"]
        self.n_lab = len(lab)
        self.n_pilot = len(pilots)
        yield_x, yield_y = [], []
        imp_x, imp_y = [], []
        for row in lab:
            T_seen = row["T_max"] if row.get("T_max") else row["T"]
            feats = _features(T_seen, row["eq_B"], row["solvent"], row["t_dose"], row["cat"])
            yield_x.append(feats)
            yield_y.append(row["yield_pct"])
            imp_x.append(feats)
            imp_y.append(math.log(max(row["impurity_pct"], 0.02)))
        self.yield_coef = ridge(yield_x, yield_y, lam=RIDGE_LAMBDA)
        self.imp_coef = ridge(imp_x, imp_y, lam=RIDGE_LAMBDA)

        y_resid = [y - dot(x, self.yield_coef) for x, y in zip(yield_x, yield_y)]
        i_resid = [y - dot(x, self.imp_coef) for x, y in zip(imp_x, imp_y)]
        self.r2_yield = _r2(yield_y, y_resid)
        self.r2_log_imp = _r2(imp_y, i_resid)
        self.mae_yield = mean([abs(v) for v in y_resid]) if y_resid else 0.0
        self.mae_log_imp = mean([abs(v) for v in i_resid]) if i_resid else 0.0
        self.fit_points = []
        for row, feats in zip(lab, yield_x):
            self.fit_points.append(
                {
                    "id": row["run_id"],
                    "yield_obs": round(float(row["yield_pct"]), 2),
                    "yield_hat": round(dot(feats, self.yield_coef), 2),
                    "imp_obs": round(float(row["impurity_pct"]), 4),
                    "imp_hat": round(math.exp(dot(feats, self.imp_coef)), 4),
                }
            )
        # Sigma is taken on the mobile-slurry window. L-021 (2.0 L/kg, yield 67%)
        # stays in the fit so the thick-slurry term is real, but it must not make
        # every 3.5 L/kg prediction look ±4 yield points wide.
        region_y, region_i = [], []
        for row, ry, ri in zip(lab, y_resid, i_resid):
            if row["solvent"] >= 2.8 and 68 <= row["T"] <= 93 and row["impurity_pct"] < 1.0:
                region_y.append(ry)
                region_i.append(ri)
        self.sigma_yield = robust_sigma(region_y or y_resid, 0.9)
        self.sigma_log_imp = robust_sigma(region_i or i_resid, 0.11)
        # 90% interval from the mobile-slurry residuals themselves.
        # The central robust sigma covers only about two thirds of that window,
        # which is too sure for a prediction interval. Offsets are one-sided:
        # yield residuals are skewed, impurity less so.
        y_pool = region_y or y_resid
        i_pool = region_i or i_resid
        self.yield_down = max(Z90 * self.sigma_yield, -_quantile(y_pool, 0.05))
        self.yield_up = max(Z90 * self.sigma_yield, _quantile(y_pool, 0.95))
        self.log_i_up = max(Z90 * self.sigma_log_imp, _quantile(i_pool, 0.95))
        self.log_i_down = max(Z90 * self.sigma_log_imp, -_quantile(i_pool, 0.05))
        self.yield_scale_bias = 0.0
        self.log_imp_scale_bias = 0.0

        pilot_yield_gap = []
        pilot_log_gap = []
        self.pilot_checks = []
        for row in pilots:
            T_seen = row["T_max"] if row.get("T_max") else row["T"]
            # Gap versus the lab chemistry at the temperature the pilot actually reached.
            pred = self._chemical(T_seen, row, scale="lab")
            pilot_yield_gap.append(row["yield_pct"] - pred["yield_pct"])
            pilot_log_gap.append(math.log(max(row["impurity_pct"], 0.02)) - math.log(pred["impurity_pct"]))
            heat = evaluate("pilot", row)
            self.pilot_checks.append(
                {
                    "run_id": row["run_id"],
                    "T_set": row["T"],
                    "T_max_obs": row["T_max"],
                    "overshoot_pred": round(heat["overshoot_C"], 2),
                    "yield_obs": row["yield_pct"],
                    "yield_pred_at_Tmax": round(pred["yield_pct"], 2),
                    "impurity_obs": row["impurity_pct"],
                    "impurity_pred_at_Tmax": round(pred["impurity_pct"], 4),
                }
            )
        # Plant does not get credit if the pilot was kinder than the lab model.
        # It does inherit a penalty if the pilot was worse.
        self.yield_scale_bias = min(0.0, mean(pilot_yield_gap)) if pilot_yield_gap else 0.0
        self.log_imp_scale_bias = max(0.0, mean(pilot_log_gap)) if pilot_log_gap else 0.0
        self.api_pilot_n = len(api_pilot)

    def regression_view(self):
        """The ridge that was actually fit. Pilots are not rows in it."""
        terms = []
        yield_parts = []
        impurity_parts = []
        for label, code, y_coef, i_coef in zip(TERM_LABELS, TERM_CODES, self.yield_coef, self.imp_coef):
            terms.append(
                {
                    "label": label,
                    "code": code,
                    "yield": round(y_coef, 4),
                    "log_impurity": round(i_coef, 4),
                }
            )
            piece_y = f"{y_coef:.3f}" if code == "1" else f"{y_coef:+.3f}·{code}"
            piece_i = f"{i_coef:.3f}" if code == "1" else f"{i_coef:+.3f}·{code}"
            yield_parts.append(piece_y)
            impurity_parts.append(piece_i)
        return {
            "n_lab": self.n_lab,
            "n_pilot_check": self.n_pilot,
            "lam": RIDGE_LAMBDA,
            "r2_yield": round(self.r2_yield, 3),
            "r2_log_impurity": round(self.r2_log_imp, 3),
            "mae_yield": round(self.mae_yield, 3),
            "mae_log_impurity": round(self.mae_log_imp, 3),
            "sigma_yield": round(self.sigma_yield, 3),
            "sigma_log_impurity": round(self.sigma_log_imp, 3),
            "yield_equation": "Yield % = " + " ".join(yield_parts),
            "impurity_equation": "log(impurity %) = " + " ".join(impurity_parts),
            "terms": terms,
            "points": self.fit_points,
        }

    def _chemical(self, T_seen, cond, scale):
        feats = _features(T_seen, cond["eq_B"], cond["solvent"], cond["t_dose"], cond["cat"])
        y_hat = dot(feats, self.yield_coef)
        if scale == "plant":
            y_hat -= PLANT_THICK_YIELD_PER_L * max(0.0, PLANT_SOLVENT_FLOOR - cond["solvent"])
            y_hat += self.yield_scale_bias
        log_i = dot(feats, self.imp_coef)
        if scale != "lab":
            log_i += self.log_imp_scale_bias
        return {
            "yield_pct": _clip(y_hat, 40.0, 99.7),
            "impurity_pct": max(0.02, math.exp(log_i)),
        }

    def _pd(self, cond):
        dilution = 1.0 + 0.04 * max(0.0, cond["solvent"] - 3.0)
        return PD_PER_MOLPCT * cond["cat"] * dilution

    def _sigma_multiplier(self, scale, heat, cond):
        mult = {"lab": 1.0, "pilot": 1.15, "plant": 1.35}[scale]
        if heat["overshoot_C"] > 1.0:
            mult += min(0.35, 0.04 * (heat["overshoot_C"] - 1.0))
        if cond["solvent"] < 3.0:
            mult += 0.25
        if cond["T"] >= 95 or heat["T_eff"] >= 95:
            mult += 0.2
        return mult

    def predict(self, cond, scale="plant", u_factor=1.0):
        heat = evaluate(scale, cond, u_factor=u_factor)
        # Lab cooling is oversized. Use the measured peak when we have one,
        # otherwise the setpoint. Pilot and plant use the hotter of setpoint
        # and the heat-balance temperature. A measured pilot peak still wins
        # when we are looking backwards at a batch that already ran.
        if scale == "lab":
            T_seen = cond.get("T_max") or cond["T"]
        else:
            T_seen = heat["T_eff"]
        # The sheet supports the kinetic fit up to 100 °C (L-031 is 99.7%
        # yield and 0.75 area% I, under control). Above that the jacket model
        # has left every batch we have seen. Keep the 100 °C chemistry as the
        # anchor, ease yield down, and let I rise only until excess B runs out.
        T_model = min(max(T_seen, 65.0), 100.0)
        chem = self._chemical(T_model, cond, scale)
        extra = max(0.0, T_seen - 100.0)
        y_anchor = chem["yield_pct"]
        i_anchor = chem["impurity_pct"]
        if extra > 0.0:
            chem["yield_pct"] = _clip(y_anchor - 0.06 * extra, 70.0, y_anchor)
            grown = i_anchor * math.exp(0.04 * min(extra, 25.0))
            ceiling = min(4.0, 0.85 + 5.5 * max(0.0, cond["eq_B"] - 1.0) + 0.035 * extra)
            chem["impurity_pct"] = min(max(ceiling, i_anchor), max(i_anchor, grown))
        mult = self._sigma_multiplier(scale, heat, cond)
        y = chem["yield_pct"]
        imp = chem["impurity_pct"]
        pd = self._pd(cond)
        # ICP-MS is ±6% relative, plus a small batch term.
        pd_sigma = math.sqrt((0.06 * pd) ** 2 + 0.35**2) * (1.1 if scale == "plant" else 1.0)
        # Low tail opens further once the batch is hotter than the sheet.
        y_lo = _clip(y - self.yield_down * mult - 0.10 * extra, 0.0, 100.0)
        y_hi = _clip(y + self.yield_up * mult, 0.0, 100.0)
        if extra > 0.0:
            y_hi = max(y_hi, min(100.0, y_anchor))
        i_lo = max(0.02, math.exp(math.log(max(imp, 0.02)) - self.log_i_down * mult))
        i_hi = math.exp(math.log(max(imp, 0.02)) + self.log_i_up * mult)
        if extra > 0.0:
            i_lo = min(i_lo, max(0.05, i_anchor * math.exp(-self.log_i_down)))
            i_hi = max(i_hi, min(4.5, 0.85 + 5.5 * max(0.0, cond["eq_B"] - 1.0) + 0.035 * extra))
        pd_lo = max(0.0, pd - Z90 * pd_sigma)
        pd_hi = pd + Z90 * pd_sigma
        cost = None
        pmi = None
        if scale == "plant":
            cost = self.economics.cost_per_kg(cond, y)
            pmi = self.economics.pmi(cond, y)
        passes = {
            "yield": y_lo >= 90.0,
            "impurity": i_hi <= 0.15,
            "pd": pd_hi <= 10.0,
            "dose": cond["t_dose"] <= 4.0,
            "heat": heat["overshoot_C"] <= 1.0,
            "solvent": cond["solvent"] >= 3.0,
        }
        return {
            "scale": scale,
            "T_eff": round(T_seen, 2),
            "overshoot_C": round(heat["overshoot_C"], 2),
            "cooling_margin_kW": round(heat["cooling_margin_kW"], 3),
            "q_dose_kW": round(heat["q_dose_kW"], 3),
            "q_cool_kW": round(heat["q_cool_kW"], 3),
            "accumulation": round(heat["accumulation"], 3),
            "adiabatic_rise_C": round(heat["adiabatic_rise_C"], 1),
            "mtsr_C": round(heat["mtsr_C"], 1),
            "yield_pct": round(y, 2),
            "yield_lo90": round(y_lo, 2),
            "yield_hi90": round(y_hi, 2),
            "impurity_pct": round(imp, 4),
            "impurity_lo90": round(i_lo, 4),
            "impurity_hi90": round(i_hi, 4),
            "pd_ppm": round(pd, 2),
            "pd_lo90": round(pd_lo, 2),
            "pd_hi90": round(pd_hi, 2),
            "cost_eur_per_kg": None if cost is None else round(cost, 2),
            "pmi": None if pmi is None else round(pmi, 2),
            "cost_at_low_yield": None
            if scale != "plant"
            else round(self.economics.cost_per_kg(cond, max(y_lo, 1.0)), 2),
            "passes": passes,
            "all_pass": all(passes.values()),
            "heat": heat,
        }


def _frange(start, stop, step):
    values = []
    x = start
    while x <= stop + 1e-9:
        values.append(round(x, 4))
        x += step
    return values


def _design_ok(pred, stressed):
    """Legal spec, plus margin. The yield floor is the calibrated plant interval, so 91 still clears 90 on a bad day without asking the search to invent a tighter model."""
    return (
        pred["yield_lo90"] >= 91.0
        and pred["impurity_hi90"] <= 0.132
        and pred["pd_hi90"] <= 9.0
        and pred["overshoot_C"] <= 0.5
        and pred["cooling_margin_kW"] >= 1.0
        and stressed["overshoot_C"] <= 1.25
        and pred["passes"]["dose"]
        and pred["passes"]["solvent"]
    )


def optimise(model: ProcessModel):
    """Grid, then a local search. Minimise cost at the low end of the yield interval."""
    best = None
    best_soft = None

    def consider(cond):
        nonlocal best, best_soft
        pred = model.predict(cond, "plant")
        stressed = model.predict(cond, "plant", u_factor=0.85)
        if pred["passes"]["yield"] and pred["passes"]["pd"] and pred["passes"]["dose"] and pred["passes"]["solvent"]:
            rank = (pred["impurity_hi90"], pred["cost_at_low_yield"])
            if best_soft is None or rank < best_soft[0]:
                best_soft = (rank, cond, pred)
        if _design_ok(pred, stressed):
            key = (pred["cost_at_low_yield"], pred["impurity_hi90"], -pred["cooling_margin_kW"])
            if best is None or key < best[0]:
                best = (key, cond, pred, stressed)

    # Stay inside the lab support. Below ~70 °C unreacted A climbs. Above ~90 °C
    # impurity and catalyst death take over.
    # 70 °C with ≤1 mol% Pd stalled in the sheet (L-009, L-014, L-017). Do not
    # recommend that corner just because the linear yield term likes a long dose.
    for T in _frange(74, 82, 2):
        for eq_B in _frange(1.00, 1.16, 0.04):
            for solvent in _frange(3.0, 4.0, 0.2):
                for t_dose in _frange(1.5, 4.0, 0.5):
                    for cat in _frange(0.8, 1.5, 0.1):
                        consider({"T": T, "eq_B": eq_B, "solvent": solvent, "t_dose": t_dose, "cat": cat})

    seed = best[1] if best else (best_soft[1] if best_soft else {"T": 75, "eq_B": 1.05, "solvent": 3.2, "t_dose": 3.0, "cat": 1.1})
    for T in _frange(max(74, seed["T"] - 2), min(82, seed["T"] + 2), 1):
        for eq_B in _frange(max(1.0, seed["eq_B"] - 0.04), min(1.2, seed["eq_B"] + 0.04), 0.02):
            for solvent in _frange(max(3.0, seed["solvent"] - 0.2), min(4.2, seed["solvent"] + 0.2), 0.1):
                for t_dose in _frange(max(1.5, seed["t_dose"] - 0.5), min(4.0, seed["t_dose"] + 0.5), 0.25):
                    for cat in _frange(max(0.7, seed["cat"] - 0.2), min(1.6, seed["cat"] + 0.15), 0.05):
                        consider(
                            {
                                "T": T,
                                "eq_B": round(eq_B, 2),
                                "solvent": round(solvent, 2),
                                "t_dose": t_dose,
                                "cat": round(cat, 2),
                            }
                        )
    if best:
        pred = _public_pred(best[2])
        pred["stressed_overshoot_C"] = round(best[3]["overshoot_C"], 2)
        pred["stressed_margin_kW"] = round(best[3]["cooling_margin_kW"], 3)
        return {"feasible": True, "conditions": best[1], "prediction": pred}
    return {
        "feasible": False,
        "conditions": best_soft[1],
        "prediction": _public_pred(best_soft[2]),
    }


def _public_pred(pred):
    skip = {"heat"}
    return {k: v for k, v in pred.items() if k not in skip}


def predict_holdouts(model: ProcessModel, holdouts):
    rows = []
    for hold in holdouts:
        pred = model.predict(hold, "plant")
        rows.append(
            {
                "id": hold["run_id"],
                "T": hold["T"],
                "eq_B": hold["eq_B"],
                "solvent": hold["solvent"],
                "t_dose": hold["t_dose"],
                "cat": hold["cat"],
                "yield_pct": pred["yield_pct"],
                "yield_lo90": pred["yield_lo90"],
                "yield_hi90": pred["yield_hi90"],
                "impurity_pct": pred["impurity_pct"],
                "impurity_lo90": pred["impurity_lo90"],
                "impurity_hi90": pred["impurity_hi90"],
                "overshoot_C": pred["overshoot_C"],
                "T_eff": pred["T_eff"],
                "mtsr_C": pred["mtsr_C"],
                "passes": pred["passes"],
            }
        )
    return rows
