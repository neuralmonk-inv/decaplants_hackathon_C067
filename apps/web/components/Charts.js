"use client";

import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, XAxis, YAxis } from "recharts";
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
