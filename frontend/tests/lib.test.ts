import { describe, expect, it } from "vitest";
import { fmt, get, yoy, ratio, UNITS, METRICS, DATA } from "../src/shared/lib/data";
import { scaleColor, luminance } from "../src/shared/lib/scale";

describe("format", () => {
  it("groups thousands with spaces and keeps one decimal", () => {
    expect(fmt(106550)).toBe("106 550");
    expect(fmt(12.34)).toBe("12.3");
    expect(fmt(null)).toBe("");
  });
});

describe("data", () => {
  it("has 14 administrative units and region totals", () => {
    expect(UNITS).toHaveLength(14);
    expect(get("region", 2025, "accommodation_count")?.v).toBe(77);
  });
  it("district rows add up to the region total (additive units)", () => {
    for (const m of METRICS.filter((x) => x.c === "all")) {
      const sum = UNITS.reduce((s, u) => s + (get(u.slug, 2025, m.k, "all")?.v ?? 0), 0);
      expect(sum).toBe(get("region", 2025, m.k, "all")?.v);
    }
  });
  it("every stat carries a source", () => {
    expect(DATA.stats.every((s) => DATA.sources[s.s]?.u && DATA.sources[s.s]?.f)).toBe(true);
  });
  it("yoy and ratio handle null and zero", () => {
    expect(yoy(get("region", 2025, "beds"), get("region", 2024, "beds"))).toBeCloseTo(20.1, 1);
    expect(ratio(null, get("region", 2025, "beds"))).toBeNull();
  });
});

describe("scale", () => {
  it("is monotonic in brightness for light theme (higher value = darker)", () => {
    expect(luminance(scaleColor(0, false))).toBeGreaterThan(luminance(scaleColor(1, false)));
  });
});
