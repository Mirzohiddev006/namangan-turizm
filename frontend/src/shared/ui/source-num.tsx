import { Popover, PopoverContent, PopoverTrigger } from "@heroui/popover";
import { ExternalLink } from "lucide-react";
import { DATA, METHOD, fmt, type Stat } from "@/shared/lib/data";
import { cn } from "@/shared/lib/cn";

export function SourceCard({ s, page, method, note }: { s: number; page?: string | number | null; method?: string | null; note?: string | null }) {
  const src = DATA.sources[s];
  return (
    <div className="max-w-[300px] space-y-1.5 p-3 text-xs text-ink">
      <p className="text-sm font-semibold leading-snug">{src.n}</p>
      <p className="text-mute">Olingan: {src.f.slice(0, 10)}{page ? ` · sahifa ${page}` : ""}</p>
      {method && <p className="text-mute">Usul: {METHOD[method] ?? method}</p>}
      {note && <p className="italic text-mute">{note}</p>}
      <a className="inline-flex items-center gap-1 font-semibold text-brand underline" href={src.u} target="_blank" rel="noopener noreferrer">
        Manbani ochish <ExternalLink className="size-3" />
      </a>
    </div>
  );
}

/** Value with the source popover. null -> "Ma'lumot yo'q"; raw "-" -> "—" (qayd etilmagan). */
export function Num({ rec, className, suffix }: { rec: Stat | null; className?: string; suffix?: string }) {
  if (!rec || (rec.v == null && rec.raw !== "-")) return <span className={cn("text-sm italic text-mute", className)}>Ma'lumot yo'q</span>;
  const label = rec.v == null ? "—" : fmt(rec.v) + (suffix ?? "");
  return (
    <Popover placement="bottom" showArrow offset={8}>
      <PopoverTrigger>
        <button type="button" aria-label={`${label} — manbani ko'rsatish`} title={rec.v == null ? "Manbada qayd etilmagan" : undefined}
          className={cn("num cursor-help border-b border-dotted border-mute/70 bg-transparent p-0 text-inherit hover:border-brand hover:text-brand", className)}>
          {label}
        </button>
      </PopoverTrigger>
      <PopoverContent className="bg-surface text-ink">
        <SourceCard s={rec.s} page={rec.p} method={rec.m} note={rec.n} />
      </PopoverContent>
    </Popover>
  );
}

export function Delta({ pct, className }: { pct: number | null; className?: string }) {
  if (pct == null) return <span className={cn("text-mute", className)}>—</span>;
  const up = pct >= 0;
  return <span className={cn("num font-semibold", up ? "text-good" : "text-bad", className)}>{up ? "▲" : "▼"} {Math.abs(pct).toFixed(1)}%</span>;
}

import { Info } from "lucide-react";
export function SourceInfo({ rec, className }: { rec: Stat | null; className?: string }) {
  if (!rec) return null;
  return (
    <Popover placement="bottom" showArrow offset={8}>
      <PopoverTrigger>
        <button type="button" aria-label="Manba haqida" className={cn("rounded-full p-1 text-mute hover:text-brand", className)}><Info className="size-4" /></button>
      </PopoverTrigger>
      <PopoverContent className="bg-surface text-ink"><SourceCard s={rec.s} page={rec.p} method={rec.m} note={rec.n} /></PopoverContent>
    </Popover>
  );
}
