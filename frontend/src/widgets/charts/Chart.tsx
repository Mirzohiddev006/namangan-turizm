import { useEffect, useRef } from "react";
import * as echarts from "echarts/core";
import { LineChart, BarChart } from "echarts/charts";
import { GridComponent, TooltipComponent, LegendComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import type { EChartsCoreOption } from "echarts/core";
import { useTheme } from "@/shared/lib/stores";

echarts.use([LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer]);

export const PALETTE = { teal: "#14b8a6", indigo: "#818cf8", amber: "#f59e0b", rose: "#fb7185" };

export function Chart({ option, height = 280, label }: { option: EChartsCoreOption; height?: number; label: string }) {
  const el = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  const dark = useTheme((s) => s.dark);

  useEffect(() => {
    if (!el.current) return;
    chart.current = echarts.init(el.current, undefined, { renderer: "canvas" });
    const ro = new ResizeObserver(() => chart.current?.resize());
    ro.observe(el.current);
    return () => { ro.disconnect(); chart.current?.dispose(); chart.current = null; };
  }, []);

  useEffect(() => {
    const text = dark ? "#93a8a2" : "#4f625e";
    const line = dark ? "#1f332d" : "#dbe4e1";
    chart.current?.setOption({
      backgroundColor: "transparent",
      textStyle: { fontFamily: "Plus Jakarta Sans Variable, system-ui, sans-serif", color: text },
      animationDuration: 700,
      grid: { left: 8, right: 16, top: 36, bottom: 8, containLabel: true },
      tooltip: { trigger: "axis", backgroundColor: dark ? "#0e1b18" : "#fff", borderColor: line, textStyle: { color: dark ? "#e9f3f0" : "#0b1f1c" } },
      legend: { top: 0, textStyle: { color: text }, icon: "roundRect", itemHeight: 8 },
      xAxis: { axisLine: { lineStyle: { color: line } }, axisLabel: { color: text }, axisTick: { show: false } },
      yAxis: { splitLine: { lineStyle: { color: line, type: "dashed" } }, axisLabel: { color: text } },
      ...option,
    }, true);
  }, [option, dark]);

  return <div ref={el} role="img" aria-label={label} style={{ height }} className="w-full" />;
}
