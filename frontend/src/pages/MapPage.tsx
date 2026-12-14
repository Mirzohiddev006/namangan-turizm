import { lazy, Suspense } from "react";
import { MapView, useMapValues } from "@/widgets/map/MapView";
import { Legend, MapControls } from "@/widgets/map/MapControls";
import { Ranking } from "@/widgets/map/Ranking";
import { PageHead } from "@/shared/ui/section";
import { Card } from "@/shared/ui/card";
import { Skeleton } from "@/shared/ui/skeleton";
import { useMapState } from "@/shared/lib/stores";
import { Switch } from "@heroui/switch";

const Map3D = lazy(() => import("@/widgets/map/Map3D"));

export default function MapPage() {
  const { mode, markers, set } = useMapState();
  const { max } = useMapValues();
  return (
    <>
      <PageHead title="Xarita" sub="Tumanlar rangi tanlangan ko'rsatkichga bog'liq. 3D rejimda ustun balandligi qiymatni bildiradi." />
      <div className="mx-auto max-w-7xl space-y-4 px-5 py-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <MapControls withMode />
          <div className="flex items-center gap-4">
            {mode === "2d" && <Switch size="sm" isSelected={markers} onValueChange={(v) => set({ markers: v })}>Koordinatali obidalar</Switch>}
            <Legend max={max} />
          </div>
        </div>
        <Card className="grid gap-4 p-3 lg:grid-cols-[1fr_320px]">
          {mode === "2d" ? <MapView height={640} /> : (
            <Suspense fallback={<Skeleton className="h-[640px]" />}><Map3D height={640} /></Suspense>
          )}
          <div className="max-h-[640px] overflow-y-auto p-2"><Ranking /></div>
        </Card>
        <p className="text-xs text-mute">Shahar konturi uning ikki tumanisiz ko'rsatilgan (statistikada uchovi alohida qator). Chegaralar: © OpenStreetMap contributors (ODbL), soddalashtirilgan.</p>
      </div>
    </>
  );
}
