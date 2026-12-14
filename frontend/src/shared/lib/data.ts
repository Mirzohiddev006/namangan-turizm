import raw from "@/data/site-data.json";
import imagesRaw from "@/data/images.json";

export type Unit = {
  slug: string; name: string; ru: string | null; type: "city" | "city_district" | "district";
  parent: string | null; soato: string | null; pop: number | null; popYear: number | null;
  popNote: string | null; popSrc: string | null; area: number | null; osm: number | null;
};
export type Stat = {
  d: string; y: number; i: string; c: string; v: number | null; raw: string | null;
  s: number; p: string | number | null; m: string | null; n: string | null;
};
export type Source = { n: string; u: string; f: string };
export type Place = {
  id: string; k: "historic" | "attraction"; name: string; ru: string | null; en: string | null;
  d: string | null; addr: string | null; lat: number | null; lng: number | null;
  wp: string | null; wd: string | null; per: string | null; hid: string | null;
  img: { u: string; a: string | null; l: string | null; lu: string | null; su: string | null } | null; s: number;
};
export type SeriesPt = { id: number; y: number; v: number; name: string; s: number };
export type Feature = {
  type: "Feature"; properties: { slug: string; name_uz: string; unit_type: Unit["type"] };
  geometry: GeoJSON.Polygon | GeoJSON.MultiPolygon;
};
export type SiteData = {
  built: string; units: Unit[]; stats: Stat[]; series: SeriesPt[]; places: Place[]; sources: Source[];
  geo: { type: "FeatureCollection"; features: Feature[] };
  regionGeo: { type: "FeatureCollection"; features: Feature[] };
};
export type Photo = {
  slug: string; file: string; title: string; caption_uz: string | null; tags: string[];
  district_slug: string | null; hero: boolean; width: number; height: number;
  author: string | null; license: string | null; license_url: string | null; source_url: string | null;
};

export const DATA = raw as unknown as SiteData;
export const PHOTOS = imagesRaw as unknown as Photo[];
export const UNITS = DATA.units;
export const UN: Record<string, Unit> = Object.fromEntries(UNITS.map((u) => [u.slug, u]));
const IDX = new Map<string, Stat>();
for (const r of DATA.stats) IDX.set(`${r.d}|${r.y}|${r.i}|${r.c}`, r);

export const get = (d: string, y: number, i: string, c = "all") => IDX.get(`${d}|${y}|${i}|${c}`) ?? null;

export type Metric = { k: string; l: string; short: string; c: string; unit: string };
export const METRICS: Metric[] = [
  { k: "accommodation_count", l: "Joylashtirish vositalari", short: "Vositalar", c: "all", unit: "ta" },
  { k: "rooms", l: "Xonalar", short: "Xonalar", c: "all", unit: "ta" },
  { k: "beds", l: "O'rinlar", short: "O'rinlar", c: "all", unit: "ta" },
  { k: "guests_total", l: "Joylashtirilgan mehmonlar", short: "Mehmonlar", c: "all", unit: "kishi" },
  { k: "vouchers_sold", l: "Sotilgan turpaketlar", short: "Turpaketlar", c: "tour_firms", unit: "ta" },
  { k: "tour_operators", l: "Turfirmalar", short: "Turfirmalar", c: "tour_firms", unit: "ta" },
];
export const YEARS = [2025, 2024];
export const CATEGORY: Record<string, string> = {
  all: "Barcha turlar", hotel_similar: "Mehmonxona va shunga o'xshash", specialized: "Ixtisoslashgan (sanatoriy, dam olish)",
  individual: "Yakka tartibdagi", hotel_similar_small_business: "Mehmonxona (kichik korxona)", other_accommodation: "Boshqa", tour_firms: "Turfirmalar",
};
export const UNIT_TYPE: Record<Unit["type"], string> = { city: "Shahar", city_district: "Shahar tumani", district: "Tuman" };

export const shortName = (u: Unit) => (u.slug === "namangan-shahri" ? "Namangan sh." : u.name.replace(/ tumani$/, ""));
export const fmt = (v: number | null | undefined, digits = 1) => {
  if (v == null) return "";
  const s = Number.isInteger(v) ? String(v) : v.toFixed(digits);
  const [a, b] = s.split(".");
  return a.replace(/\B(?=(\d{3})+(?!\d))/g, " ") + (b ? "." + b : "");
};
export const yoy = (a: Stat | null, b: Stat | null) =>
  a && b && a.v != null && b.v != null && b.v !== 0 ? ((a.v - b.v) / b.v) * 100 : null;

export const ratio = (a: Stat | null, b: Stat | null) =>
  a && b && a.v != null && b.v != null && b.v > 0 ? a.v / b.v : null;

export const placesOf = (slug: string) => DATA.places.filter((p) => p.d === slug);
export const photosOf = (slug: string) => PHOTOS.filter((p) => p.district_slug === slug);
export const heroPhotos = () => { const h = PHOTOS.filter((p) => p.hero); return h.length ? h : PHOTOS.slice(0, 5); };
export const METHOD: Record<string, string> = {
  pdf_text_layer: "PDF matn qatlamidan o'qilgan", manual_transcription: "Qo'lda ko'chirilgan (diagramma yorlig'i)",
  computed: "Hisoblangan (jadvallar yig'indisi)",
};
export const wikiUrl = (wp: string | null) => {
  if (!wp) return null; const i = wp.indexOf(":");
  return `https://${wp.slice(0, i)}.wikipedia.org/wiki/${encodeURIComponent(wp.slice(i + 1).replace(/ /g, "_"))}`;
};
export const gmapsUrl = (p: Pick<Place, "lat" | "lng" | "name">) =>
  p.lat != null ? `https://www.google.com/maps/search/?api=1&query=${p.lat},${p.lng}` : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(p.name + " Namangan")}`;
export const ymapsUrl = (p: Pick<Place, "lat" | "lng" | "name">) =>
  p.lat != null ? `https://yandex.com/maps/?pt=${p.lng},${p.lat}&z=16&l=map` : `https://yandex.com/maps/?text=${encodeURIComponent(p.name + " Namangan")}`;
