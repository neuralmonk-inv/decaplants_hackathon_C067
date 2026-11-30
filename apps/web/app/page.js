import Link from "next/link";
import { ArrowUpRight, CheckCircle2, Circle } from "lucide-react";
import { load } from "../lib/api";

export default async function HomePage() {
  const [home, overview] = await Promise.all([load("/home"), load("/overview")]);
  const chemistry = overview.blocks.find((block) => block.heading === "The chemistry that is already fixed");
  const limits = overview.blocks.find((block) => block.heading === "Limits, and why they exist");
  const pilotDone = (home.path || []).some((step) => step.text.includes("50 L batch"));
  const heat = home.reactor;
  const held = heat?.feeds?.[0];
  const checks = [
    {
      name: "Data preparation",
      state: "done",
      detail: `${home.cards[0].stat} rows in the file. ${home.cards[1].stat} are clean enough to fit. The rest stay in the record.`,
    },
    {
      name: "Chemistry model",
      state: "done",
      detail: "Yield and impurity I are fit on the 1 L sheet. The interval is what a bad day looks like.",
    },
    {
      name: "Thermal model",
      state: heat ? "done" : "gap",
      detail: heat
        ? `R-401 at ${heat.setpoint} °C. ${held.note} Cooling margin ${held.margin_kW} kW.`
        : "The jacket balance is not on the file yet.",
    },
    {
      name: "Pilot evidence",
      state: pilotDone ? "done" : "gap",
      detail: pilotDone
        ? "Both 50 L batches are back. The recipe charge held the jacket."
        : "The 50 L confirmation is not in the log yet.",
    },
    {
      name: "Plant validation",
      state: "gap",
      detail: "R-401 has not been run. The signed recipe is a recommendation. Nothing here sends a setpoint.",
    },
  ];
  const facts = [
    ["Target scale", "500 L"],
    ["Rows in the file", home.cards[0].stat],
    ["Estimated cost", `${home.cards[2].stat}/kg`],
    ["Experiment budget", home.cards[3].stat],
  ];

  return (
    <div className="desk">
      <p className="crumb">Projects / DP-7 / Overview</p>
      <div className="desk-title">
        <h1>Process scale-up</h1>
        <p>Lab → Pilot → R-401</p>
      </div>

      <section className="story-invite">
        <div>
          <p className="kicker">The story</p>
          <h2>How this platform reads the step</h2>
          <p>
            Ten screens, one argument. The file people wrote, the heat R-401 can remove,
            the runs the budget was allowed to buy, and the recipe a person can sign.
          </p>
        </div>
        <Link href="/story">Read it through <ArrowUpRight size={15} /></Link>
      </section>

      <ol className="scale-line">
        <li className="done"><b>1 L</b><span>Lab</span><em>In the file</em></li>
        <li className={pilotDone ? "done" : "gap"}><b>50 L</b><span>Pilot</span><em>{pilotDone ? "Both batches back" : "Waiting"}</em></li>
        <li className="gap"><b>500 L</b><span>R-401</span><em>Not run</em></li>
      </ol>

      <section className="desk-block">
        <h2>What we have today</h2>
        <div className="today-grid">
          {facts.map(([label, value]) => (
            <div key={label}><span>{label}</span><strong>{value}</strong></div>
          ))}
        </div>
        <ul className="today-checks">
          {checks.map((item) => (
            <li key={item.name} className={item.state}>
              {item.state === "done" ? <CheckCircle2 size={16} /> : <Circle size={16} />}
              <div>
                <b>{item.name}</b>
                <em>{item.state === "done" ? "Done" : "Not run"}</em>
                <p>{item.detail}</p>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <section className="desk-block">
        <h2>Problem</h2>
        {chemistry?.paragraphs?.map((paragraph) => <p key={paragraph.slice(0, 40)}>{paragraph}</p>)}
        <div className="limit-row">
          {(limits?.rows || []).map((row) => (
            <div key={row[0]}>
              <b>{row[0]}</b>
              <span>{row[1]}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="desk-block">
        <h2>Solution</h2>
        <p className="desk-note">One path. Each step writes a file a person can open. The last step does not run the plant.</p>
        <ol className="solution-flow">
          {(home.path || []).map((step, index) => (
            <li key={step.index}>
              <span>{String(index + 1).padStart(2, "0")}</span>
              <div>
                <b>{step.title}</b>
                <p>{step.text}</p>
                <Link href={step.href}>{step.link}</Link>
              </div>
            </li>
          ))}
        </ol>
      </section>

    </div>
  );
}
