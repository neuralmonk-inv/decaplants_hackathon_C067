"""The plant decision as a LlamaIndex workflow.

Five steps, in order: ingest, fit, design, freeze, brief. The steps call the
same cleaning and model code as the submission. They do not call the
experiment API and they do not call a language model. The last step writes
the files. A person still signs the recipe. Each step is a Phoenix span.
A collector that is not running does not stop the decision.
"""

from __future__ import annotations

import asyncio
import json
import time

from workflows import Context, Workflow, step
from workflows.events import Event, StartEvent, StopEvent

from decaos.clean import load_pack
from decaos.medallion import write_medallion
from decaos.model import ProcessModel, optimise
from decaos.observe import note, span
from decaos.paths import EXPERIMENTS, SUBMISSION
from decaos.submit import _confirmed_recipe, _round_cond, build_submission


class Ingested(Event):
    steps: list[dict[str, str]]


class Fitted(Event):
    steps: list[dict[str, str]]


class Designed(Event):
    steps: list[dict[str, str]]


class Frozen(Event):
    steps: list[dict[str, str]]
    recipe: dict[str, float]


class StepNoted(Event):
    """One finished step, published so the page can show it before the run ends."""

    name: str
    decision: str
    detail: str
    index: int


def _note(steps, name, decision, detail):
    copied = list(steps)
    copied.append({"name": name, "decision": decision, "detail": detail})
    return copied


