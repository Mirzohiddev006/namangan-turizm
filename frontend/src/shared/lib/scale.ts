const lerp = (a: number[], b: number[], t: number) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
const LIGHT = [[226, 240, 236], [120, 200, 184], [14, 132, 118], [6, 68, 64]];
const DARK = [[22, 52, 48], [24, 120, 108], [45, 212, 191], [253, 224, 120]];

export function scaleColor(t: number, dark: boolean): [number, number, number] {
  const stops = dark ? DARK : LIGHT;
  const x = Math.sqrt(Math.max(0, Math.min(1, t))) * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(x));
  return lerp(stops[i], stops[i + 1], x - i) as [number, number, number];
}
export const rgb = (c: number[]) => `rgb(${c[0]},${c[1]},${c[2]})`;
export const luminance = (c: number[]) => (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255;
export const legendGradient = (dark: boolean) =>
  `linear-gradient(90deg, ${[0, 0.12, 0.4, 1].map((t) => rgb(scaleColor(t, dark))).join(",")})`;
