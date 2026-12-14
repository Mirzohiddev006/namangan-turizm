import CountUp from "@/shared/reactbits/CountUp";
import SpotlightCard from "@/shared/reactbits/SpotlightCard";
import { METRICS, get, yoy } from "@/shared/lib/data";
import { Delta, SourceInfo } from "@/shared/ui/source-num";
import { useTheme } from "@/shared/lib/stores";

export function Kpis() {
  const dark = useTheme((s) => s.dark);
  return (
    <div className="relative z-10 mx-auto -mt-32 max-w-7xl px-5">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
        {METRICS.map((m) => {
          const a = get("region", 2025, m.k, m.c);
          const b = get("region", 2024, m.k, m.c);
          return (
            <SpotlightCard key={m.k} spotlightColor={dark ? "rgba(45,212,191,0.22)" : "rgba(10,124,110,0.16)"}
              className="!rounded-2xl !border-line !bg-surface/90 !p-4 backdrop-blur">
              <div className="flex items-start justify-between gap-1">
                <p className="text-[13px] font-semibold leading-tight text-mute">{m.l}</p>
                <SourceInfo rec={a} className="-mr-1 -mt-1" />
              </div>
              <p className="mt-3 font-display text-3xl font-bold leading-none text-ink md:text-[34px]">
                {a?.v != null ? <CountUp to={a.v} duration={1.6} separator=" " className="num" /> : <span className="text-base italic text-mute">Ma'lumot yo'q</span>}
              </p>
              <p className="mt-3 flex items-center gap-1.5 text-xs text-mute"><Delta pct={yoy(a, b)} /> 2024 dan</p>
            </SpotlightCard>
          );
        })}
      </div>
      <p className="mt-3 text-xs text-mute">Viloyat jami — tumanlar yig'indisi. Mehmonlar: mahalliy va xorijiy birga.</p>
    </div>
  );
}
