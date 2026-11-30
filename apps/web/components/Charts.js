"use client";

import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, Scatter, ScatterChart, XAxis, YAxis } from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart";

const temperatureConfig = {
  T: { label: "Reactor", color: "var(--copper)" },
  Tj: { label: "Jacket", color: "var(--green)" },
};

export function PilotChart({ run, setpoint, points }) {
  if (!points?.length) return null;
  return (
    <Card className="rounded-md shadow-none">
      <CardHeader>
        <CardTitle className="font-serif text-xl">{run}</CardTitle>
        <CardDescription>setpoint {setpoint} °C</CardDescription>
      </CardHeader>
      <CardContent>
        <ChartContainer config={temperatureConfig} className="aspect-[5/3] w-full" style={{ height: 220 }}>
          <LineChart data={points} margin={{ left: 4, right: 8, top: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis
              dataKey="t"
              tickLine={false}
              axisLine={false}
              minTickGap={28}
              tickFormatter={(value) => `${Number(value).toFixed(1)} h`}
            />
            <YAxis domain={[20, 100]} width={40} tickLine={false} axisLine={false} unit="°" />
            <ReferenceLine y={Number(setpoint)} stroke="var(--copper)" strokeDasharray="4 4" />
            <ChartTooltip content={<ChartTooltipContent />} />
            <ChartLegend content={<ChartLegendContent />} />
            <Line dataKey="T" type="monotone" stroke="var(--color-T)" strokeWidth={2} dot={false} />
            <Line dataKey="Tj" type="monotone" stroke="var(--color-Tj)" strokeWidth={2} dot={false} />
          </LineChart>
        </ChartContainer>
      </CardContent>
    </Card>
  );
}

const heatConfig = {
  dose: { label: "Dose heat kW", color: "var(--copper)" },
  cool: { label: "Cooling kW", color: "var(--green)" },
  margin: { label: "Margin kW", color: "var(--ink)" },
};

export function HeatChart({ rows }) {
  const data = rows.map((row) => ({
    scale: String(row[0]).replace(/^(Lab|Pilot|Plant)\s/, ""),
    dose: Number(row[1]),
    cool: Number(row[2]),
    margin: Number(row[3]),
  }));
  return (
    <ChartContainer config={heatConfig} className="mb-4 aspect-[2.4/1] w-full" style={{ height: 240 }}>
      <BarChart data={data} margin={{ left: 4, right: 8, top: 8 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="scale" tickLine={false} axisLine={false} />
        <YAxis tickLine={false} axisLine={false} width={56} tickFormatter={(value) => `${value} kW`} />
        <ChartTooltip content={<ChartTooltipContent />} />
        <ChartLegend content={<ChartLegendContent />} />
        <Bar dataKey="dose" fill="var(--color-dose)" radius={2} />
        <Bar dataKey="cool" fill="var(--color-cool)" radius={2} />
        <Bar dataKey="margin" fill="var(--color-margin)" radius={2} />
      </BarChart>
    </ChartContainer>
  );
}

const costConfig = {
  euros: { label: "€ per kg P", color: "var(--green)" },
};

export function CostChart({ rows }) {
  const data = rows
    .filter((row) => String(row[0]).toLowerCase() !== "total")
    .map((row) => ({
      piece: row[0],
      euros: Number(String(row[1]).replace(/[€,\s]/g, "")),
    }));
  return (
    <ChartContainer config={costConfig} className="mb-4 aspect-[2.4/1] w-full" style={{ height: 260 }}>
      <BarChart data={data} layout="vertical" margin={{ left: 8, right: 12, top: 8 }}>
        <CartesianGrid horizontal={false} />
        <XAxis type="number" tickLine={false} axisLine={false} unit=" €" />
        <YAxis type="category" dataKey="piece" tickLine={false} axisLine={false} width={72} />
        <ChartTooltip content={<ChartTooltipContent />} />
        <Bar dataKey="euros" fill="var(--color-euros)" radius={2} />
      </BarChart>
    </ChartContainer>
  );
}

const parityConfig = {
  model: { label: "Model", color: "var(--copper)" },
  identity: { label: "Measured = model", color: "var(--ink-muted)" },
};

function axisDomain(values, allowNegative) {
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const span = hi - lo || 1;
  const step = span > 40 ? 10 : span > 8 ? 2 : span > 1 ? 0.2 : 0.05;
  let start = Math.floor((lo - span * 0.08) / step) * step;
  let end = Math.ceil((hi + span * 0.08) / step) * step;
  if (!allowNegative) start = Math.max(0, start);
  if (end <= start) end = start + step;
  const digits = step < 0.1 ? 2 : step < 1 ? 1 : 0;
  return { domain: [Number(start.toFixed(4)), Number(end.toFixed(4))], digits };
}

function Parity({ title, points, xKey, yKey, unit }) {
  const values = points.flatMap((point) => [Number(point[xKey]), Number(point[yKey])]).filter(Number.isFinite);
  if (!values.length) return null;
  const { domain, digits } = axisDomain(values, xKey !== "imp_obs");
  const tick = (value) => `${Number(value).toFixed(digits)}${unit}`;
  const data = points.map((point) => ({
    measured: Number(point[xKey]),
    model: Number(point[yKey]),
  }));
  const identity = [
    { measured: domain[0], identity: domain[0] },
    { measured: domain[1], identity: domain[1] },
  ];
  return (
    <Card className="rounded-md shadow-none">
      <CardHeader>
        <CardTitle className="font-serif text-xl">{title}</CardTitle>
        <CardDescription>Measured on the x-axis, model on the y-axis</CardDescription>
      </CardHeader>
      <CardContent>
        <ChartContainer config={parityConfig} className="aspect-[5/3] w-full" style={{ height: 240 }}>
          <ScatterChart margin={{ left: 4, right: 8, top: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="measured" type="number" domain={domain} tickLine={false} axisLine={false} tickFormatter={tick} />
            <YAxis dataKey="model" type="number" domain={domain} width={56} tickLine={false} axisLine={false} tickFormatter={tick} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <Scatter
              data={identity.map((point) => ({ measured: point.measured, model: point.identity }))}
              line={{ stroke: "var(--ink-muted)", strokeDasharray: "4 4" }}
              shape={() => null}
              legendType="none"
            />
            <Scatter data={data} fill="var(--copper)" />
          </ScatterChart>
        </ChartContainer>
      </CardContent>
    </Card>
  );
}

export function FitChart({ points }) {
  if (!points?.length) return null;
  return (
    <div className="mb-4 grid gap-3 md:grid-cols-2">
      <Parity title="Yield" points={points} xKey="yield_obs" yKey="yield_hat" unit="%" />
      <Parity title="Impurity I" points={points} xKey="imp_obs" yKey="imp_hat" unit="%" />
    </div>
  );
}
