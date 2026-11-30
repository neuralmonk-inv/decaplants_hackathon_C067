"use client";

import { useState } from "react";
import { AlertTriangle, AppWindow, ArrowDown, Atom, Boxes, BrainCircuit, Check, CheckCircle2, ChevronRight, CircleDot, Database, FlaskConical, Gauge, GitBranch, LibraryBig, Network, ShieldCheck, Wrench } from "lucide-react";
import WorkflowRun from "./WorkflowRun";

const TABS = [
  ["overview", "Architecture", Boxes],
  ["knowledge", "Knowledge", Network],
  ["compute", "Compute", Gauge],
  ["registry", "Registry", LibraryBig],
  ["apps", "Applications", AppWindow],
  ["workflow", "Workflow", GitBranch],
];

export default function PlatformConsole({ platform }) {
  const [tab, setTab] = useState("workflow");
  const running = tab === "workflow";
  return (
    <section className={`platform-console${running ? " is-run" : ""}`}>
      <nav className="platform-tabs" aria-label="Platform capabilities">
        {TABS.map(([id,label,Icon]) => <button key={id} className={tab === id ? "active" : ""} onClick={() => setTab(id)}><Icon size={15}/>{label}</button>)}
      </nav>
      {running ? <WorkflowRun initial={platform.last_run} /> : (
        <div className="platform-content">
          {tab === "overview" && <Architecture platform={platform} setTab={setTab} />}
          {tab === "knowledge" && <Knowledge platform={platform} />}
          {tab === "compute" && <Compute engines={platform.engines} prediction={platform.summary.prediction} />}
          {tab === "registry" && <RegistryView tools={platform.tools} models={platform.models} />}
          {tab === "apps" && <Applications apps={platform.applications} />}
        </div>
      )}
    </section>
  );
}

function Architecture({ platform, setTab }) {
  const layers = [
    { id:"knowledge", index:"01", icon:Database, title:"Scientific knowledge & data", question:"What do we know?", text:"Experiments, properties, literature, equipment, batches and economics.", stat:"2 live · 4 connectors" },
    { id:"compute", index:"02", icon:Gauge, title:"Scientific compute engine", question:"What can we calculate?", text:"Statistics, physics, thermodynamics, kinetics, optimization and uncertainty.", stat:`${platform.summary.live_engines}/${platform.summary.total_engines} engines live` },
    { id:"registry", index:"03", icon:BrainCircuit, title:"Scientific agent runtime", question:"What should we investigate next?", text:"Reasoning, tool selection, hypotheses, experiment design and validation.", stat:`${platform.tools.filter(t=>t.status==="live").length} tools live` },
    { id:"apps", index:"04", icon:AppWindow, title:"Scientific applications", question:"What decision can the engineer make?", text:"Recipe optimization, scale-up, safety, experiment planning and transfer.", stat:`${platform.applications.length} applications` },
  ];
  return <div>
    <div className="platform-summary"><div><p className="section-tag">PLATFORM MAP</p><h2>Evidence flows down. Decisions remain traceable up.</h2></div><div className="platform-score"><strong>{platform.summary.live_engines}</strong><span>live scientific engines</span><small>DP‑7 project runtime</small></div></div>
    <div className="layer-stack">{layers.map((layer,i)=>{const Icon=layer.icon;return <div key={layer.id}><button onClick={()=>setTab(layer.id)}><span className="layer-number">{layer.index}</span><span className="layer-icon"><Icon size={20}/></span><span className="layer-copy"><small>{layer.question}</small><b>{layer.title}</b><p>{layer.text}</p></span><span className="layer-stat">{layer.stat}<ChevronRight size={14}/></span></button>{i<layers.length-1&&<ArrowDown className="layer-arrow" size={16}/>}</div>})}</div>
    <div className="health-strip">{platform.health.map(item=><div key={item.label} className={item.status}><span>{item.status==="current"||item.status==="clear"?<CheckCircle2/>:<AlertTriangle/>}</span><div><b>{item.label}</b><p>{item.detail}</p></div></div>)}</div>
  </div>;
}

function Knowledge({ platform }) {
  return <div>
    <SectionHead tag="SCIENTIFIC KNOWLEDGE" title="Documents become connected evidence." text="The project graph keeps entities, measurements, models and decisions linked to their provenance." />
    <div className="knowledge-layout">
      <div className="knowledge-graph"><div className="graph-center"><Atom/><b>{platform.graph.center.name}</b><small>central scientific entity</small></div>{platform.graph.nodes.map((node,i)=><div key={node.name} className={`graph-node node-${i+1}`}><small>{node.type}</small><b>{node.name}</b><span>{node.detail}</span></div>)}</div>
      <div className="connector-panel"><div className="panel-title"><Database size={16}/><b>Data connectors</b><span>{platform.connectors.filter(c=>c.status==="connected").length} connected</span></div>{platform.connectors.map(c=><div className="connector-row" key={c.name}><span className={`connector-state ${c.status}`}><CircleDot size={13}/></span><div><b>{c.name}</b><small>{c.kind} · {c.use}</small></div><em>{c.status}</em><p>{c.records}</p></div>)}</div>
    </div>
    <div className="truth-note"><ShieldCheck/><div><b>Truth boundary</b><p>External connectors are registered but not presented as live data. DP‑7 decisions currently use customer files only.</p></div></div>
  </div>;
}

