"use client";

import { useState } from "react";
import { ArrowRight, BrainCircuit, Check, ChevronRight, CircleAlert, Database, FileCheck2, FlaskConical, Gauge, Lightbulb, Play, Search, ShieldCheck } from "lucide-react";

const STAGES = [
  { id: "01", icon: Database, label: "Evidence", title: "Collect & validate evidence", status: "complete", summary: "61 records unified across lab, pilot, ELN and equipment sources.", artifact: "Validated dataset", detail: "The data agent preserved the original records in Bronze, normalised units in Silver and held four suspect rows out of the model fit.", stats: [["59", "bronze rows"], ["57", "eligible rows"], ["31", "flags resolved"]], evidence: ["lab_runs.csv · 54 lab runs", "ELN-0412 · RC1 calorimetry", "PB-01–03 · 50 L batch records", "equipment.md · R-401 envelope"] },
  { id: "02", icon: Lightbulb, label: "Hypotheses", title: "Generate testable hypotheses", status: "complete", summary: "Three scale-up risks identified and ranked by decision impact.", artifact: "Hypothesis register", detail: "The supervisor linked impurity formation to temperature excursion, residual Pd to catalyst loading, and mixing risk to solvent ratio.", stats: [["3", "hypotheses"], ["2", "high impact"], ["1", "needs pilot"]], evidence: ["H1 · Fast dosing increases impurity through overshoot", "H2 · Catalyst can fall without losing conversion", "H3 · Solvent below 2.5 L/kg risks slurry stall"] },
  { id: "03", icon: Gauge, label: "Compute", title: "Execute scientific models", status: "complete", summary: "Five deterministic engines evaluated the same candidate recipes.", artifact: "Versioned results", detail: "Ridge models estimate endpoint quality. A physical heat balance corrects the actual batch temperature before cost and constraint engines rank candidates.", stats: [["5", "engines"], ["2,880", "candidates"], ["216", "feasible"]], evidence: ["quality-ridge-v3 · yield + impurity", "heat-balance-v1 · 7.47 kW margin", "cost-model-v2 · €78/kg", "interval-calibration-v1 · 90% PI"] },
  { id: "04", icon: FlaskConical, label: "Experiment", title: "Design the next experiment", status: "review", summary: "Two 50 L pilots selected to reduce the highest-value uncertainty.", artifact: "Approval request", detail: "The experiment agent chose pilots that test heat-transfer behaviour at scale. It cannot spend budget or run equipment without a scientist.", stats: [["2", "pilot runs"], ["12", "lab runs"], ["100%", "budget used"]], evidence: ["PB-new-01 · replicate signed recipe", "PB-new-02 · challenge feed-rate margin", "Expected information gain · High"] },
  { id: "05", icon: ShieldCheck, label: "Decision", title: "Recommend & transfer", status: "complete", summary: "One robust recipe clears every release gate at the 90% interval.", artifact: "Decision package", detail: "The optimiser retained the replicated recipe instead of a slightly cheaper unverified candidate. The engineer receives the result, evidence and unresolved limitations together.", stats: [["94.1%", "yield"], ["0.085%", "impurity"], ["€78/kg", "cost"]], evidence: ["74 °C · 1.0 eq B · 3.2 L/kg", "3.25 h dose · 1.0 mol% Pd", "Human signature required before R-401"] },
];

export default function WorkflowLab() {
  const [active, setActive] = useState(0);
  const stage = STAGES[active];
  const Icon = stage.icon;
  return (
    <section className="lab-shell">
      <aside className="lab-rail">
        <div className="lab-rail-head"><span className="live-dot" /> Investigation active<small>DP7-SCALE-001</small></div>
        <div className="overall-progress"><span><b>Workflow progress</b><em>5 / 5</em></span><i><b /></i></div>
        <ol>
          {STAGES.map((item, index) => {
            const ItemIcon = item.icon;
            return <li key={item.id}><button className={active === index ? "active" : ""} onClick={() => setActive(index)}><span className="stage-icon"><ItemIcon size={17} /></span><span><small>{item.id} · {item.label}</small><b>{item.title}</b></span><span className={`stage-state ${item.status}`}>{item.status === "review" ? <CircleAlert size={14} /> : <Check size={14} />}</span></button></li>;
          })}
        </ol>
        <div className="rail-note"><ShieldCheck size={16} /><span><b>Human gate enabled</b><small>No experiment or plant action can execute autonomously.</small></span></div>
      </aside>
      <div className="lab-main">
        <header className="lab-header"><div><p className="section-tag">STAGE {stage.id} · {stage.label}</p><h2>{stage.title}</h2><p>{stage.summary}</p></div><span className={`artifact-chip ${stage.status}`}><FileCheck2 size={15} /> {stage.artifact}</span></header>
        <div className="lab-grid">
          <div className="lab-execution">
            <div className="execution-head"><span><Icon size={17} /> Agent execution</span><b><span className="status-dot" /> COMPLETED IN 2.4s</b></div>
            <div className="agent-thought"><BrainCircuit size={22} /><div><small>SUPERVISOR ASSESSMENT</small><p>{stage.detail}</p></div></div>
            <div className="stat-row">{stage.stats.map(([value,label]) => <div key={label}><strong>{value}</strong><span>{label}</span></div>)}</div>
            <div className="tool-log"><p><Play size={13} fill="currentColor" /> TOOL EXECUTION LOG</p>{stage.evidence.map((item, i) => <div key={item}><span>{String(i + 1).padStart(2,"0")}</span><code>{item}</code><Check size={14} /></div>)}</div>
          </div>
          <aside className="evidence-panel">
            <div className="evidence-head"><Search size={16} /><b>Evidence & provenance</b><span>{stage.evidence.length} linked</span></div>
            <p>Every claim in this stage can be traced to a source record or versioned computation.</p>
            {stage.evidence.map((item, i) => <button key={item}><span className="file-icon">{i + 1}</span><span><b>{item.split(" · ")[0]}</b><small>{item.split(" · ")[1] || "Versioned artifact"}</small></span><ChevronRight size={14} /></button>)}
            <div className="confidence"><span><b>Evidence confidence</b><em>High</em></span><i><b /></i><small>3 independent source types agree</small></div>
          </aside>
        </div>
        <div className="lab-nav"><button disabled={active === 0} onClick={() => setActive(v => v - 1)}>← Previous stage</button><span>{active + 1} of {STAGES.length}</span><button disabled={active === STAGES.length - 1} onClick={() => setActive(v => v + 1)}>Next stage <ArrowRight size={14} /></button></div>
      </div>
    </section>
  );
}
