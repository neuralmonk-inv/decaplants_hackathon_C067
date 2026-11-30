# DP-7 technical report — candidate C067

Shareable record of the plant recommendation for reactor R-401, the model behind it, the experiments that were bought, and the DecaOS screens that show the same numbers.

The one-page note for the tech-transfer engineer is `submission/memo.md`. This report is the longer version of the same decision.

## 1. What is signed

One recipe for the 500 L working volume in plant reactor R-401.

| Knob | Setpoint |
|---|---|
| Temperature | 74 °C |
| B equivalents | 1.00 |
| 2-MeTHF | 3.2 L/kg A |
| B dosing time | 3.25 h |
| Catalyst | 1.0 mol% Pd |

Predicted in-process result at plant scale, 90% interval:

| Quantity | Point | 90% interval | Limit |
|---|---|---|---|
| Assay yield of P | 94.1% | 90.76–98.65 | ≥ 90% |
| Impurity I | 0.0848 area% | 0.0642–0.1083 | ≤ 0.15 area% |
| Residual Pd | 4.7 ppm | upper 5.5 | ≤ 10 ppm |
| Cost of goods | €78/kg P | €81/kg at the low yield | scored with the client function |
| PMI | 6.52 | — | reported, not a gate |

The derated jacket has about 7.5 kW spare at the setpoint. Cutting the plant heat-transfer coefficient another 15% still holds the setpoint, with 5.2 kW spare. If cooling is lost entirely, the B still unreacted at the end of this feed (about 24%) can take the batch to 105 °C. A 30 minute feed of the same charge reaches about 140 °C.

The numbers are in `submission/recommendation.json`. The ten hold-out intervals are in `submission/predictions.csv`.

## 2. The step

Semi-batch, palladium-catalysed coupling in 2-MeTHF:

```
A + B  --Pd-->  P
P + B  ------>  I
```

Charge A, solvent and catalyst, heat to the setpoint, dose B at a constant rate over `t_dose`, hold 2 h, quench, standard workup. Five knobs are free inside the registered ranges. Everything else is fixed. A batch that misses yield, impurity, palladium or the 4 h dose limit is a failed batch.

The binding risks are not independent. Impurity I is made by the temperature the mixture actually reaches, and later steps do not purge it. The 1 L flask can remove a fast feed. R-401 cannot. That is why a lab note that says “dose in 30 minutes” is not a plant recipe.

## 3. Data, kept as written and then cleaned

The sheet is messy on purpose. Bronze keeps every original row. Silver is one unit system. Gold is the same rows with the heat balance, the model interval, cost on the plant scale, and pass or fail. Flagged rows stay in the record and stay out of the fit.

What the cleanup does:

- Temperatures recorded in °F are converted. L-005 is 176 °F, which is 80 °C.
- Catalyst loadings recorded as equivalents are converted to mol%.
- One HPLC impurity copied from a ppm report is converted back to area% (L-038).
- The THF run is the wrong solvent and is not fit.
- The quarantined palladium lot is not fit.
- L-017 was entered twice. The row whose yield closes with unreacted A is kept (89%). The other copy is stored as a duplicate and not fit.
- Five July runs (L-041 to L-045) were in the ELN and missing from the master sheet. They are in the fit.
- Solvent ratio is computed from the charged mass and volume, not taken from a pre-calculated column.

The ridge uses 54 lab rows. Five pilot batches are scored after the fit. They are not rows in the regression.

## 4. The regression

Yield and log(impurity) are ridge regressions on the 1 L sheet. The penalty is λ = 3 on every term except the intercept. The temperature in the features is the temperature the flask actually reached, not the typed setpoint, when a measured peak exists.

Centred on 80 °C, 1.10 equivalents, 3.5 L/kg, 1.5 h and 1.0 mol%:

