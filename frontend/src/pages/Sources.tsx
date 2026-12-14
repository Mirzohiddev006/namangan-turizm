import { useMemo } from "react";
import { DATA, PHOTOS } from "@/shared/lib/data";
import { Card } from "@/shared/ui/card";
import { PageHead } from "@/shared/ui/section";

export default function Sources() {
  const rows = useMemo(() => {
    const cnt: Record<number, number> = {};
    for (const r of DATA.stats) cnt[r.s] = (cnt[r.s] || 0) + 1;
    for (const r of DATA.places) cnt[r.s] = (cnt[r.s] || 0) + 1;
    for (const r of DATA.series) cnt[r.s] = (cnt[r.s] || 0) + 1;
    return DATA.sources.map((s, i) => ({ s, n: cnt[i] || 0 })).filter((x) => x.n).sort((a, b) => b.n - a.n);
  }, []);
  return (
    <>
      <PageHead title="Manbalar va metodologiya" />
      <div className="mx-auto max-w-5xl space-y-6 px-5 py-8">
        <Card className="p-6">
          <h2 className="font-display text-xl font-semibold">Eslatmalar</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-mute">
            <li>Raqamlar taxmin qilinmagan. "Ma'lumot yo'q" — topilmagan; "—" — manbada qayd etilmagan.</li>
            <li>"Jami" — namstat jadvallarining tuman bo'yicha yig'indisi.</li>
            <li>2021–2023 faqat diagrammadan qo'lda ko'chirilgan.</li>
            <li>Mahalliy/xorijiy turistlar va tunashlar tuman kesimida e'lon qilinmagan.</li>
            <li>Davlatobod va Yangi Namangan aholisi alohida e'lon qilinmagan.</li>
          </ul>
        </Card>
        <Card className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="border-b border-line text-left text-mute"><th className="p-4 font-semibold">Manba</th><th className="p-4 font-semibold">Havola</th><th className="p-4 font-semibold">Olingan</th><th className="p-4 text-right font-semibold">Yozuvlar</th></tr></thead>
            <tbody>{rows.map((x) => (
              <tr key={x.s.u} className="border-b border-line last:border-0"><td className="p-4">{x.s.n}</td>
                <td className="p-4"><a className="text-brand underline" href={x.s.u} target="_blank" rel="noopener noreferrer">{x.s.u.replace(/^https?:\/\//, "").slice(0, 64)}</a></td>
                <td className="num p-4">{x.s.f.slice(0, 10)}</td><td className="num p-4 text-right">{x.n}</td></tr>))}</tbody>
          </table>
        </Card>
        {PHOTOS.length > 0 && (
          <Card className="overflow-x-auto">
            <p className="p-6 pb-2 font-display text-xl font-semibold">Rasm mualliflari</p>
            <table className="w-full text-sm">
              <tbody>{PHOTOS.map((p) => (
                <tr key={p.slug} className="border-t border-line"><td className="p-3"><img src={p.file} alt="" loading="lazy" className="h-12 w-20 rounded-md object-cover" /></td>
                  <td className="p-3">{p.caption_uz ?? p.title}</td><td className="p-3 text-mute">{p.author ?? "—"}</td>
                  <td className="p-3">{p.license_url ? <a className="text-brand underline" href={p.license_url} target="_blank" rel="noopener noreferrer">{p.license}</a> : p.license}</td>
                  <td className="p-3">{p.source_url && <a className="text-brand underline" href={p.source_url} target="_blank" rel="noopener noreferrer">Commons</a>}</td></tr>))}</tbody>
            </table>
          </Card>
        )}
        <p className="text-sm text-mute">Chegaralar: © OpenStreetMap contributors (ODbL). Obidalar: Vikipediya (CC BY-SA). Yangilangan: {DATA.built.slice(0, 10)}.</p>
      </div>
    </>
  );
}
