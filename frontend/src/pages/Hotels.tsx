import { UNITS, get, shortName } from "@/shared/lib/data";
import { Num } from "@/shared/ui/source-num";
import { Card } from "@/shared/ui/card";
import { PageHead } from "@/shared/ui/section";
import { Hotel } from "lucide-react";

export default function Hotels() {
  const rows = UNITS.map((u) => ({ u, r: get(u.slug, 2025, "accommodation_count") })).filter((x) => x.r?.v != null).sort((a, b) => b.r!.v! - a.r!.v!);
  const max = Math.max(...rows.map((x) => x.r!.v!), 1);
  return (
    <>
      <PageHead title="Mehmonxonalar" />
      <div className="mx-auto grid max-w-5xl gap-6 px-5 py-8 md:grid-cols-[1fr_1.2fr]">
        <Card className="flex flex-col items-start gap-3 p-7">
          <span className="grid size-12 place-items-center rounded-2xl bg-brand/10 text-brand"><Hotel className="size-6" /></span>
          <h2 className="text-2xl font-bold">Mehmonxonalar ro'yxati hali yo'q</h2>
          <p className="text-mute">OpenStreetMap, Google va Yandex'ga ulanib bo'lmadi, shuning uchun nom, manzil va telefon qo'yilmadi. O'ylab topilgan ma'lumot yo'q.</p>
          <details className="w-full text-sm"><summary className="cursor-pointer font-semibold text-brand">Ro'yxatni to'ldirish</summary>
            <pre className="mt-2 overflow-auto rounded-xl bg-surface-2 p-3 text-xs">{`python scripts/fetch_osm_pois.py\npython scripts/fetch_wiki.py\npython scripts/dedupe.py\npython scripts/build_data.py`}</pre>
          </details>
        </Card>
        <Card className="p-7">
          <p className="mb-4 font-display text-lg font-semibold">Joylashtirish vositalari, 2025</p>
          <ul className="space-y-2.5">
            {rows.map((x) => (
              <li key={x.u.slug} className="grid grid-cols-[120px_1fr_36px] items-center gap-3 text-sm">
                <span className="truncate">{shortName(x.u)}</span>
                <span className="h-2 rounded-full bg-surface-2"><span className="block h-full rounded-full bg-brand" style={{ width: `${(x.r!.v! / max) * 100}%` }} /></span>
                <span className="text-right"><Num rec={x.r} /></span>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </>
  );
}