```
Yield % = 95.202
  + 1.716 · (T − 80) / 10
  + 1.558 · (eq B − 1.10) / 0.10
  + 0.607 · (L/kg − 3.5)
  + 0.953 · (h − 1.5)
  + 2.284 · (mol% − 1)
  − 6.965 · max(0, 3 − L/kg)²
  + 0.157 · max(0, T − 95)

log(impurity %) = −1.802
  + 0.717 · (T − 80) / 10
  + 0.356 · (eq B − 1.10) / 0.10
  − 0.136 · (L/kg − 3.5)
  + 0.045 · (h − 1.5)
  + 0.059 · (mol% − 1)
  + 0.249 · max(0, 3 − L/kg)²
  + 0.016 · max(0, T − 95)
```

Fit on the 54 lab rows:

| | Yield | Log impurity |
|---|---|---|
| R² | 0.57 | 0.95 |
| Mean absolute error | 1.85 points | 0.123 |
| Residual scale used for intervals | 1.09 points | 0.11 |

Yield R² is modest because a few stalled slurry runs and ordinary batch noise sit in the same sheet. Impurity is the steep, well-determined response: about a doubling every 10 °C, and a clear rise with extra B. That is the constraint that chooses the recipe. The thick-slurry term is large and negative on yield. It is there so L-021 (2.0 L/kg, yield 67%) can teach the model that a stalled slurry is real, without widening every normal prediction.

The 90% band is not a single ±1.64σ. On the mobile-slurry window the yield residuals are skewed, so the downward offset (2.48 points) and the upward offset (3.37 points) are taken from the residuals themselves, and then widened again by scale: 1.15× at pilot, 1.35× at plant, with extra width if the jacket is past its stop, the solvent is thick, or the batch is hotter than 95 °C. Above 100 °C the chemistry is anchored at the hottest calibrated point. Yield is eased down and impurity is allowed to rise only until excess B runs out. The interval opens further. It does not pretend the HPLC area is known to two decimals once the jacket has already given up.

Plant corrections that are not inside the ridge:

- The temperature used at pilot and plant is the heat-balance temperature, not the setpoint.
- Below 3.2 L/kg, plant yield loses 8 points per L/kg. ELN-0457 says 3.0 L/kg is still mobile in the lab and gives no plant number. The 3.2 floor and the 8 points are an assumption for the retreat-curve agitator, not a fitted coefficient.
- A pilot penalty is inherited only when the pilot was worse than the lab model. A kinder pilot does not improve the plant prediction. On this file that bias is zero.

Residual palladium is not in the ridge. Isolated P carries about 4.65 ppm Pd per mol% charged, a little higher when the batch is dilute, with the ICP-MS relative error and a small batch term. At 1.0 mol% and 3.2 L/kg that is 4.7 ppm, upper interval 5.5, against a cap of 10.

The coefficients, the parity plot and the term table are on the Models screen. The same equation is in the model registry and on the Compute tab. `submission/model_report.json` stores the coefficients under `regression`.

## 5. Heat

The calorimetry note gives −205 kJ/mol B and 1.85 kJ/kg/K. Accumulation at the end of the feed is anchored on that note: about 29% of B still unreacted after a 1 h feed at 80 °C and 1 mol% Pd. A colder batch, less catalyst, or a shorter feed leaves more B waiting.

Cooling uses the water-trial U and area, then a process factor. The pilot factor, 0.86, is the value that puts PB-02 on the jacket stop: observed peak 92.2 °C, jacket pinned at 25 °C, 36 minute feed. The plant factor, 0.70, is harsher on purpose. R-401 has no measured process-side U, and the site note says to expect worse than the water trial. The jacket floor is 30 °C.

At the signed recipe the three reactors look like this:

| Scale | Dose heat | Cooling at setpoint | Margin | Overshoot |
|---|---|---|---|---|
| Lab R-01 | 0.01 kW | 1.26 kW | 1.25 kW | 0 °C |
| Pilot R-201 | 0.74 kW | 2.70 kW | 1.95 kW | 0 °C |
| Plant R-401 | 7.44 kW | 14.91 kW | 7.47 kW | 0 °C |

