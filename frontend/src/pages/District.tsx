import { useMemo } from "react";
import { Link, useParams } from "react-router";
import { ArrowLeft, ExternalLink } from "lucide-react";
import { CATEGORY, METRICS, UN, UNIT_TYPE, fmt, get, photosOf, placesOf, yoy, gmapsUrl, wikiUrl, DATA } from "@/shared/lib/data";
import { Delta, Num } from "@/shared/ui/source-num";
import { Card, CardContent, CardHeader, CardTitle } from "@/shared/ui/card";
import { Badge } from "@/shared/ui/badge";
import { Button } from "@/shared/ui/button";
import { Section } from "@/shared/ui/section";
import { Chart, PALETTE } from "@/widgets/charts/Chart";
import { PhotoTile } from "@/widgets/home/PhotoCard";

const CATS = ["hotel_similar", "specialized", "individual", "hotel_similar_small_business", "other_accommodation"] as const;
const COLORS = [PALETTE.teal, PALETTE.amber, PALETTE.indigo, PALETTE.rose, "#94a3b8"];
const YRS = [2020, 2021, 2022, 2023, 2024, 2025];

export default function District() {
  const { slug = "" } = useParams();
  const u = UN[slug];
  const photos = u ? photosOf(slug) : [];
  const places = u ? placesOf(slug) : [];
  const option = useMemo(() => ({
    xAxis: { type: "category", data: YRS }, yAxis: { type: "value" },
    series: CATS.map((c, i) => ({
      name: CATEGORY[c], type: "bar", stack: "t", barMaxWidth: 34, itemStyle: { color: COLORS[i] },
      data: YRS.map((y) => get(slug, y, "accommodation_count", c)?.v ?? null),
    })).filter((s) => s.data.some((v) => v != null)),
  }), [slug]);

  if (!u) return <div className="px-5 py-40 text-center"><p className="text-2xl font-bold">Hudud topilmadi</p><Button className="mt-4" asChild><Link to="/tumanlar">Tumanlar ro'yxati</Link></Button></div>;
  const dens = u.pop && u.area ? Math.round(u.pop / u.area) : null;

  return (
    <>
      <div className="relative isolate overflow-hidden bg-[#06130f] pb-12 pt-28 text-white">
        {photos[0] && <img src={photos[0].file} alt={photos[0].caption_uz ?? photos[0].title} className="absolute inset-0 -z-20 size-full object-cover opacity-60" />}
        <div className="absolute inset-0 -z-10 bg-gradient-to-b from-[#06130f]/60 to-[#06130f]" />
        <div className="mx-auto max-w-7xl px-5">
          <Button variant="glass" size="sm" asChild><Link to="/tumanlar"><ArrowLeft /> Tumanlar</Link></Button>
          <div className="mt-5 flex flex-wrap items-center gap-3"><Badge variant="glass">{UNIT_TYPE[u.type]}</Badge>{u.soato && <Badge variant="glass">SOATO {u.soato}</Badge>}</div>
          <h1 className="mt-3 text-5xl font-extrabold md:text-6xl">{u.name}</h1>
          {u.ru && <p className="mt-1 text-white/70">{u.ru}</p>}
          <dl className="mt-8 grid max-w-3xl grid-cols-2 gap-3 md:grid-cols-4">
            {[
              ["Aholi" + (u.popYear ? `, ${u.popYear}` : ""), u.pop != null ? fmt(u.pop) : "Ma'lumot yo'q"],
              ["Maydon", u.area != null ? `${fmt(u.area)} km²` : "—"],
              ["Zichlik", dens != null ? `${fmt(dens)} /km²` : "—"],
              ["Obidalar", String(places.length)],
            ].map(([k, v]) => (
              <div key={k} className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-md">
                <dt className="text-xs text-white/70">{k}</dt><dd className="num mt-1 text-2xl font-bold">{v}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>

      <Section title="Ko'rsatkichlar" className="pb-4">
        <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr]">
          <Card>
            <CardContent className="p-0">
              <table className="w-full text-sm">
                <thead><tr className="border-b border-line text-left text-mute"><th className="p-4 font-semibold">Ko'rsatkich</th><th className="p-4 text-right font-semibold">2024</th><th className="p-4 text-right font-semibold">2025</th><th className="p-4 text-right font-semibold">O'zgarish</th></tr></thead>
                <tbody>
                  {METRICS.map((m) => {
                    const a = get(slug, 2025, m.k, m.c), b = get(slug, 2024, m.k, m.c);
                    return (<tr key={m.k} className="border-b border-line last:border-0"><td className="p-4 font-medium">{m.l}</td><td className="p-4 text-right"><Num rec={b} /></td><td className="p-4 text-right"><Num rec={a} /></td><td className="p-4 text-right"><Delta pct={yoy(a, b)} /></td></tr>);
                  })}
                </tbody>
              </table>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Joylashtirish vositalari: turlari va yillar</CardTitle></CardHeader>
            <CardContent>{option.series.length ? <Chart option={option} label="Joylashtirish vositalari turlar bo'yicha" height={300} /> : <p className="py-10 text-center text-mute">Ma'lumot yo'q</p>}</CardContent>
          </Card>
        </div>
      </Section>

      {photos.length > 0 && (
        <Section title="Fotosuratlar" className="pb-4">
          <div className="grid auto-rows-[220px] gap-3 md:grid-cols-3">{photos.slice(0, 6).map((p) => <PhotoTile key={p.slug} p={p} />)}</div>
        </Section>
      )}

      <Section title="Obidalar va joylar" sub={places.length ? `${places.length} ta obyekt (Vikipediya yodgorliklar ro'yxati)` : "Bu hudud uchun ro'yxatda obyekt yo'q."}>
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {places.slice(0, 18).map((p) => (
            <Card key={p.id} className="p-4">
              <Badge variant={p.k === "historic" ? "amber" : "default"}>{p.k === "historic" ? "Tarixiy yodgorlik" : "Diqqatga sazovor joy"}</Badge>
              <p className="mt-2 font-display text-lg font-semibold leading-tight">{p.name}</p>
              <p className="mt-1 text-sm text-mute">{p.per && p.per !== "Aniqlanmagan" ? p.per : ""}{p.addr ? ` ${p.addr}` : ""}</p>
              <div className="mt-3 flex flex-wrap gap-3 text-sm">
                {wikiUrl(p.wp) && <a className="inline-flex items-center gap-1 text-brand hover:underline" href={wikiUrl(p.wp)!} target="_blank" rel="noopener noreferrer">Vikipediya <ExternalLink className="size-3" /></a>}
                <a className="inline-flex items-center gap-1 text-brand hover:underline" href={gmapsUrl(p)} target="_blank" rel="noopener noreferrer">Google Maps <ExternalLink className="size-3" /></a>
              </div>
            </Card>
          ))}
        </div>
        {places.length > 18 && <Button className="mt-5" variant="outline" asChild><Link to={`/joylar?d=${slug}`}>Hammasi ({places.length})</Link></Button>}
        <p className="mt-6 text-xs text-mute">Ma'lumot yangilangan: {DATA.built.slice(0, 10)}</p>
      </Section>
    </>
  );
}
