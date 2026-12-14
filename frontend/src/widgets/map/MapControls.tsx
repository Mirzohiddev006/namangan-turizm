import { Select, SelectItem } from "@heroui/select";
import { Box, Map as MapIcon } from "lucide-react";
import { METRICS, YEARS } from "@/shared/lib/data";
import { useMapState } from "@/shared/lib/stores";
import { Tabs, TabsList, TabsTrigger } from "@/shared/ui/tabs";
import { legendGradient } from "@/shared/lib/scale";
import { useTheme } from "@/shared/lib/stores";
import { fmt } from "@/shared/lib/data";

export function MapControls({ withMode = false }: { withMode?: boolean }) {
  const { metric, year, mode, set } = useMapState();
  return (
    <div className="flex flex-wrap items-center gap-3">
      <Select aria-label="Ko'rsatkich" size="sm" variant="bordered" className="w-56" disallowEmptySelection
        selectedKeys={[String(metric)]} onSelectionChange={(k) => { const v = [...k][0]; if (v != null) set({ metric: +v }); }}>
        {METRICS.map((m, i) => <SelectItem key={String(i)}>{m.l}</SelectItem>)}
      </Select>
      <Select aria-label="Yil" size="sm" variant="bordered" className="w-28" disallowEmptySelection
        selectedKeys={[String(year)]} onSelectionChange={(k) => { const v = [...k][0]; if (v != null) set({ year: +v }); }}>
        {YEARS.map((y) => <SelectItem key={String(y)}>{String(y)}</SelectItem>)}
      </Select>
      {withMode && (
        <Tabs value={mode} onValueChange={(v) => set({ mode: v as "2d" | "3d" })}>
          <TabsList>
            <TabsTrigger value="2d"><MapIcon className="size-4" /> Xarita</TabsTrigger>
            <TabsTrigger value="3d"><Box className="size-4" /> 3D</TabsTrigger>
          </TabsList>
        </Tabs>
      )}
    </div>
  );
}

export function Legend({ max }: { max: number }) {
  const dark = useTheme((s) => s.dark);
  return (
    <div className="flex items-center gap-2 text-xs text-mute">
      <span className="num">0</span>
      <span className="h-2.5 w-44 rounded-full" style={{ background: legendGradient(dark) }} />
      <span className="num">{fmt(max)}</span>
      <span className="ml-2 inline-block h-2.5 w-5 rounded-sm border border-dashed border-mute/60" /> ma'lumot yo'q
    </div>
  );
}
