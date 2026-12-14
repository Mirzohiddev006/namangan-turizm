import { useState } from "react";
import { Select, SelectItem } from "@heroui/select";
import { METRICS, UN, UNITS, YEARS, fmt, get, placesOf, shortName, type Stat } from "@/shared/lib/data";
import { Num } from "@/shared/ui/source-num";
import { Card } from "@/shared/ui/card";
import { PageHead } from "@/shared/ui/section";
import { Tabs, TabsList, TabsTrigger } from "@/shared/ui/tabs";

type Row = { label: string; f: (slug: string) => { v: number | null; rec?: Stat | null } };

export default function Compare() {
  const [a, setA] = useState("namangan-shahri");
  const [b, setB] = useState("chortoq");
  const [year, setYear] = useState(2025);
  const rows: Row[] = [
    { label: "Aholi", f: (s) => ({ v: UN[s].pop }) },
    { label: "Maydon, km²", f: (s) => ({ v: UN[s].area }) },
    { label: "Zichlik, kishi/km²", f: (s) => ({ v: UN[s].pop && UN[s].area ? Math.round(UN[s].pop! / UN[s].area!) : null }) },
    ...METRICS.map((m) => ({ label: m.l, f: (s: string) => { const rec = get(s, year, m.k, m.c); return { v: rec?.v ?? null, rec }; } })),
    { label: "Obidalar va joylar", f: (s) => ({ v: placesOf(s).length }) },
  ];
  const sel = (val: string, set: (v: string) => void, label: string) => (
    <Select aria-label={label} variant="bordered" className="w-56" disallowEmptySelection selectedKeys={[val]} onSelectionChange={(k) => { const v = [...k][0]; if (v) set(String(v)); }}>
      {UNITS.map((u) => <SelectItem key={u.slug}>{shortName(u)}</SelectItem>)}
    </Select>
  );
  const cell = (r: Row, slug: string, max: number, color: string) => {
    const x = r.f(slug);
    return (
      <div className="flex flex-col gap-1.5">
        <span className="text-lg font-semibold">{x.rec !== undefined ? <Num rec={x.rec ?? null} /> : x.v == null ? <span className="text-sm italic text-mute">Ma'lumot yo'q</span> : <span className="num">{fmt(x.v)}</span>}</span>
        <span className="h-2 rounded-full bg-surface-2"><span className={`block h-full rounded-full ${color}`} style={{ width: x.v && max ? `${Math.max(3, (x.v / max) * 100)}%` : 0 }} /></span>
      </div>
    );
  };
  return (
    <>
      <PageHead title="Ikki hududni taqqoslash">
        <div className="flex flex-wrap items-center gap-3">
          {sel(a, setA, "Birinchi hudud")}<span className="text-mute">va</span>{sel(b, setB, "Ikkinchi hudud")}
          <Tabs value={String(year)} onValueChange={(v) => setYear(+v)}><TabsList>{YEARS.map((y) => <TabsTrigger key={y} value={String(y)}>{y}</TabsTrigger>)}</TabsList></Tabs>
        </div>
      </PageHead>
      <div className="mx-auto max-w-5xl px-5 py-8">
        <Card className="overflow-hidden">
          <div className="grid grid-cols-[1fr_1.2fr_1.2fr] border-b border-line bg-surface-2 px-5 py-3 text-sm font-semibold"><span className="text-mute">Ko'rsatkich</span><span className="text-brand">{shortName(UN[a])}</span><span className="text-accent2">{shortName(UN[b])}</span></div>
          {rows.map((r) => {
            const max = Math.max(r.f(a).v ?? 0, r.f(b).v ?? 0);
            return (
              <div key={r.label} className="grid grid-cols-[1fr_1.2fr_1.2fr] items-center gap-4 border-b border-line px-5 py-4 last:border-0">
                <span className="text-sm font-medium text-mute">{r.label}</span>{cell(r, a, max, "bg-brand")}{cell(r, b, max, "bg-accent2")}
              </div>
            );
          })}
        </Card>
      </div>
    </>
  );
}