function band(low, high, floor, ceil) {
  const scale = ceil - floor || 1;
  const start = Math.max(0, Math.min(100, ((Number(low) - floor) / scale) * 100));
  const end = Math.max(0, Math.min(100, ((Number(high) - floor) / scale) * 100));
  return { width: `${Math.max(2, end - start)}%`, offset: `${start}%` };
}

function fixed(value, digits) {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(digits) : null;
}

function Compute({ engines, prediction }) {
  const [selected,setSelected]=useState(engines[0].id); const active=engines.find(e=>e.id===selected);
  const yieldLow = fixed(prediction?.yield_lo90, 2);
  const yieldHigh = fixed(prediction?.yield_hi90, 2);
  const impLow = fixed(prediction?.impurity_lo90, 3);
  const impHigh = fixed(prediction?.impurity_hi90, 3);
  const yieldBand = yieldLow && yieldHigh ? band(yieldLow, yieldHigh, 80, 100) : null;
  const impBand = impLow && impHigh ? band(impLow, impHigh, 0, 0.2) : null;
  return <div><SectionHead tag="SCIENTIFIC COMPUTE ENGINE" title="Specialized engines, one decision context." text="The agent selects deterministic tools based on the question and the evidence that is actually available." />
    <div className="engine-layout"><div className="engine-list">{engines.map(e=><button key={e.id} className={selected===e.id?"active":""} onClick={()=>setSelected(e.id)}><span className={`engine-status ${e.status}`}/><span><small>{e.question}</small><b>{e.name}</b></span><em>{e.status}</em></button>)}</div>
    <div className="engine-detail"><div className="engine-detail-head"><Gauge/><div><small>ENGINE OUTPUT</small><h3>{active.name}</h3></div><Status value={active.status}/></div><p>{active.question}</p><div className="engine-result"><small>Current DP‑7 result</small><strong>{active.result}</strong><span>{active.implementation}</span></div><dl><div><dt>Evidence</dt><dd>{active.evidence}</dd></div><div><dt>Scientific limitation</dt><dd>{active.limitation}</dd></div></dl>{active.status==="data-gap"&&<div className="insufficient"><AlertTriangle/><span><b>Available data is insufficient</b><small>The system stops instead of inventing a kinetic model.</small></span></div>}</div></div>
    <div className="interval-card"><div><small>DP‑7 PREDICTION INTERVALS</small><b>The signed plant recipe, from the fitted model.</b></div>{yieldBand ? <Interval label="Yield" value={`${fixed(prediction.yield_pct, 1)}%`} low={`${yieldLow}%`} high={`${yieldHigh}%`} limit="≥ 90%" width={yieldBand.width} offset={yieldBand.offset}/> : <p>No fitted yield interval is on disk yet.</p>}{impBand ? <Interval label="Impurity I" value={`${fixed(prediction.impurity_pct, 3)}%`} low={`${impLow}%`} high={`${impHigh}%`} limit="≤ 0.15%" width={impBand.width} offset={impBand.offset}/> : null}</div>
  </div>;
}

function RegistryView({tools,models}) { return <div><SectionHead tag="SCIENTIFIC RUNTIME" title="Typed tools and governed models." text="Agents can discover capabilities, but applicability and validation state travel with every execution."/><div className="registry-grid"><div className="registry-panel"><div className="panel-title"><Wrench/><b>Scientific tool registry</b><span>{tools.length} tools</span></div>{tools.map(t=><div className="tool-row" key={t.name}><code>{t.name}()</code><Status value={t.status}/><p>{t.output}</p></div>)}</div><div className="registry-panel"><div className="panel-title"><LibraryBig/><b>Model registry</b><span>{models.length} versions</span></div>{models.map(m=><div className="model-card" key={m.id}><div><b>{m.id}</b><code>v{m.version}</code></div><p>{m.category}</p>{m.summary && <p className="model-fit">{m.summary}</p>}{m.equation && <p className="model-fit">{m.equation}</p>}<span>{m.validation}</span><em>{m.plant?"plant validated":"review required"}</em></div>)}</div></div></div> }

function Applications({apps}) { return <div><SectionHead tag="SCIENTIFIC APPLICATIONS" title="Different decisions. The same scientific core." text="Each application assembles shared evidence, engines and approval gates into a focused engineering workflow."/><div className="application-grid">{apps.map((app,i)=><article key={app.name}><span>0{i+1}</span><div className="app-icon"><FlaskConical/></div><Status value={app.status}/><h3>{app.name}</h3><p>{app.detail}</p><button>Open workspace <ChevronRight/></button></article>)}</div><div className="common-backend"><Boxes/><div><b>One governed backend</b><p>Every application reads the same project state, model versions, evidence graph and human approvals.</p></div></div></div> }

function SectionHead({tag,title,text}) { return <div className="platform-section-head"><p className="section-tag">{tag}</p><h2>{title}</h2><p>{text}</p></div> }
function Status({value}) { return <span className={`status-label ${value}`}>{value==="live"?<Check size={11}/>:value==="data-gap"?<AlertTriangle size={11}/>:<CircleDot size={11}/>} {value}</span> }
function Interval({label,value,low,high,limit,width,offset}) { return <div className="interval-row"><span><b>{label}</b><strong>{value}</strong></span><div className="interval-track"><i style={{width,left:offset}}/><em/></div><span><small>90% PI {low}–{high}</small><small>Spec {limit}</small></span></div> }
