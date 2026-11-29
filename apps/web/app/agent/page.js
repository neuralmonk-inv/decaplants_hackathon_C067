import Ask from "../../components/Ask";
import Blocks from "../../components/Blocks";
import { load } from "../../lib/api";

export default async function AgentPage() {
  const page = await load("/agent");
  return (
    <article>
      <p className="kicker">{page.kicker}</p>
      <h1>{page.title}</h1>
      <p className="lead">{page.lead}</p>
      {page.account ? <Account account={page.account} /> : null}
      <Ask />
      <Blocks blocks={page.blocks} />
    </article>
  );
}

function Account({ account }) {
  if (!account.connected) {
    return <p className="note">{account.note}</p>;
  }
  return (
    <section className="my-8 border border-[var(--line)] bg-[var(--paper)] px-5 py-4">
      <p className="kicker">Experiment API · {account.candidate_id}</p>
      <div className="grid gap-4 sm:grid-cols-3">
        <Figure label="Lab budget" value={`${account.lab.used}/${account.lab.total}`} detail={`${account.lab.remaining} left`} />
        <Figure label="Pilot budget" value={`${account.pilot.used}/${account.pilot.total}`} detail={`${account.pilot.remaining} left`} />
        <Figure label="Window closes" value={account.window_close} />
      </div>
      <p className="m-0 mt-4 max-w-[62ch] text-sm leading-relaxed text-[var(--ink-muted)]">{account.note}</p>
    </section>
  );
}

function Figure({ label, value, detail }) {
  return (
    <div>
      <p className="m-0 text-[11px] tracking-[0.14em] uppercase text-[var(--ink-muted)]">{label}</p>
      <p className="m-0 font-serif text-2xl tracking-tight md:text-3xl">{value}</p>
      {detail ? <p className="m-0 text-sm text-[var(--ink-muted)]">{detail}</p> : null}
    </div>
  );
}
