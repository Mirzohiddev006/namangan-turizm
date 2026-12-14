import { Link } from "react-router";
import { UNITS, UN, fmt, shortName } from "@/shared/lib/data";
import { useMapValues } from "./MapView";

export function Ranking({ max: _m }: { max?: number }) {
  const { vals, max, m, year } = useMapValues();
  const rows = [...UNITS].sort((a, b) => (vals[b.slug] ?? -1) - (vals[a.slug] ?? -1));
  return (
    <div>
      <p className="mb-3 font-display text-lg font-semibold">{m.l}, {year}</p>
      <ol className="space-y-1">
        {rows.map((u, i) => {
          const v = vals[u.slug];
          return (
            <li key={u.slug}>
              <Link to={`/tumanlar/${u.slug}`} className="group grid grid-cols-[22px_1fr_auto] items-center gap-x-2 gap-y-1 rounded-lg px-2 py-1.5 hover:bg-surface-2">
                <span className="num text-xs text-mute">{String(i + 1).padStart(2, "0")}</span>
                <span className="truncate text-sm font-medium group-hover:text-brand">{shortName(UN[u.slug])}</span>
                <span className="num text-sm">{v == null ? "—" : fmt(v)}</span>
                <span className="col-span-2 col-start-2 h-1.5 overflow-hidden rounded-full bg-surface-2">
                  <span className="block h-full rounded-full bg-brand" style={{ width: v && max ? `${(v / max) * 100}%` : 0 }} />
                </span>
              </Link>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
