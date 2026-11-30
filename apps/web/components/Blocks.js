import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CostChart, FitChart, HeatChart, PilotChart } from "@/components/Charts";

function statusBadge(cell) {
  if (cell === "Pass" || cell === "Fit") return <Badge>{cell}</Badge>;
  if (cell === "Fail" || cell === "Out" || cell === "Bronze only") {
    return <Badge variant="destructive">{cell}</Badge>;
  }
  if (cell === "done") return <Badge>{cell}</Badge>;
  if (cell === "running") return <Badge variant="outline">{cell}</Badge>;
  return cell;
}

function DataTable({ columns, rows }) {
  return (
    <Card className="rounded-md py-0 shadow-none">
      <Table>
        <TableHeader>
          <TableRow>
            {columns.map((col) => (
              <TableHead key={col}>{col}</TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row, i) => (
            <TableRow key={i}>
              {row.map((cell, j) => (
                <TableCell key={j} className={j === 0 ? "font-medium whitespace-normal" : "whitespace-normal"}>
                  {statusBadge(cell)}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Card>
  );
}

function Budget({ rows }) {
  return (
    <div className="grid gap-3 md:grid-cols-2">
      {rows.map((row) => (
        <Card key={row[1]} className="rounded-md shadow-none">
          <CardHeader>
            <CardTitle className="flex flex-wrap items-center gap-2 font-serif text-xl">
              <Badge variant={row[0] === "pilot" ? "outline" : "secondary"}>{row[0]}</Badge>
              {row[1]}
              <Badge variant={row[3] === "running" ? "outline" : "default"} className="ml-auto">
                {row[3]}
              </Badge>
            </CardTitle>
            <CardDescription className="font-mono text-xs">{row[2]}</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">{row[5]}</p>
            {row[4] !== "—" && <p className="mt-2 text-sm">Result {row[4]}</p>}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

function toneClass(tone) {
  if (tone === "bad") return "border-t-destructive";
  if (tone === "warn") return "border-t-[var(--blue)]";
  return "border-t-primary";
}

function slug(value) {
  return String(value || "")
    .toLowerCase()
    .replace(/&/g, " and ")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

export default function Blocks({ blocks }) {
  return blocks.map((block, index) => {
    if (block.type === "prose") {
      return (
        <section key={index} id={slug(block.heading)} className="my-10">
          <h2 className="mb-3 border-b border-border pb-2">{block.heading}</h2>
          {block.paragraphs.map((paragraph) => (
            <p key={paragraph.slice(0, 48)} className="mb-3 max-w-[68ch] text-[17px] leading-relaxed">
              {paragraph}
            </p>
          ))}
        </section>
      );
    }
    if (block.type === "table") {
      const heading = block.heading || "";
      const budget = heading.toLowerCase().includes("budget");
      const heat = heading.toLowerCase().includes("three reactors");
      const cost = heading.includes("€/kg");
      return (
        <section key={index} id={slug(heading)} className="my-10">
          <h2 className="mb-3 border-b border-border pb-2">{heading}</h2>
          {heat && <HeatChart rows={block.rows} />}
          {cost && <CostChart rows={block.rows} />}
          {block.points?.length ? <FitChart points={block.points} /> : null}
          {budget ? <Budget rows={block.rows} /> : <DataTable columns={block.columns} rows={block.rows} />}
          {block.note && <p className="note">{block.note}</p>}
        </section>
      );
    }
    if (block.type === "layers") {
      return (
        <section key={index} className="my-10 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {block.layers.map((layer) => (
            <Card key={layer.name} className="rounded-md border-t-2 border-t-primary shadow-none">
              <CardHeader>
                <CardDescription className="tracking-[0.12em] uppercase">{layer.count}</CardDescription>
                <CardTitle className="font-serif text-2xl">{layer.name}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">{layer.text}</p>
              </CardContent>
            </Card>
          ))}
        </section>
      );
    }
    if (block.type === "regression") {
      return (
        <section key={index} id={slug(block.heading)} className="my-10">
          <h2 className="mb-3 border-b border-border pb-2">{block.heading}</h2>
          {block.intro && <p className="mb-4 max-w-[68ch]">{block.intro}</p>}
          {block.equations?.map((equation) => (
            <p key={equation} className="fit-equation">{equation}</p>
          ))}
          <div className="mb-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {(block.stats || []).map((item) => (
              <Card key={item.label} className="rounded-md border-t-2 border-t-primary py-3 shadow-none">
                <CardHeader className="px-4">
                  <CardDescription className="tracking-[0.08em] uppercase">{item.label}</CardDescription>
                  <CardTitle className="font-serif text-3xl">{item.value}</CardTitle>
                </CardHeader>
              </Card>
            ))}
          </div>
          <FitChart points={block.points} />
          <DataTable columns={block.columns} rows={block.rows} />
          {block.note && <p className="note">{block.note}</p>}
        </section>
      );
    }
    if (block.type === "recipe") {
      return (
        <section key={index} className="my-8 grid gap-3">
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
            {block.recipe.map((item) => (
              <Card key={item.label} className="rounded-md border-t-2 border-t-primary py-3 shadow-none">
                <CardHeader className="px-4">
                  <CardDescription className="tracking-[0.08em] uppercase">{item.label}</CardDescription>
                  <CardTitle className="font-serif text-3xl">{item.value}</CardTitle>
                </CardHeader>
              </Card>
            ))}
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
            {block.outcomes.map((item) => (
              <Card key={item.label} className="rounded-md border-t-2 border-t-[var(--copper)] py-3 shadow-none">
                <CardHeader className="px-4">
                  <CardDescription className="tracking-[0.08em] uppercase">{item.label}</CardDescription>
                  <CardTitle className="font-serif text-3xl">{item.value}</CardTitle>
                  <CardDescription>{item.range}</CardDescription>
                </CardHeader>
              </Card>
            ))}
          </div>
        </section>
      );
    }
    if (block.type === "gates" || block.type === "panels") {
      const items = block.items || [];
      return (
        <section key={index} id={slug(block.heading)} className="my-10">
          <h2 className="mb-3 border-b border-border pb-2">{block.heading}</h2>
          {block.intro && <p className="mb-4 max-w-[68ch]">{block.intro}</p>}
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {items.map((item) => (
              <Card key={item.label || item.title} className={`rounded-md border-t-2 shadow-none ${toneClass(item.tone)}`}>
                <CardHeader>
                  <CardDescription className="tracking-[0.08em] uppercase">{item.kicker || item.label}</CardDescription>
                  <CardTitle className="font-serif text-2xl leading-tight">{item.value || item.title}</CardTitle>
                  {item.limit && <CardDescription>{item.limit}</CardDescription>}
                </CardHeader>
                {(item.text || item.state || typeof item.fill === "number") && (
                  <CardContent>
                    {item.text && <p className="text-sm leading-relaxed">{item.text}</p>}
                    {item.state && (
                      <Badge variant={item.state === "Pass" ? "default" : "destructive"} className="mt-3">
                        {item.state}
                      </Badge>
                    )}
                    {typeof item.fill === "number" && (
                      <div className="mt-3 h-1 bg-border" aria-hidden="true">
                        <i
                          className="block h-full bg-primary"
                          style={{ width: `${Math.max(4, Math.min(100, item.fill))}%` }}
                        />
                      </div>
                    )}
                  </CardContent>
                )}
              </Card>
            ))}
          </div>
          {block.note && <p className="note">{block.note}</p>}
        </section>
      );
    }
    if (block.type === "drawing") {
      return (
        <section key={index} id={slug(block.heading)} className="my-10">
          <h2 className="mb-3 border-b border-border pb-2">{block.heading}</h2>
          <iframe
            title={block.heading}
            src="/workflow/drawing"
            className="h-[920px] w-full border border-[var(--line)] bg-[var(--paper)]"
          />
          {block.note && <p className="note">{block.note}</p>}
        </section>
      );
    }
    if (block.type === "trace") {
      const steps = block.steps || [];
      return (
        <section key={index} id={slug(block.heading)} className="my-10">
          <h2 className="mb-3 border-b border-border pb-2">{block.heading}</h2>
          <ol className="grid gap-3">
            {steps.map((step, i) => (
              <li key={step.name}>
                <Card className="rounded-md shadow-none">
                  <CardHeader>
                    <CardTitle className="flex items-baseline gap-3 font-serif text-2xl">
                      <span className="text-[var(--copper)]">{String(i + 1).padStart(2, "0")}</span>
                      {step.name}
                    </CardTitle>
                    <CardDescription className="text-sm text-foreground">{step.decision}</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm text-muted-foreground">{step.detail}</p>
                  </CardContent>
                </Card>
              </li>
            ))}
          </ol>
          {block.note && <p className="note">{block.note}</p>}
        </section>
      );
    }
    if (block.type === "pilots") {
      return (
        <section key={index} id={slug(block.heading)} className="my-10">
          <h2 className="mb-3 border-b border-border pb-2">{block.heading}</h2>
          <div className="mb-3 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {block.series.map((series) => (
              <PilotChart key={series.run_id} run={series.run_id} setpoint={series.setpoint} points={series.points} />
            ))}
          </div>
          <DataTable columns={block.columns} rows={block.rows} />
          {block.note && <p className="note">{block.note}</p>}
        </section>
      );
    }
    return null;
  });
}
