To: oceane.mavros@decaplants.com
Subject: Hackathon submission – C067

Océane,

Please find my DP-7 submission for candidate C067.

Signed recipe for R-401, 500 L working volume: 74 °C, 1.00 eq B, 3.2 L/kg 2-MeTHF, B dosed over 3.25 h, 1.0 mol% Pd.

Predicted plant result, 90% interval: yield 94.1% (90.76–98.65), impurity I 0.085 area% (0.064–0.108), residual Pd 4.7 ppm (upper 5.5). Cost €78/kg P, PMI 6.5. The derated jacket has about 7.5 kW spare. A further 15% cut in plant U still holds the setpoint.

The files in the repository:

- submission/recommendation.json — the plant recipe
- submission/predictions.csv — the ten hold-out intervals
- submission/memo.md — one page for the tech-transfer engineer
- submission/TECH_REPORT.md — the full technical report: the ridge, the heat balance, the fourteen bought runs, and what the screens show
- Code: python3 run.py refits the sheet and rewrites the submission. It does not call the experiment API.

Repository: https://github.com/neuralmonk-inv/decaplants_hackathon_C067

The regression is a ridge on 54 cleaned 1 L rows. Yield R² is 0.57. Log impurity R² is 0.95. The five pilot batches check the fit. They are not rows in it. All 12 lab runs and both 50 L pilots are back. Two 1 L replicates and the 50 L confirmation of this charge returned yield 93.4–93.8% and impurity I 0.071–0.081, inside the plant interval. The jacket on that 50 L batch went to about 59 °C against a predicted 60 °C, and the peak was 74.2 °C.

I did not adopt a cheaper neighbour at 0.7 mol% Pd. The 0.75 mol% lab run returned 91.2% yield, too close to the 90% floor. The first thing that fails at 500 L is a short feed: the jacket pins, the batch climbs, and impurity I is made before the hold is over. If cooling is lost, the B still unreacted at the end of this dose can take the batch to 105 °C.

Happy to walk through the fit, the jacket balance, or the experiment log.

Candidate C067
