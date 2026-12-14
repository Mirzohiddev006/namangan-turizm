import { useMemo, useState } from "react";
import { Link } from "react-router";
import { UNITS, YEARS, fmt, get, ratio, shortName } from "@/shared/lib/data";
import { Num } from "@/shared/ui/source-num";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/ui/card";
import { PageHead } from "@/shared/ui/section";
import { Tabs, TabsList, TabsTrigger } from "@/shared/ui/tabs";
import { Chart, PALETTE } from "@/widgets/charts/Chart";

export default function Rooms() {
  const [year, setYear] = useState(2025);
  const rows = useMemo(() => UNITS.map((u) => ({
    u, a: get(u.slug, year, "accommodation_count"), r: get(u.slug, year, "rooms"), b: get(u.slug, year, "beds"), g: get(u.slug, year, "guests_total"),
  })).sort((x, y) => (y.b?.v ?? -1) - (x.b?.v ?? -1)), [year]);

  const option = useMemo(() => {
    const list = rows.filter((r) => r.b?.v != null || r.r?.v != null);
    return {
      grid: { left: 8, right: 24, top: 36, bottom: 8, containLabel: true },
      xAxis: { type: "value" }, yAxis: { type: "category", inverse: true, data: list.map((r) => shortName(r.u)), axisTick: { show: false } },
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: (v: number) => fmt(v) },
      series: [
        { name: "O'rinlar", type: "bar", barMaxWidth: 16, itemStyle: { color: PALETTE.teal, borderRadius: [0, 6, 6, 0] }, data: list.map((r) => r.b?.v ?? null) },
        { name: "Xonalar", type: "bar", barMaxWidth: 16, itemStyle: { color: PALETTE.amber, borderRadius: [0, 6, 6, 0] }, data: list.map((r) => r.r?.v ?? null) },
      ],
    };
  }, [rows]);

  const tot = { a: get("region", year, "accommodation_count"), r: get("region", year, "rooms"), b: get("region", year, "beds"), g: get("region", year, "guests_total") };
  const cell = (n: number | null) => (n == null ? <span className="text-mute">—</span> : <span className="num">{n % 1 ? n.toFixed(1) : fmt(n)}</span>);

  return (
    <>
      <PageHead title="Xonalar fondi" sub="Xonalar va o'rinlar tumanlar bo'yicha. Nisbatlar manba raqamlaridan hisoblangan.">
        <Tabs value={String(year)} onValueChange={(v) => setYear(+v)}><TabsList>{YEARS.map((y) => <TabsTrigger key={y} value={String(y)}>{y}</TabsTrigger>)}</TabsList></Tabs>
      </PageHead>
      <div className="mx-auto grid max-w-7xl gap-4 px-5 py-8 lg:grid-cols-[1fr_1.15fr]">
        <Card>
          <CardHeader><CardTitle>O'rinlar va xonalar</CardTitle><CardDescription>Ma'lumoti bor hududlar, {year}</CardDescription></CardHeader>
          <CardContent><Chart option={option} label="O'rinlar va xonalar tumanlar bo'yicha" height={460} /></CardContent>
        </Card>
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-sm">
            <thead><tr className="border-b border-line text-right text-mute">
              <th className="p-3 text-left font-semibold">Hudud</th><th className="p-3 font-semibold">Vositalar</th><th className="p-3 font-semibold">Xonalar</th><th className="p-3 font-semibold">O'rinlar</th><th className="p-3 font-semibold">O'rin/xona</th><th className="p-3 font-semibold">Mehmon/o'rin</th>
            </tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.u.slug} className="border-b border-line text-right">
                  <td className="p-3 text-left font-medium"><Link className="hover:text-brand" to={`/tumanlar/${r.u.slug}`}>{shortName(r.u)}</Link></td>
                  <td className="p-3"><Num rec={r.a} /></td><td className="p-3"><Num rec={r.r} /></td><td className="p-3"><Num rec={r.b} /></td>
                  <td className="p-3">{cell(ratio(r.b, r.r))}</td><td className="p-3">{cell(ratio(r.g, r.b) != null ? Math.round(ratio(r.g, r.b)!) : null)}</td>
                </tr>
              ))}
              <tr className="bg-surface-2 text-right font-bold">
                <td className="p-3 text-left">Viloyat jami</td><td className="p-3"><Num rec={tot.a} /></td><td className="p-3"><Num rec={tot.r} /></td><td className="p-3"><Num rec={tot.b} /></td>
                <td className="p-3">{cell(ratio(tot.b, tot.r))}</td><td className="p-3">{cell(ratio(tot.g, tot.b) != null ? Math.round(ratio(tot.g, tot.b)!) : null)}</td>
              </tr>
            </tbody>
          </table>
        </Card>
      </div>
    </>
  );
}
