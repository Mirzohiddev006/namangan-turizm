import { useMemo, useState } from "react";
import { Link } from "react-router";
import { Table, TableBody, TableCell, TableColumn, TableHeader, TableRow } from "@heroui/table";
import { type SortDescriptor } from "@heroui/react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { METRICS, UNITS, YEARS, fmt, get, shortName, UNIT_TYPE } from "@/shared/lib/data";
import { toCSV, toPDF, toXLSX, type Cell } from "@/shared/lib/export";
import { Num } from "@/shared/ui/source-num";
import { Button } from "@/shared/ui/button";
import { PageHead } from "@/shared/ui/section";
import { Badge } from "@/shared/ui/badge";
import { Tabs, TabsList, TabsTrigger } from "@/shared/ui/tabs";

export default function Districts() {
  const [year, setYear] = useState(2025);
  const [sort, setSort] = useState<SortDescriptor>({ column: "accommodation_count", direction: "descending" });

  const rows = useMemo(() => {
    const list = UNITS.map((u) => ({ u, stats: METRICS.map((m) => get(u.slug, year, m.k, m.c)) }));
    const col = String(sort.column);
    const val = (r: (typeof list)[number]) => {
      if (col === "name") return r.u.name;
      if (col === "pop") return r.u.pop ?? -1;
      if (col === "area") return r.u.area ?? -1;
      const i = METRICS.findIndex((m) => m.k === col);
      return r.stats[i]?.v ?? -1;
    };
    list.sort((a, b) => {
      const x = val(a), z = val(b);
      const c = typeof x === "string" ? x.localeCompare(String(z), "uz") : (x as number) - (z as number);
      return sort.direction === "ascending" ? c : -c;
    });
    return list;
  }, [year, sort]);

  const headers = ["Hudud", "Aholi", "Maydon, km²", ...METRICS.map((m) => m.l)];
  const data = (): Cell[][] => rows.map((r) => [r.u.name, r.u.pop, r.u.area, ...r.stats.map((s) => (s ? (s.v ?? (s.raw === "-" ? "-" : null)) : null))]);
  const note = `Manba: namstat.uz, stat.uz (SIAT). Yil: ${year}. Bo'sh katak — ma'lumot yo'q; "-" — manbada qayd etilmagan.`;

  return (
    <>
      <PageHead title="Tumanlar" sub="14 hudud bo'yicha asosiy ko'rsatkichlar. Sarlavhani bossangiz, saralanadi; raqamni bossangiz, manbasi ochiladi.">
        <div className="flex flex-wrap items-center gap-3">
          <Tabs value={String(year)} onValueChange={(v) => setYear(+v)}>
            <TabsList>{YEARS.map((y) => <TabsTrigger key={y} value={String(y)}>{y}</TabsTrigger>)}</TabsList>
          </Tabs>
          <div className="ml-auto flex flex-wrap gap-2 no-print">
            <Button variant="outline" onClick={() => toCSV(headers, data(), `namangan-turizm-${year}.csv`, note)}><Download /> CSV</Button>
            <Button variant="outline" onClick={() => toXLSX(headers, data(), `namangan-turizm-${year}.xlsx`)}><FileSpreadsheet /> Excel</Button>
            <Button variant="outline" onClick={() => toPDF(`Namangan turizmi, ${year}`, headers, data().map((r) => r.map((c) => (typeof c === "number" ? fmt(c) : c))), `namangan-turizm-${year}.pdf`, note)}><FileText /> PDF</Button>
          </div>
        </div>
      </PageHead>
      <div className="mx-auto max-w-7xl px-5 py-8">
        <Table aria-label="Tumanlar jadvali" isStriped removeWrapper={false} sortDescriptor={sort} onSortChange={setSort}
          classNames={{ wrapper: "rounded-2xl border border-line bg-surface p-0 shadow-none", th: "bg-surface-2 text-mute", td: "py-3" }}>
          <TableHeader>
            {[
              <TableColumn key="name" allowsSorting>Hudud</TableColumn>,
              <TableColumn key="pop" allowsSorting align="end">Aholi</TableColumn>,
              <TableColumn key="area" allowsSorting align="end">Maydon, km²</TableColumn>,
              ...METRICS.map((m) => <TableColumn key={m.k} allowsSorting align="end">{m.short}</TableColumn>),
            ]}
          </TableHeader>
          <TableBody>
            {rows.map((r) => (
              <TableRow key={r.u.slug}>
                {[
                  <TableCell key="n"><Link className="font-semibold hover:text-brand" to={`/tumanlar/${r.u.slug}`}>{shortName(r.u)}</Link>{r.u.type !== "district" && <Badge variant="outline" className="ml-2">{UNIT_TYPE[r.u.type]}</Badge>}</TableCell>,
                  <TableCell key="p" className="num">{r.u.pop != null ? fmt(r.u.pop) : <span className="text-sm italic text-mute">Ma'lumot yo'q</span>}</TableCell>,
                  <TableCell key="a" className="num">{r.u.area != null ? fmt(r.u.area) : "—"}</TableCell>,
                  ...r.stats.map((s, i) => <TableCell key={METRICS[i].k}><Num rec={s} /></TableCell>),
                ]}
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <p className="mt-3 text-xs text-mute">Viloyat jami ({year}): {METRICS.map((m) => `${m.short} ${fmt(get("region", year, m.k, m.c)?.v)}`).join(" · ")}</p>
      </div>
    </>
  );
}
