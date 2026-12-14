import { useMemo } from "react";
import { DATA, fmt, get } from "@/shared/lib/data";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card";
import { Chart, PALETTE } from "./Chart";

const series = (id: number) => DATA.series.filter((s) => s.id === id).sort((a, b) => a.y - b.y);

function LineCard({ id, title, desc }: { id: number; title: string; desc: string }) {
  const pts = series(id);
  const option = useMemo(() => ({
    xAxis: { type: "category", data: pts.map((p) => p.y), boundaryGap: false },
    yAxis: { type: "value" },
    series: [{ type: "line", smooth: true, symbolSize: 7, data: pts.map((p) => p.v), name: title,
      lineStyle: { width: 3, color: PALETTE.teal }, itemStyle: { color: PALETTE.teal },
      areaStyle: { color: { type: "linear", x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: "rgba(20,184,166,.35)" }, { offset: 1, color: "rgba(20,184,166,0)" }] } } }],
    legend: { show: false },
  }), [pts, title]);
  return (
    <Card>
      <CardHeader><CardTitle>{title}</CardTitle><CardDescription>{desc}</CardDescription></CardHeader>
      <CardContent><Chart option={option} label={title} /></CardContent>
    </Card>
  );
}

function BarsCard({ ind, title }: { ind: "rooms" | "beds"; title: string }) {
  const yrs = [2021, 2022, 2023, 2024, 2025];
  const option = useMemo(() => ({
    xAxis: { type: "category", data: yrs },
    yAxis: { type: "value" },
    tooltip: { trigger: "axis", valueFormatter: (v: number) => fmt(v) },
    series: [
      { name: "Mehmonxona turidagi", type: "bar", barMaxWidth: 22, itemStyle: { color: PALETTE.teal, borderRadius: [6, 6, 0, 0] }, data: yrs.map((y) => get("region", y, ind, "hotel_similar")?.v ?? null) },
      { name: "Ixtisoslashgan", type: "bar", barMaxWidth: 22, itemStyle: { color: PALETTE.amber, borderRadius: [6, 6, 0, 0] }, data: yrs.map((y) => get("region", y, ind, "specialized")?.v ?? null) },
    ],
  }), [ind]);
  return (
    <Card>
      <CardHeader><CardTitle>{title}</CardTitle><CardDescription>namstat · bo'sh ustun — ma'lumot yo'q</CardDescription></CardHeader>
      <CardContent><Chart option={option} label={title} /></CardContent>
    </Card>
  );
}

export function Dynamics() {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <LineCard id={864} title="Mehmonxona turidagi vositalar" desc="SIAT, viloyat, 2010–2025" />
      <LineCard id={3962} title="Ixtisoslashgan vositalar" desc="Sanatoriy, dam olish maskanlari · SIAT" />
      <BarsCard ind="rooms" title="Xonalar soni" />
      <BarsCard ind="beds" title="O'rinlar soni" />
    </div>
  );
}
