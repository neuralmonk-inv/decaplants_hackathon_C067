# DP-7 → R-401 plant recipe: recommendation

To: Tech Transfer Engineer · From: DecaOS candidate C067 · Step DP-7

**Recommendation for R-401 (500 L working volume)**

| Knob | Setpoint |
|---|---|
| Temperature | 74 °C |
| B equivalents | 1 |
| 2-MeTHF | 3.2 L/kg A |
| B dosing time | 3.25 h |
| Catalyst | 1 mol% Pd |

Expected in-process result, 90% interval: yield **94.1%** (90.8–98.7), impurity I **0.085 area%** (0.064–0.108), residual Pd **4.7 ppm** (upper 5.5). Cost **€78/kg P**, PMI **6.5**. The lower yield bound has to stay above the registered 90% on a bad day.

**Why this recipe**

- Impurity I roughly doubles every 10 °C and rises with extra B. All three existing pilot batches already missed 0.15 area%. PB-02 dosed in 36 min, pinned the 25 °C jacket, and peaked at 92.2 °C. The lab note that said “dose in 30 min” never saw that jacket.
- 3.25 h keeps the derated R-401 jacket (30 °C floor, process U taken as 70% of the water trial) about 7.5 kW under the stop. Taking another 15% off that U still holds the setpoint.
- Solvent stays at 3.2 L/kg so the retreat-curve impeller is not asked to move the thick slurry seen at 2.0–2.5 L/kg. Catalyst stays at 1 mol% because residual Pd is about 4.7 ppm per mol% and the cap is 10 ppm. One lab run at 1.06 eq gave 96% yield and I 0.10, which is cheaper on paper. It is one chromatogram, and every pilot that used more than 1.00 eq already missed 0.15. The plant stays on the replicated point.

**What fails first at 500 L, and how you see it**

The failure is a short feed, not a slow one. If B is pushed in near 30–60 min, the heat release sits above what the tempered-water loop can remove. Reactor temperature climbs while the jacket sits on 30 °C, and I is already forming. Watch the jacket temperature during the dose and the reactor temperature against 74 °C. If the jacket is on the stop for more than a few minutes, or T is more than 2 °C high, slow or pause the feed. If the loop is lost rather than merely at its stop, the B still unreacted at the end of this feed (about 24%) can take the batch to 105 °C. A 30 minute feed of the same charge reaches 140 °C. Pause the pump before that inventory is in the vessel. Take the in-process impurity before the end of the hold. There is no second chance downstream.

**Confidence**

The fit uses the cleaned 1 L sheet, including the five July runs that were missing from it. Units, the THF run and the quarantined palladium lot are handled explicitly. The 90% bands are the mobile-slurry residuals, widened again for R-401, and opened further if the jacket model goes past 100 °C. The lower yield bound is that sheet, not the replicate scatter. PB-02’s temperature log is the scale-up, not raw-material variation.

**What I would run next**

Two 1 L replicates of this recipe returned yield 93.8%, 93.8% and impurity I 0.081, 0.071. Cutting catalyst to 0.75 mol% dropped the lab yield to 91.2%, so the plant stays at 1 mol%. Both 50 L batches are already in R-201. This recipe does not move until those jackets come back. If the shorter feed pins the 25 °C jacket, the plant dose stays where it is.
