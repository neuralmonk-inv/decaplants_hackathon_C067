# DecaOS for DP-7

Local view of the Unified DecaPlants platform for step DP-7, and the plant recommendation that sits at the end of it.

The 1 L sheet is cleaned, yield and impurity are fit where the lab jacket can actually hold the setpoint, and plant reactor R-401 is corrected with the heat balance from the calorimetry note and the three pilot batch records. Google Cloud deploy is not in this build.

The shareable write-up is [submission/TECH_REPORT.md](submission/TECH_REPORT.md). The one-page note for the tech-transfer engineer is [submission/memo.md](submission/memo.md). The mail that points at both is [submission/EMAIL.md](submission/EMAIL.md).

## Run the decision

```bash
python3 tests/test_clean.py
python3 run.py
```

`python run.py` runs a LlamaIndex workflow (ingest, fit, design, freeze, brief). It does not call the network and it does not call a language model. It rewrites:

- `submission/recommendation.json` — one R-401 recipe
- `submission/predictions.csv` — ten holdout plant intervals
- `submission/memo.md` — one page for the tech-transfer engineer
- `experiments/workflow_trace.json` — the five steps, and what each one decided
- `data/medallion/` — bronze copies, silver in one unit system, gold with heat, cost and pass or fail

## Run the site

```bash
docker compose up --build
```

Open http://localhost:3000. The API is on port 8000. The main demo path is Home → Platform → Problem → Data → Agent Lab → Decision.

On Workflows, Run workflow executes the same five steps as `python run.py` and rewrites the decision files. It does not call the experiment API.

`/platform` is the complete scientific operating-system view: architecture, scientific connectors and knowledge graph, compute-engine status, typed tool and model registries, application catalog, workflow builder, stale-evidence detection and guardrail reconciliation. It labels capabilities as live, partial, connector-backed or blocked by missing scientific data. DP-7 never presents a mechanistic kinetic model or external property lookup as live when the required data or connection is absent.

Agents connect to the same API at `http://127.0.0.1:8000/mcp`. The tools are `signed_recipe`, `heat_check`, `ask_plant_file`, `experiment_budget`, and `workflow_trace`. They read the file. They do not submit a run and they do not change the signed recipe.

## CI

`.github/workflows/ci.yml` runs the offline checks on every push. The GCP job reads the Actions secret `GCP_CREDENTIALS`, which is the service account JSON key. It is not stored in the repo. Until that secret exists, the job reports that and skips login.

## Ask the plant file

The agent page searches a local Qdrant collection. Dense vectors are BGE-small and sparse vectors are BM25. The answer is quoted from the retrieved passages. It does not call a language model, and `python run.py` does not open the index.

```bash
PYTHONPATH=src .venv/bin/python -m decaos.rag
```

The first run downloads the two embedding models. After that the search is local. Stop the API before rebuilding the index, because the local Qdrant folder is locked while the API is serving questions.

## Traces

Open-source Phoenix records each question and each workflow step. The question span holds the BGE embedding, the Qdrant passages, and the quoted answer. The five decision steps sit under one agent span. Nothing in the trace is a language-model call.

```bash
PHOENIX_WORKING_DIR=.phoenix .venv/bin/phoenix serve
```

Open http://127.0.0.1:6006, project `decaos-dp7`. The agent page links there. If Phoenix is not running, the export gives up after about a second and `python run.py` still writes the recipe.

## Experiment budget

Twelve lab runs and two 50 L pilots are described in `experiments/plan.json` after `run.py`. Sending them spends the budget and cannot be undone:

```bash
python3 experiments/spend.py
python3 run.py
```

The token stays in `YOUR_TOKEN.txt`. It is not copied into the image. Compose mounts that file read-only, and the agent page uses it only to read the remaining budget. The token is not sent to the browser, and the page does not submit a run. Pilots take about 90 minutes. Run them early. Running `experiments/spend.py` again refreshes pilot results and does not submit a title that is already in the log. Then run `python3 run.py` once more.

## What the recipe is protecting

Yield at least 90%, impurity I at most 0.15 area%, residual palladium at most 10 ppm, dose at most 4 hours. Cost and PMI use `tools/economics.py`, which is the function the challenge scores with. A batch that only clears the spec on a good day is not the one written down.
