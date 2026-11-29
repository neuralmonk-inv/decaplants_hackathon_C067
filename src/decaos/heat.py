"""Semi-batch heat balance for R-01, R-201 and R-401.

The lab jacket can swallow this exotherm. The plant jacket cannot, once B is
dosed faster than the heat is released. Impurity I sees the temperature the
mixture actually reached, not the number typed into the recipe.
"""

from __future__ import annotations

import math

# ELN-0412.
DELTA_H_KJ_PER_MOL_B = 205.0
CP_KJ_PER_KG_K = 1.85
# Share of dosed B still unreacted at the end of a 1 h feed, 80 °C, 1 mol% Pd.
ACCUMULATION_REF = 0.29

# Water-trial U and wetted area. Process-side U is lower (viscosity, fouling).
# Pilot factor 0.86 is the effective UA that places PB-02's peak at the jacket
# stop: observed 92.2 °C with the jacket pinned at 25 °C. Plant factor 0.70 is
# harsher on purpose — R-401 has no measured process U, and the site note says
# to expect worse than the water trial.
REACTORS = {
    "lab": {"name": "R-01", "volume_l": 1.0, "U": 250.0, "A": 0.060, "Tj_min": -10.0, "u_process": 1.0, "mixing_s": "2 s"},
    "pilot": {"name": "R-201", "volume_l": 50.0, "U": 200.0, "A": 0.32, "Tj_min": 25.0, "u_process": 0.86, "mixing_s": "8–10 s"},
    "plant": {"name": "R-401", "volume_l": 500.0, "U": 220.0, "A": 2.2, "Tj_min": 30.0, "u_process": 0.70, "mixing_s": "25–30 s"},
}

MW_A = 0.180
MW_B = 0.120
RHO_SOLV = 0.85
RHO_A = 1.20
RHO_B = 1.00
CAT_MW = 0.450


def batch_kg_a(scale, solvent, eq_B):
    volume = REACTORS[scale]["volume_l"]
    return volume / (solvent + 1.0 / RHO_A + eq_B * (MW_B / MW_A) / RHO_B)


def mass_kg_per_kg_a(solvent, eq_B, cat):
    m_b = eq_B * MW_B / MW_A
    m_solv = solvent * RHO_SOLV
    m_cat = (cat / 100.0) * CAT_MW / MW_A
    return 1.0 + m_b + m_solv + m_cat


def accumulation(T, cat, t_dose):
    """Unreacted fraction of B at the end of the feed.

    Colder, less catalyst, or a shorter feed leaves more B waiting. The
    reference point is the RC1 note: 29% at 80 °C, 1 mol%, 1 h.
    """
    acc = (
        ACCUMULATION_REF
        * math.exp(-0.045 * (T - 80.0))
        * (1.0 / max(cat, 0.25)) ** 0.55
        * (1.0 / max(t_dose, 0.25)) ** 0.40
    )
    return min(0.80, max(0.05, acc))


def evaluate(scale, cond, u_factor=1.0):
    """Return cooling margin and the temperature rise above setpoint."""
    reactor = REACTORS[scale]
    T = float(cond["T"])
    eq_B = float(cond["eq_B"])
    solvent = float(cond["solvent"])
    t_dose = float(cond["t_dose"])
    cat = float(cond["cat"])
    kg_a = batch_kg_a(scale, solvent, eq_B)
    mass = mass_kg_per_kg_a(solvent, eq_B, cat) * kg_a
    q_reaction = (eq_B / MW_A) * DELTA_H_KJ_PER_MOL_B * kg_a
    # Cold feed at 20 °C absorbs a little of that heat.
    m_b = eq_B * MW_B / MW_A * kg_a
    q_feed = m_b * CP_KJ_PER_KG_K * max(T - 20.0, 0.0)
    q_net = max(q_reaction - q_feed, 0.0)
    acc = accumulation(T, cat, t_dose)
    # Heat that actually comes out while the pump is running.
    q_during_dose_kw = (1.0 - acc) * q_net / (t_dose * 3600.0)
    q_during_hold_kw = acc * q_net / (2.0 * 3600.0)
    u_used = reactor["U"] * reactor["u_process"] * u_factor
    # At the jacket stop, temperature settles where cooling equals the heat
    # release. It does not keep integrating, because a hotter batch is cooled harder.
    ua_w_per_k = u_used * reactor["A"]
    q_peak_kw = max(q_during_dose_kw, q_during_hold_kw)
    t_eq = reactor["Tj_min"] + (q_peak_kw * 1000.0) / ua_w_per_k
    overshoot = max(0.0, t_eq - T)
    q_cool_kw = ua_w_per_k * max(T - reactor["Tj_min"], 0.0) / 1000.0
    # Stoessel: if cooling is lost, the B already in the pot still reacts.
    # MTSR = T + X_acc * ΔT_ad. ΔT_ad uses this file's RC1 heat, not a borrowed kinetic model.
    # It does not depend on jacket area, so the 1 L flask and R-401 share it.
    adiabatic_rise = q_net / (mass * CP_KJ_PER_KG_K) if mass else 0.0
    mtsr = T + acc * adiabatic_rise
    return {
        "scale": scale,
        "reactor": reactor["name"],
        "kg_A": kg_a,
        "accumulation": acc,
        "q_dose_kW": q_during_dose_kw,
        "q_hold_kW": q_during_hold_kw,
        "q_cool_kW": q_cool_kw,
        "cooling_margin_kW": q_cool_kw - max(q_during_dose_kw, q_during_hold_kw),
        "overshoot_C": overshoot,
        "T_eff": T + overshoot,
        "adiabatic_rise_C": adiabatic_rise,
        "mtsr_C": mtsr,
        "U_used": u_used,
        "Tj_min": reactor["Tj_min"],
        "area_m2": reactor["A"],
    }