The lab column is why a short dose looks safe in a flask. The inventory of unreacted B does not care about jacket area. That is the MTSR: setpoint plus the unreacted fraction times the adiabatic rise. It is the same number in the flask and in R-401.

## 6. The fourteen runs that were bought

The budget was 12 lab runs and 2 pilots. All fourteen came back. Each line below is the chromatogram next to this model. A positive yield gap means the batch beat the model.

| Run | Scale | Yield measured | Yield model | I measured | I model |
|---|---|---|---|---|---|
| Recipe replicate A | lab | 93.8% | 94.1% | 0.081 | 0.085 |
| Recipe replicate B | lab | 93.8% | 94.2% | 0.071 | 0.087 |
| Colder edge, 72 °C | lab | 93.2% | 93.8% | 0.069 | 0.074 |
| Hotter edge, 78 °C | lab | 95.3% | 94.8% | 0.106 | 0.115 |
| Less B (already at 1.00, so a third replicate) | lab | 93.9% | 94.2% | 0.075 | 0.087 |
| More B, 1.06 eq | lab | 96.2% | 95.0% | 0.101 | 0.104 |
| Leaner solvent, 2.8 L/kg | lab | 93.2% | 93.5% | 0.088 | 0.088 |
| Richer solvent, 3.8 L/kg | lab | 93.3% | 94.5% | 0.070 | 0.079 |
| Less catalyst, 0.75 mol% | lab | 91.2% | 93.6% | 0.085 | 0.085 |
| More catalyst, 1.35 mol% | lab | 95.2% | 94.9% | 0.077 | 0.087 |
| Shorter lab dose, 1 h | lab | 92.6% | 92.0% | 0.072 | 0.077 |
| Full shift dose, 4 h | lab | 93.8% | 94.8% | 0.082 | 0.086 |
| Confirm the recipe on R-201 | pilot | 93.4% | 94.1% | 0.077 | 0.085 |
| Shorter feed on R-201, 1.75 h | pilot | 93.7% | 92.7% | 0.072 | 0.079 |

The two replicates and the 50 L confirmation of the same charge agree: yield near 93.5–93.8%, impurity near 0.07–0.08, all inside the plant interval. The hotter flask and the 1.06-equivalent flask both stay under 0.15 area% and both spend the room the signed point keeps. Less catalyst drops the lab yield to 91.2%. The ridge had said 93.6% there, so that corner is where the linear yield term is optimistic, and it is close to the registered 90% floor. The plant stays at 1 mol%.

The 50 L recipe batch peaked at 74.2 °C. The jacket went down to about 59 °C. The heat balance, while the batch stays at 74 °C, puts the jacket near 60 °C. The 1.75 h feed on the same reactor also held. That is not a reason to shorten R-401. PB-02 was a 36 minute feed at 85 °C, and this pair did not run that feed. The signed dose stays at 3.25 h.

The full comparison, including the gaps, is the first table on the Experiments screen.

## 7. Why this point, and not the cheaper neighbour

The search minimises cost at the low end of the yield interval, inside a grid that stays on the lab support, then a local search. A point is kept only if the cautious end of the interval still clears an internal guardrail: yield at least 91%, impurity upper bound at most 0.132 area%, palladium upper bound at most 9 ppm, overshoot at most 0.5 °C, and the jacket still holding after a further 15% cut in U. The registered limits are looser. The guardrail is there so a bad day does not land on the specification line.

The search offered 74 °C, 1.06 eq, 3.2 L/kg, 3.25 h and 0.7 mol% at about €76/kg. It was not adopted. The recipe had already been replicated in the 1 L reactor, and both 50 L batches of that charge were either running or back. Walking away from a confirmed point for one cheaper, unverified chromatogram is how a plant recipe fails on an ordinary day. The 0.75 mol% lab run is the evidence against going to 0.7 mol%: yield 91.2%. The 1.06-equivalent run is real and a bit cheaper on paper. It is one chromatogram, and every historical pilot that used more than 1.00 equivalent already missed 0.15 area%.