def _read(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _mark(current, decision, detail):
    note(current, **{"input.value": decision, "output.value": detail})


def _finish(ctx, steps, name, decision, detail):
    done = _note(steps, name, decision, detail)
    ctx.write_event_to_stream(
        StepNoted(name=name, decision=decision, detail=detail, index=len(done))
    )
    return done


def _recipe_line(cond):
    return (
        f"{cond['T']:g} °C, {cond['eq_B']:g} eq, {cond['solvent']:g} L/kg, "
        f"{cond['t_dose']:g} h, {cond['cat']:g} mol%"
    )


class PlantWorkflow(Workflow):
    """Clean, fit, decide, freeze, write. No network."""

    @step
    async def ingest(self, ctx: Context, ev: StartEvent) -> Ingested:
        with span("Ingest", "CHAIN") as current:
            pack = load_pack()
            written = write_medallion(pack)
            n_silver = len(pack["silver"])
            n_fit = len(pack["fit_rows"])
            held = n_silver - n_fit
            decision = "Bronze stays as written. Silver is one unit system. Flagged rows stay out of the fit."
            detail = (
                f"{written['bronze']} bronze rows, {n_silver} silver, {n_fit} in the fit, "
                f"{held} held out, {len(pack['issues'])} flagged. "
                "Wrote data/medallion/bronze and data/medallion/silver."
            )
            _mark(current, decision, detail)
            return Ingested(steps=_finish(ctx, [], "Ingest", decision, detail))

    @step
    async def fit(self, ctx: Context, ev: Ingested) -> Fitted:
        with span("Model", "CHAIN") as current:
            pack = load_pack()
            model = ProcessModel(pack)
            written = write_medallion(pack, model)
            pb02 = next(row for row in model.pilot_checks if row["run_id"] == "PB-02")
            decision = "Yield and impurity come from the 1 L sheet. Plant temperature comes from the jacket."
            detail = (
                f"{model.n_lab} lab rows in the fit. Yield interval offsets {model.yield_down:.2f} down "
                f"and {model.yield_up:.2f} up. PB-02 peak {pb02['T_max_obs']} °C, model overshoot "
                f"{pb02['overshoot_pred']} °C. "
                f"Wrote data/medallion/gold ({written['gold']} runs, {written['holdouts']} holdouts)."
            )
            _mark(current, decision, detail)
            return Fitted(steps=_finish(ctx, ev.steps, "Model", decision, detail))

    @step
    async def design(self, ctx: Context, ev: Fitted) -> Designed:
        with span("Designer", "CHAIN") as current:
            plan = _read(EXPERIMENTS / "plan.json", {"runs": []})
            log = _read(EXPERIMENTS / "log.json", {"runs": []})
            logged = {row.get("title"): row for row in log.get("runs", [])}
            done = running = waiting = 0
            for item in plan.get("runs", []):
                status = (logged.get(item["title"]) or {}).get("status")
                if status == "done":
                    done += 1
                elif status == "running":
                    running += 1
                else:
                    waiting += 1
            if running:
                decision = "Pilots are still in R-201. This step does not post another experiment."
            elif waiting:
                decision = "Some planned titles are unsent. The workflow does not spend the budget."
            else:
                decision = "Every planned title is already in the log. Nothing new to send."
            detail = f"{done} done, {running} running, {waiting} not sent, of {len(plan.get('runs', []))} planned."
            _mark(current, decision, detail)
            return Designed(steps=_finish(ctx, ev.steps, "Designer", decision, detail))

    @step
    async def freeze(self, ctx: Context, ev: Designed) -> Frozen:
        with span("Optimiser", "CHAIN") as current:
            pack = load_pack()
            model = ProcessModel(pack)
            pinned = _confirmed_recipe(pack)
            search = optimise(model)
            offered = _round_cond(search["conditions"])
            offered_cost = search["prediction"].get("cost_eur_per_kg")
            if pinned:
                recipe = pinned
                decision = "The replicated recipe stays. The search does not walk away from it while the pilots are out."
                detail = (
                    f"Signed {_recipe_line(recipe)}. "
                    f"The search offered {_recipe_line(offered)} at €{offered_cost}/kg, and it was not adopted."
                )
            else:
                recipe = offered
                decision = "No replicate pair yet, so the search's feasible point is the one written down."
                detail = f"Signed {_recipe_line(recipe)} at €{offered_cost}/kg."
            pred = model.predict(recipe, "plant")
            detail += (
                f" At that point the plant interval is yield {pred['yield_pct']}% "
                f"({pred['yield_lo90']}–{pred['yield_hi90']}), I {pred['impurity_pct']} "
                f"(upper {pred['impurity_hi90']}), jacket spare {pred['cooling_margin_kW']} kW. "
                f"If the loop is lost, the unreacted B can take the batch to {pred['mtsr_C']:.0f} °C."
            )
            _mark(current, decision, detail)
            return Frozen(steps=_finish(ctx, ev.steps, "Optimiser", decision, detail), recipe=recipe)

    @step
    async def brief(self, ctx: Context, ev: Frozen) -> StopEvent:
        with span("Brief", "CHAIN") as current:
            written = build_submission()
            got = _round_cond(written["plant_recipe_R401"])
            if got != ev.recipe:
                raise RuntimeError(f"workflow froze {ev.recipe} but the writer emitted {got}")
            out = written["predicted_plant_outcome"]
            decision = (
                f"Wrote the one-page memo. Yield {out['yield_pct']}%, I {out['impurity_pct']}, "
                f"€{out['cost_eur_per_kg']}/kg. The engineer signs it. The workflow does not."
            )
            detail = "submission/recommendation.json, predictions.csv and memo.md. No call to the experiment API."
            steps = _finish(ctx, ev.steps, "Brief", decision, detail)
            _mark(current, decision, detail)
            return StopEvent(
                result={
                    "engine": "llama-index-workflows",
                    "steps": steps,
                    "recipe": got,
                    "outcome": out,
                }
            )


def _write_trace(result):
    EXPERIMENTS.mkdir(exist_ok=True)
    payload = {
        "engine": result["engine"],
        "steps": result["steps"],
        "recipe": result["recipe"],
    }
    (EXPERIMENTS / "workflow_trace.json").write_text(
        json.dumps(payload, indent=2) + "\n",
        encoding="utf-8",
    )
    return payload


async def run_agent():
    with span("PlantWorkflow", "AGENT") as current:
        note(current, **{"input.value": "DP-7 plant decision", "agent.name": "PlantWorkflow"})
        workflow = PlantWorkflow(timeout=180)
        result = await workflow.run()
        _write_trace(result)
        note(current, **{"output.value": json.dumps(result["recipe"])})
        return result


def run_agent_sync():
    return asyncio.run(run_agent())


async def iter_agent():
    """Run the plant decision and yield each step as soon as it finishes."""
    started = time.perf_counter()
    yield {"type": "start", "total": 5}
    with span("PlantWorkflow", "AGENT") as current:
        note(current, **{"input.value": "DP-7 plant decision", "agent.name": "PlantWorkflow"})
        workflow = PlantWorkflow(timeout=180)
        handler = workflow.run()
        async for ev in handler.stream_events():
            if isinstance(ev, StepNoted):
                yield {
                    "type": "step",
                    "name": ev.name,
                    "decision": ev.decision,
                    "detail": ev.detail,
                    "index": ev.index,
                }
        result = await handler
        _write_trace(result)
        note(current, **{"output.value": json.dumps(result["recipe"])})
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    yield {"type": "done", "elapsed_ms": elapsed_ms, "result": result}


if __name__ == "__main__":
    done = run_agent_sync()
    print(done["recipe"])
    for item in done["steps"]:
        print(f"{item['name']}: {item['decision']}")
    print(f"wrote {EXPERIMENTS / 'workflow_trace.json'} and {SUBMISSION}")
