import { MapView, useMapValues } from "@/widgets/map/MapView";
import { Legend, MapControls } from "@/widgets/map/MapControls";
import { Ranking } from "@/widgets/map/Ranking";
import { Card } from "@/shared/ui/card";

export default function HomeMap() {
  const { max } = useMapValues();
  return (
    <Card className="overflow-hidden p-3">
      <div className="flex flex-wrap items-center justify-between gap-3 p-2"><MapControls /><Legend max={max} /></div>
      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        <MapView height={540} />
        <div className="max-h-[540px] overflow-y-auto p-2"><Ranking /></div>
      </div>
    </Card>
  );
}
