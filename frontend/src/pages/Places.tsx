import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router";
import { Input } from "@heroui/input";
import { Pagination } from "@heroui/pagination";
import { Select, SelectItem } from "@heroui/select";
import { Switch } from "@heroui/switch";
import { ExternalLink, Search } from "lucide-react";
import { DATA, PHOTOS, UN, UNITS, gmapsUrl, shortName, wikiUrl, ymapsUrl, type Place } from "@/shared/lib/data";
import { Badge } from "@/shared/ui/badge";
import { Card } from "@/shared/ui/card";
import { Empty, PageHead } from "@/shared/ui/section";
import { PhotoTile } from "@/widgets/home/PhotoCard";

const PAGE = 18;
const KIND: Record<string, string> = { historic: "Tarixiy yodgorlik", attraction: "Diqqatga sazovor joy" };

function PlaceCard({ p }: { p: Place }) {
  return (
    <Card className="flex flex-col overflow-hidden">
      {p.img && (
        <div className="relative aspect-[16/9] overflow-hidden bg-surface-2">
          <img src={p.img.u} alt={p.name} loading="lazy" referrerPolicy="no-referrer" className="size-full object-cover" onError={(e) => ((e.currentTarget.parentElement as HTMLElement).style.display = "none")} />
          <p className="absolute inset-x-0 bottom-0 bg-black/60 px-3 py-1 text-[10.5px] text-white">
            © {p.img.a ?? "muallif ko'rsatilmagan"} · {p.img.lu || p.img.su ? <a className="underline" href={p.img.lu ?? p.img.su ?? "#"} target="_blank" rel="noopener noreferrer">{p.img.l ?? "litsenziya"}</a> : p.img.l}
          </p>
        </div>
      )}
      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex flex-wrap gap-2"><Badge variant={p.k === "historic" ? "amber" : "default"}>{KIND[p.k]}</Badge>{p.d && <Badge variant="outline">{shortName(UN[p.d])}</Badge>}</div>
        <h3 className="font-display text-lg font-semibold leading-tight">{p.name}</h3>
        <p className="text-sm text-mute">{p.per && p.per !== "Aniqlanmagan" ? p.per : ""}{p.addr ? ` · ${p.addr}` : ""}</p>
        <div className="mt-auto flex flex-wrap gap-x-4 gap-y-1 pt-2 text-sm">
          {wikiUrl(p.wp) && <a className="inline-flex items-center gap-1 text-brand hover:underline" href={wikiUrl(p.wp)!} target="_blank" rel="noopener noreferrer">Vikipediya <ExternalLink className="size-3" /></a>}
          <a className="inline-flex items-center gap-1 text-brand hover:underline" href={gmapsUrl(p)} target="_blank" rel="noopener noreferrer">Google Maps'da ochish</a>
          <a className="inline-flex items-center gap-1 text-brand hover:underline" href={ymapsUrl(p)} target="_blank" rel="noopener noreferrer">Yandex'da ochish</a>
        </div>
      </div>
    </Card>
  );
}

export default function Places() {
  const [sp] = useSearchParams();
  const [q, setQ] = useState(sp.get("q") ?? "");
  const [d, setD] = useState(sp.get("d") ?? "");
  const [kind, setKind] = useState("");
  const [onlyImg, setOnlyImg] = useState(false);
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [q, d, kind, onlyImg]);

  const list = useMemo(() => {
    const t = q.trim().toLowerCase();
    return DATA.places
      .filter((p) => (!t || `${p.name} ${p.ru ?? ""} ${p.en ?? ""}`.toLowerCase().includes(t)) && (!d || p.d === d) && (!kind || p.k === kind) && (!onlyImg || p.img))
      .sort((a, b) => Number(!!b.img) - Number(!!a.img));
  }, [q, d, kind, onlyImg]);
  const pages = Math.max(1, Math.ceil(list.length / PAGE));
  const shown = list.slice((page - 1) * PAGE, page * PAGE);

  return (
    <>
      <PageHead title="Joylar va obidalar" sub={`${DATA.places.length} ta obyekt. Koordinatasi ma'lum: ${DATA.places.filter((p) => p.lat != null).length}.`}>
        <div className="grid gap-3 md:grid-cols-[1.4fr_1fr_1fr_auto]">
          <Input aria-label="Qidirish" placeholder="Nomi bo'yicha qidirish" variant="bordered" startContent={<Search className="size-4 text-mute" />} value={q} onValueChange={setQ} isClearable onClear={() => setQ("")} />
          <Select aria-label="Tuman" variant="bordered" placeholder="Barcha hududlar" selectedKeys={d ? [d] : []} onSelectionChange={(k) => setD(String([...k][0] ?? ""))}>
            {UNITS.map((u) => <SelectItem key={u.slug}>{`${shortName(u)} (${DATA.places.filter((p) => p.d === u.slug).length})`}</SelectItem>)}
          </Select>
          <Select aria-label="Turi" variant="bordered" placeholder="Barcha turlar" selectedKeys={kind ? [kind] : []} onSelectionChange={(k) => setKind(String([...k][0] ?? ""))}>
            <SelectItem key="historic">Tarixiy yodgorliklar</SelectItem><SelectItem key="attraction">Diqqatga sazovor joylar</SelectItem>
          </Select>
          <Switch isSelected={onlyImg} onValueChange={setOnlyImg}>Rasmlilari</Switch>
        </div>
      </PageHead>
      <div className="mx-auto max-w-7xl px-5 py-8">
        {PHOTOS.length > 0 && !q && !d && !kind && page === 1 && (
          <div className="mb-8 grid auto-rows-[200px] grid-cols-2 gap-3 md:grid-cols-4">{PHOTOS.slice(0, 4).map((p) => <PhotoTile key={p.slug} p={p} />)}</div>
        )}
        <p className="mb-4 text-sm text-mute">{list.length} / {DATA.places.length} ta obyekt</p>
        {shown.length ? <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{shown.map((p) => <PlaceCard key={p.id} p={p} />)}</div> : <Empty title="Topilmadi" text="Filtrni o'zgartiring." />}
        {pages > 1 && <div className="mt-8 flex justify-center"><Pagination total={pages} page={page} onChange={setPage} showControls color="primary" /></div>}
      </div>
    </>
  );
}