## 8. The ten plant conditions that are predicted, not run

`predictions.csv` scores each hold-out with a 90% interval. Short doses at this solvent ratio (H01, H07, H10) leave the calibrated map. The interval says impurity fails 0.15 area%, and the band is wide on purpose. H09, long and cool, is the row that looks like the signed recipe. The others are predictions of batches we would not sign.

## 9. What DecaOS is, on this file

The screens are one argument, not a catalogue of tools.

| Screen | What it shows |
|---|---|
| Story | The campaign in reading order |
| Overview | What is done, what is not, and the path from the file to a signature |
| Knowledge | The chemistry and the limits |
| Data | Bronze, silver, and what was held out of the fit |
| Models | The ridge, the signed recipe, the jacket, the pilots, the hold-outs |
| Experiments | The 14 bought runs against the ridge, then the budget log |
| Workflows | The five-step decision, the engines, and the model registry |
| Agent | A quoted answer from this same file |

The decision workflow is five LlamaIndex steps: clean the file, fit the lab, check the experiment plan, freeze one recipe, write the memo. It does not call a language model and it does not spend a run. `python3 run.py` is that workflow. The last step writes `recommendation.json`, `predictions.csv`, `memo.md` and the trace.

Questions on the agent page search a local Qdrant index of this file. Dense vectors are BGE-small, sparse vectors are BM25, fused by reciprocal rank. The answer is a sentence from a retrieved passage. Phoenix records the embedding, the passages and the quote. The same reads are MCP tools: the signed recipe, a jacket check, the file search, the remaining budget, and the workflow trace. None of them submits an experiment or changes the recipe.

Kinetic modelling is marked as a data gap. The file has endpoint HPLC, not concentration against time at several temperatures. The platform does not invent a rate law. Public property connectors are registered and not presented as live data. DP-7 decisions use this customer's files only.

## 10. How to reproduce

On a laptop, from a clean checkout, with the dependencies in `requirements.txt`:

```bash
python3 run.py
```

That refits the sheet and rewrites the submission files. It does not call the experiment API. The site is `docker compose up --build`, then http://localhost:3000. The offline checks are `python3 tests/test_clean.py` and `python3 tests/test_platform.py`.

`YOUR_TOKEN.txt` is the personal experiment token. It is gitignored. It is not in this report and it is not sent to the browser.

## 11. What this does not claim

- The plant has not been run. The recipe is a recommendation.
- Yield R² of 0.57 means the point prediction is good to about 2 yield points in the mobile window, not that every batch is explained.
- The plant process U of 70% of the water trial is an engineering assumption. The 50 L jackets support it. They do not measure R-401.
- The 8-point plant penalty below 3.2 L/kg is an assumption. The signed recipe is at 3.2, so that term is zero on the batch being signed.
- There is no mechanistic kinetic model, and none is displayed as live.
- A failed batch still costs more than the €2/kg the cheaper neighbour appeared to save.

## 12. On the first 500 L batch

Watch the jacket during the feed. If it sits on 30 °C for more than a few minutes, or the reactor is more than about 2 °C above 74 °C, slow or pause the pump. Do not push a short feed through a pinned jacket. If the loop is lost rather than merely at its stop, the B already charged can take this recipe to 105 °C, and a half-hour feed of the same charge to about 140 °C. Take the in-process impurity before the end of the hold. There is no second chance downstream, and there is no second scavenger pass that the file gives you for palladium.

The quiet failure is the other direction. The replicates left about 6% of A unreacted. That is why the yield is 94, not 99. A colder batch, or one with less catalyst, can miss 90% without ever overheating.
