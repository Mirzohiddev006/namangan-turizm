# API shartnomasi (backend ↔ frontend)

Backend (FastAPI) va frontend (React) shu hujjatga amal qiladi. O'zgartirish faqat orkestrator orqali.
Barcha JSON `snake_case`. Sana/vaqt — ISO-8601 UTC. Topilmagan qiymat — `null`.

## Umumiy turlar

```ts
type Source = { source_name: string; source_url: string; fetched_at: string };

type Unit = {
  slug: string; name_uz: string; name_ru: string | null;
  unit_type: "city" | "city_district" | "district";
  parent: string | null;            // slug
  soato_code: string | null;
  population: number | null; population_year: number | null;
  area_km2: number | null;
  osm_relation_id: number | null;
  center: { lat: number; lng: number } | null;
} & Source;

type Stat = {
  district_slug: string | "region";
  year: number;
  indicator: "accommodation_count"|"rooms"|"beds"|"guests_total"|"guests_domestic"|"guests_foreign"
           |"overnights"|"tourism_services_volume"|"tour_operators"|"vouchers_sold"|string;
  category: string;                 // "all" | "hotel_similar" | "specialized" | "individual" | "tour_firms" | ...
  value: number | null;
  raw_value: string | null;         // "-" => UI: "—" (qayd etilmagan); null value + null raw => "Ma'lumot yo'q"
  unit: string | null;
  note: string | null;
  page: number | null;
  method: string | null;            // pdf_text_layer | manual_transcription | api | admin
} & Source;

type PlaceKind = "hotel"|"hostel"|"guest_house"|"motel"|"sanatorium"|"recreation_zone"|"attraction"
  |"museum"|"viewpoint"|"historic"|"park"|"pilgrimage"|"mountain";

type PlaceSourceRef = { source: "osm"|"google"|"yandex"|"wikipedia"|"wikidata"|"official"|"admin";
  external_id: string; url: string | null; fetched_at: string };

type Image = { id: number; url: string; thumb_url: string | null; provider: "commons"|"cloudinary"|"url";
  author: string | null; license: string | null; license_url: string | null; source_url: string | null };

type Place = {
  id: number; kind: PlaceKind; name: string; name_ru: string | null; name_en: string | null;
  district_slug: string | null; address: string | null;
  lat: number | null; lng: number | null;
  phone: string | null; website: string | null; stars: number | null;
  rating: number | null; reviews_count: number | null; opening_hours: string | null;
  description: string | null;
  google_maps_url: string | null; yandex_maps_url: string | null;
  sources: PlaceSourceRef[]; images: Image[];
} & Source;

type Page<T> = { items: T[]; total: number; page: number; page_size: number };
type Settings = { site_name: string; logo_url: string | null; primary_color: string };  // "#0f766e"
```

## Ommaviy endpointlar

| Metod | Yo'l | Javob |
|---|---|---|
| GET | `/health` | `{"status":"ok"}` — DB'siz |
| GET | `/api/data` | `Snapshot` (pastda). `ETag`, `Cache-Control: public, max-age=300`, gzip. `If-None-Match` → 304 |
| GET | `/api/districts` | `Unit[]` |
| GET | `/api/districts/{slug}` | `Unit & { stats: Stat[]; places_count: Record<PlaceKind, number> }` |
| GET | `/api/stats?indicator=&year=&district=&category=` | `Stat[]` |
| GET | `/api/stats/summary?year=` | `{ year: number; kpis: Kpi[] }` |
| GET | `/api/hotels?q=&district=&kind=&stars=&rating_min=&page=1&page_size=20&sort=name\|-rating\|-stars` | `Page<Place>` (kind ∈ hotel, hostel, guest_house, motel, sanatorium) |
| GET | `/api/hotels/{id}` | `Place` |
| GET | `/api/attractions?q=&district=&kind=&page=&page_size=` | `Page<Place>` (qolgan turlar) |
| GET | `/api/settings` | `Settings` |

```ts
type Kpi = { indicator: string; value: number | null; prev_value: number | null;
  yoy_pct: number | null; year: number; sources: Source[] };

type Snapshot = {
  generated_at: string;
  units: Unit[];
  stats: Stat[];
  places: Place[];            // images bilan
  kpis: Kpi[];                // oxirgi yil, category="all" yig'indilari
  settings: Settings;
  attribution: string[];      // "© OpenStreetMap contributors (ODbL)", ...
};
```

KPI qoidasi: `category="all"` bo'lsa shu; bo'lmasa tumanlar bo'yicha `value` yig'indisi (faqat `null` bo'lmaganlar) va manbalar ro'yxati; agar biror qiymat bo'lmasa `value: null`.

## Auth

| Metod | Yo'l | Body / javob |
|---|---|---|
| POST | `/api/auth/login` | `{email, password}` → `{access_token, refresh_token, token_type:"bearer", expires_in}`; slowapi 5/minute |
| POST | `/api/auth/refresh` | `{refresh_token}` → yuqoridagi kabi |
| GET | `/api/auth/me` | `{id, email, role}` |

Header: `Authorization: Bearer <access>`. Xato formati: `{"detail": string | object}`.

## Admin (`/api/admin/*`, JWT majburiy)

| Metod | Yo'l | Izoh |
|---|---|---|
| GET | `/dashboard` | `{counts: {hotels, attractions, stats, images}, recent_audit: AuditEntry[]}` |
| GET/POST | `/places` | `?kind=&q=&page=` ; POST body `PlaceIn` (source_* ixtiyoriy, default `admin`) |
| GET/PUT/DELETE | `/places/{id}` | |
| GET/POST | `/stats` | filtr bilan ro'yxat; upsert (district_slug, year, indicator, category) |
| PUT/DELETE | `/stats/{id}` | |
| POST | `/images/upload` | multipart `file`, `place_id` → Cloudinary (diskka yozilmaydi) |
| POST | `/images/url` | `{place_id, url, author?, license?, license_url?, source_url?}` |
| DELETE | `/images/{id}` | |
| POST | `/import/preview` | multipart `file` (.xlsx/.csv), `entity`=`places`\|`stats` → `{rows, errors:[{row, field, message}], valid_count, token}` |
| POST | `/import/commit` | `{token}` → `{inserted, updated}` |
| GET/PUT | `/settings` | `Settings` |
| PUT | `/profile` | `{email}` |
| POST | `/change-password` | `{current_password, new_password}` |
| GET | `/audit?page=` | `Page<AuditEntry>` |

```ts
type AuditEntry = { id: number; user_email: string; action: "create"|"update"|"delete"|"import"|"login"|"settings";
  entity: string; entity_id: string | null; diff: object | null; created_at: string };
```
