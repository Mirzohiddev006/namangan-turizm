import { PHOTOS, type Photo, UN } from "@/shared/lib/data";
import { cn } from "@/shared/lib/cn";

export function PhotoTile({ p, className }: { p: Photo; className?: string }) {
  return (
    <figure className={cn("group relative overflow-hidden rounded-2xl bg-surface-2", className)}>
      <img src={p.file} alt={p.caption_uz ?? p.title} loading="lazy" className="size-full object-cover transition-transform duration-700 group-hover:scale-105" />
      <figcaption className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/80 via-black/30 to-transparent p-4 pt-14 text-white">
        <p className="font-display text-lg font-semibold leading-tight">{p.caption_uz ?? p.title}</p>
        <p className="mt-0.5 text-[11px] text-white/70">
          {p.district_slug ? `${UN[p.district_slug]?.name} · ` : ""}© {p.author ?? "muallif ko'rsatilmagan"} ·{" "}
          {p.license_url ? <a className="underline" href={p.license_url} target="_blank" rel="noopener noreferrer">{p.license}</a> : p.license}
        </p>
      </figcaption>
    </figure>
  );
}

export function PhotoMosaic() {
  const list = PHOTOS.slice(0, 7);
  if (list.length < 3) return null;
  const spans = ["md:col-span-2 md:row-span-2", "", "", "md:col-span-2", "", "", ""];
  return (
    <div className="grid auto-rows-[190px] grid-cols-2 gap-3 md:grid-cols-4">
      {list.map((p, i) => <PhotoTile key={p.slug} p={p} className={spans[i]} />)}
    </div>
  );
}
