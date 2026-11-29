"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const PROMPTS = [
  "Why did PB-02 miss the impurity spec?",
  "What recipe is signed for R-401?",
  "What happened to the duplicate L-017?",
];

const LAYERS = [
  ["", "All layers"],
  ["bronze", "Bronze"],
  ["silver", "Silver"],
  ["gold", "Gold"],
  ["decision", "Decision"],
  ["reference", "Reference"],
];

export default function Ask() {
  const [question, setQuestion] = useState(PROMPTS[0]);
  const [layer, setLayer] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function submit(event, nextQuestion) {
    event?.preventDefault();
    const asked = (nextQuestion ?? question).trim();
    if (!asked || pending) return;
    setQuestion(asked);
    setPending(true);
    setError("");
    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ question: asked, layer: layer || null }),
      });
      const payload = await response.json();
      if (!response.ok) {
        setResult(null);
        setError(payload.detail || "The index did not answer.");
        return;
      }
      setResult(payload);
    } catch (err) {
      setResult(null);
      setError("The index is not reachable.");
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="my-8">
      <Card className="rounded-md shadow-none">
        <CardHeader>
          <CardDescription className="tracking-[0.12em] uppercase">Qdrant</CardDescription>
          <CardTitle className="font-serif text-3xl">Ask the plant file</CardTitle>
          <CardAction>
            <a
              href="http://127.0.0.1:6006"
              target="_blank"
              rel="noreferrer"
              className="text-sm text-[var(--copper)] underline underline-offset-4"
            >
              Traces in Phoenix
            </a>
          </CardAction>
          <CardDescription>
            Hybrid search, BGE-small plus BM25, fused in a local Qdrant collection. The sentences below are taken from the passages it retrieved. Phoenix keeps the embedding, the passages, and this answer. No language model writes it.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={(event) => submit(event)} className="grid gap-3">
            <label className="grid gap-1 text-sm">
              Question
              <input
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                className="rounded-md border border-border bg-background px-3 py-2 text-base"
              />
            </label>
            <div className="flex flex-wrap items-center gap-2">
              <label className="text-sm">
                Layer
                <select
                  value={layer}
                  onChange={(event) => setLayer(event.target.value)}
                  className="ml-2 rounded-md border border-border bg-background px-2 py-1"
                >
                  {LAYERS.map(([value, label]) => (
                    <option key={value || "all"} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <Button type="submit" disabled={pending}>
                {pending ? "Searching" : "Search"}
              </Button>
            </div>
          </form>
          <div className="mt-3 flex flex-wrap gap-2">
            {PROMPTS.map((prompt) => (
              <Button key={prompt} type="button" variant="outline" size="sm" onClick={(event) => submit(event, prompt)}>
                {prompt}
              </Button>
            ))}
          </div>
          {error && <p className="mt-4 text-sm text-destructive">{error}</p>}
          {result && (
            <div className="mt-5 grid gap-3">
              <p className="text-[17px] leading-relaxed">{result.answer}</p>
              <p className="text-xs tracking-[0.06em] uppercase text-muted-foreground">
                {result.chunks} passages · {result.model} · {result.sparse}
                {result.trace_id ? ` · trace ${result.trace_id.slice(0, 8)}` : ""}
              </p>
              {result.citations?.map((item, index) => (
                <Card key={`${item.source}-${item.title}-${index}`} className="rounded-md py-3 shadow-none">
                  <CardHeader className="px-4">
                    <CardTitle className="flex flex-wrap items-center gap-2 text-base">
                      <span className="text-[var(--copper)]">{index + 1}</span>
                      {item.title}
                      <Badge variant="secondary">{item.layer}</Badge>
                    </CardTitle>
                    <CardDescription>{item.source}</CardDescription>
                  </CardHeader>
                  <CardContent className="px-4 text-sm leading-relaxed">{item.text}</CardContent>
                </Card>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </section>
  );
}
