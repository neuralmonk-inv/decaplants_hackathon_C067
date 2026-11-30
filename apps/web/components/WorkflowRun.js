"use client";

import { useEffect, useState } from "react";
import { Check, LoaderCircle, Play } from "lucide-react";

const ORDER = ["Ingest", "Model", "Designer", "Optimiser", "Brief"];

const TITLES = {
  Ingest: "Load and validate",
  Model: "Fit quality and heat",
  Designer: "Check the experiment plan",
  Optimiser: "Freeze the plant recipe",
  Brief: "Write the decision package",
};

const BLANK = ORDER.map((name) => ({ name, decision: "", detail: "" }));

function text(value) {
  if (value === undefined || value === null || value === "") return "—";
  return String(value);
}

function gates(prediction, recipe) {
  const passes = prediction?.passes;
  if (!passes || !recipe) return [];
  return [
    ["Assay yield", `${text(prediction.yield_pct)}%`, `${text(prediction.yield_lo90)}–${text(prediction.yield_hi90)}`, "≥ 90%", passes.yield],
    ["Impurity I", `${text(prediction.impurity_pct)}%`, `upper ${text(prediction.impurity_hi90)}`, "≤ 0.15%", passes.impurity],
    ["Residual Pd", `${text(prediction.pd_ppm)} ppm`, `upper ${text(prediction.pd_hi90)}`, "≤ 10 ppm", passes.pd],
    ["B dose", `${text(recipe.t_dose)} h`, "one shift", "≤ 4.0 h", passes.dose],
    ["Jacket", `${text(prediction.overshoot_C)} °C overshoot`, `${text(prediction.cooling_margin_kW)} kW spare`, "≤ 1 °C", passes.heat],
    ["Solvent", `${text(recipe.solvent)} L/kg`, "slurry floor", "≥ 3.0", passes.solvent],
  ];
}

function knobs(recipe) {
  if (!recipe || recipe.T === undefined) return [];
  return [
    [`${text(recipe.T)} °C`, "Temperature"],
    [`${text(recipe.eq_B)} eq`, "B charged"],
    [`${text(recipe.solvent)} L/kg`, "2-MeTHF"],
    [`${text(recipe.t_dose)} h`, "B dose"],
    [`${text(recipe.cat)} mol%`, "Palladium"],
  ];
}

