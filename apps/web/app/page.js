import Link from "next/link";
import Reactor from "../components/Reactor";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { load } from "../lib/api";

export default async function HomePage() {
  const home = await load("/home");
  return (
    <div className="hero">
      <p className="kicker">{home.kicker}</p>
      <h1>{home.title}</h1>
      <p className="lead">{home.lead}</p>
      <ol className="my-10 border-y border-[var(--line)]">
        {(home.path || []).map((step) => (
          <li key={step.index} className="grid gap-2 border-b border-[var(--line)] py-5 last:border-b-0 md:grid-cols-[4.5rem_1fr_auto] md:items-baseline md:gap-6">
            <p className="m-0 font-serif text-3xl text-[var(--copper)]">{step.index}</p>
            <div>
              <p className="m-0 font-serif text-2xl tracking-tight">{step.title}</p>
              <p className="m-0 mt-1 max-w-[62ch] text-[15px] leading-relaxed text-[var(--ink-muted)]">{step.text}</p>
            </div>
            <Link href={step.href} className="text-[13px] tracking-[0.12em] uppercase text-[var(--copper)]">
              {step.link}
            </Link>
          </li>
        ))}
      </ol>
      {home.reactor ? <Reactor reactor={home.reactor} /> : null}
      <div className="mt-8 grid gap-3 md:grid-cols-2">
        {home.cards.map((card) => (
          <Link key={card.href} href={card.href} className="block">
            <Card className="h-full rounded-md border-t-2 border-t-primary shadow-none transition-colors hover:bg-muted">
              <CardHeader>
                <CardDescription className="tracking-[0.14em] uppercase">{card.index}</CardDescription>
                <CardTitle className="font-serif text-3xl">{card.title}</CardTitle>
                <CardDescription className="text-sm leading-relaxed text-muted-foreground">{card.text}</CardDescription>
              </CardHeader>
              <CardContent className="mt-auto">
                <p className="font-serif text-5xl tracking-tight">{card.stat}</p>
                <p className="mt-1 text-xs tracking-[0.08em] uppercase text-muted-foreground">{card.stat_label}</p>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