export default function WorkflowRun({ initial }) {
  const seeded = initial?.steps?.length ? initial.steps : BLANK;
  const [phase, setPhase] = useState(initial?.prediction?.yield_pct != null ? "done" : "idle");
  const [steps, setSteps] = useState(seeded);
  const [picked, setPicked] = useState(null);
  const [decision, setDecision] = useState(initial || null);
  const [elapsed, setElapsed] = useState(null);
  const [error, setError] = useState("");
  const [startedAt, setStartedAt] = useState(null);
  const [now, setNow] = useState(0);

  useEffect(() => {
    if (phase !== "running") return undefined;
    const id = setInterval(() => setNow(Date.now()), 200);
    return () => clearInterval(id);
  }, [phase]);

  const filled = steps.filter((step) => step.decision);
  const runningName = phase === "running" ? ORDER.find((name) => !filled.some((step) => step.name === name)) : null;
  const follow = picked == null ? Math.max(0, filled.length - 1) : picked;
  const selected = steps[follow] || steps[0];
  const prediction = decision?.prediction || {};
  const recipe = decision?.recipe || {};
  const rows = gates(prediction, recipe);
  const clear = prediction.all_pass === true;
  const liveSeconds = startedAt ? ((now - startedAt) / 1000).toFixed(1) : null;

  let status = "The last run is on disk. Run again to refit this record.";
  if (phase === "idle") status = "Nothing has been written yet.";
  if (phase === "running") status = `Running ${TITLES[runningName] || "the plant decision"} · ${liveSeconds || "0.0"}s`;
  if (phase === "done" && elapsed != null) status = `Finished in ${(elapsed / 1000).toFixed(1)}s. Wrote the recipe, the ten holdout intervals, and the memo.`;
  if (error) status = error;

  async function run() {
    setError("");
    setPhase("running");
    setSteps(BLANK);
    setPicked(null);
    setElapsed(null);
    setStartedAt(Date.now());
    setNow(Date.now());
    try {
      const response = await fetch("/api/workflow/run", { method: "POST" });
      const type = response.headers.get("content-type") || "";
      if (!response.ok || !type.includes("text/event-stream")) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || `The run did not start (${response.status}).`);
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let finished = false;
      while (!finished) {
        const chunk = await reader.read();
        if (chunk.done) break;
        buffer += decoder.decode(chunk.value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";
        for (const part of parts) {
          const line = part.split("\n").find((item) => item.startsWith("data: "));
          if (!line) continue;
          const event = JSON.parse(line.slice(6));
          if (event.type === "step") {
            setSteps((current) => current.map((step) => (
              step.name === event.name
                ? { name: event.name, decision: event.decision, detail: event.detail }
                : step
            )));
          } else if (event.type === "done") {
            setDecision(event);
            setSteps(event.steps?.length ? event.steps : BLANK);
            setElapsed(event.elapsed_ms);
            setPhase("done");
            finished = true;
          } else if (event.type === "error") {
            throw new Error(event.detail || "The workflow failed.");
          }
        }
      }
      setPhase((current) => (current === "running" ? "done" : current));
    } catch (exc) {
      setError(exc.message || "The workflow failed.");
      setPhase("error");
    }
  }

  return (
    <div className="wf">
      <div className="wf-bar">
        <div>
          <b>DP-7 → reactor R-401</b>
          <small>{status}</small>
        </div>
        <button className="wf-run" type="button" onClick={run} disabled={phase === "running"}>
          {phase === "running" ? <LoaderCircle size={15} className="wf-spin" /> : <Play size={13} fill="currentColor" />}
          {phase === "running" ? "Running" : decision ? "Run again" : "Run workflow"}
        </button>
      </div>
      <div className="wf-body">
        <ol className="wf-steps">
          {ORDER.map((name, index) => {
            const step = steps.find((item) => item.name === name) || { name, decision: "" };
            const state = step.decision ? "done" : name === runningName ? "running" : "waiting";
            return (
              <li key={name}>
                <button type="button" className={follow === index ? "on" : ""} onClick={() => setPicked(index)} disabled={!step.decision && state !== "running"}>
                  <span className={`wf-mark ${state}`}>{state === "done" ? <Check size={13} /> : String(index + 1).padStart(2, "0")}</span>
                  <span>
                    <small>{state === "running" ? "Running" : state === "done" ? "Done" : "Waiting"}</small>
                    <b>{TITLES[name]}</b>
                  </span>
                </button>
              </li>
            );
          })}
        </ol>
        <div className="wf-main">
          {rows.length > 0 && (
            <section className="wf-decision">
              <div className="wf-hero">
                <div>
                  <small>Cost of goods, if the batch passes</small>
                  <strong>€{text(prediction.cost_eur_per_kg)}</strong>
                  <span>per kg P · PMI {text(prediction.pmi)} · bad day €{text(prediction.cost_at_low_yield)}/kg</span>
                </div>
                <p className={clear ? "pass" : "fail"}>{clear ? "Every release gate holds on the 90% interval." : "A gate fails. Do not sign this recipe."}</p>
              </div>
              <div className="wf-knobs">
                {knobs(recipe).map(([value, label]) => (
                  <div key={label}><strong>{value}</strong><span>{label}</span></div>
                ))}
              </div>
              <table className="wf-gates">
                <tbody>
                  {rows.map(([label, value, band, limit, ok]) => (
                    <tr key={label}>
                      <td>{label}</td>
                      <td>{value}</td>
                      <td>{band}</td>
                      <td>{limit}</td>
                      <td className={ok ? "pass" : "fail"}>{ok ? "Pass" : "Fail"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {decision?.stressed_margin_kW != null && (
                <p className="wf-note">At 85% of the water-trial heat-transfer coefficient the jacket still has {text(decision.stressed_margin_kW)} kW spare{decision.stressed_overshoot_C ? `, with ${text(decision.stressed_overshoot_C)} °C of overshoot` : ""}.</p>
              )}
              {phase === "running" && <p className="wf-note">These figures are the previous run. They update when this one finishes.</p>}
              {decision?.rationale && <p className="wf-note">{decision.rationale}</p>}
              <p className="wf-note">A person still signs this. The workflow writes the files and stops. It does not send the recipe to the plant, and it does not spend the twelve lab runs or the two pilots.</p>
            </section>
          )}
          <section className="wf-step">
            <p className="section-tag">{selected?.name || "Workflow"}</p>
            <h2>{TITLES[selected?.name] || "Plant decision"}</h2>
            <p>{selected?.decision || (phase === "running" ? "This step has not finished." : "Run the workflow to read the record and freeze a recipe.")}</p>
            {selected?.detail && <p className="wf-detail">{selected.detail}</p>}
          </section>
        </div>
      </div>
    </div>
  );
}
