# Namangan Turizmi — texnik spetsifikatsiya (1-bosqich, qoralama)

> Holat: **tasdiq kutilmoqda**. Ushbu hujjat 2026-12-14 da tuzildi.

## 0. Namuna tahlili

`https://tourism-in-kazakhstan.ai.studio` 2026-12-14 da o'rganildi — to'liq natija: [SAMPLE_ANALYSIS.md](./SAMPLE_ANALYSIS.md).

Qisqacha:
- React 19 SPA, bitta ~2.2 MB Vite bundle; URL marshrutlari yo'q (12 bo'lim + metodologiya state orqali); grafiklar va hudud xaritasi qo'lda SVG; three.js 3D globus; SheetJS + jsPDF eksport/import; o'z uz/en/ru lug'ati.
- Ommaviy API faqat `GET /api/data` (~119 KB snapshot: `regions, nationalSeries, resortAreas, hotels, brands, destinations, images, sources, appearance, lastSyncedAt`); `/health` haqiqiy endpoint emas (SPA fallback).
- Admin: `/api/auth/{status,setup,login}` + `/api/admin/{dashboard, hotels CRUD, images CRUD, regions/:id, resorts/:id, import, appearance, profile, change-password}`, Bearer token, audit jurnali.
- Namunada bor, lekin ushbu SPEC'da yo'q funksiyalar (brendlar, MICHELIN/Green Key/halal, kurort zonalari, hisobot markazi, 3D globus va h.k.) **foydalanuvchi tasdig'isiz amalga oshirilmaydi** — ro'yxat SAMPLE_ANALYSIS.md §8 da.

Kod va matn ko'chirilmaydi — faqat tuzilish.

---

## 1. Ma'muriy birliklar (ma'lumot modeli asosi)

Tekshirilishi kerak bo'lgan dastlabki ro'yxat (manba: gov.uz/oz/namangan/departments/regional, uz.wikipedia, kun.uz, stat.uz MHOBT xabarnomasi):

| Turi | Nomi |
|---|---|
| Shahar (tuman maqomida) | Namangan shahri |
| Shahar tumani | Davlatobod (2020, VMQ №718), Yangi Namangan (2021, SQ-283-IV) |
| Tumanlar (11) | Chortoq, Chust, Kosonsoy, Mingbuloq, Namangan, Norin, Pop, To'raqo'rg'on, Uchqo'rg'on, Uychi, Yangiqo'rg'on |

namstat.uz jadvallarida Davlatobod va Yangi Namangan alohida qator sifatida beriladi, shuning uchun model **14 birlik** bilan ishlaydi:
- `unit_type`: `region | city | city_district | district`;
- `parent_id`: shahar tumanlari Namangan shahriga bog'lanadi.

Yakuniy ro'yxat 2-bosqichda rasmiy manbadan (MHOBT/SOATO kodlari bilan) qayta tekshiriladi.

---

## 2. Arxitektura

```
[Vercel] React SPA ──HTTPS──> [Render] FastAPI ──> Neon Postgres
                │                     └──> Cloudinary (rasmlar)
                └─ public/data-snapshot.json (cold-start fallback)
scripts/ (Python, lokal/CI) ──> data/raw → data/clean → seed.py → Neon
```

### Repo tuzilishi
```
backend/            FastAPI app (app/api, app/models, app/schemas, app/services, app/core), alembic/, tests/
frontend/           Vite + React + TS, FSD: app/ pages/ widgets/ features/ entities/ shared/
scripts/            fetch_osm.py, fetch_boundaries.py, fetch_google.py, fetch_yandex.py,
                    fetch_wiki.py, parse_namstat.py, dedupe.py, build_snapshot.py, seed.py
data/raw/  data/clean/  docs/
render.yaml  vercel.json (frontend/)  .env.example  README.md
```

---

## 3. Ma'lumot modeli (Postgres)

Barcha faktik jadvallarda: `source_name`, `source_url`, `fetched_at` (NOT NULL). Topilmagan qiymat — `NULL`.

| Jadval | Asosiy maydonlar |
|---|---|
| `districts` | id, slug, name_uz, name_ru, unit_type, parent_id, osm_relation_id, soato_code, area_km2, population(+manba), center_lat/lng, geometry_ref |
| `district_stats` | district_id, year, indicator (enum), value NUMERIC NULL, unit, source_*, note. UNIQUE(district_id, year, indicator) |
| `places` | id, kind (`hotel, hostel, guest_house, motel, sanatorium, recreation_zone, attraction, museum, viewpoint, historic, park, pilgrimage, mountain`), name, district_id, address, lat, lng, phone, website, stars, rating, reviews_count, opening_hours (jsonb), google_maps_url, yandex_maps_url, description, is_published |
| `place_sources` | place_id, source (`osm, google, yandex, wikipedia, official, admin`), external_id (osm `node/123`, google `place_id`, yandex org id), raw_ref, fetched_at, expires_at (Google/Yandex uchun ≤30 kun) |
| `images` | place_id/district_id, provider (`commons, cloudinary, url`), url, public_id, author, license, license_url, source_url |
| `users` | email, password_hash (bcrypt), role, created_at |
| `settings` | site_name, logo_url, primary_color (bitta qator) |
| `audit_log` | user_id, action, entity, entity_id, diff jsonb, ip, created_at |
| `import_jobs` | fayl metama'lumoti, preview natijasi, holat (fayl diskka yozilmaydi — xotirada parse qilinadi) |

`indicator` enum: `accommodation_count, rooms, beds, guests_total, guests_domestic, guests_foreign, overnights, tourism_services_volume, tour_operators, vouchers_sold`.

Chegaralar (GeoJSON) bazada emas, **statik fayl** sifatida: `frontend/public/geo/namangan-districts.geojson` (soddalashtirilgan, < 300 KB).

---

## 4. API (FastAPI)

| Metod | Yo'l | Izoh |
|---|---|---|
| GET | `/health` | `{"status":"ok"}`, DB'ga murojaat yo'q, < 1 KB |
| GET | `/api/data` | to'liq snapshot (districts, stats, places qisqa, meta), ETag + gzip, `Cache-Control` |
| GET | `/api/districts`, `/api/districts/{slug}` | profil + stat seriyasi |
| GET | `/api/hotels` | `q, district, kind, stars, rating_min, page, page_size, sort` |
| GET | `/api/hotels/{id}` | |
| GET | `/api/attractions` | `kind, district, q, page` |
| GET | `/api/stats` | `indicator, year, district` → agregatlar, YoY |
| POST | `/api/auth/login` | slowapi: 5/min/IP; JWT access (15 daq) + refresh |
| POST | `/api/auth/refresh`, GET `/api/auth/me` | |
| — | `/api/admin/*` | hotels, attractions(zones), district-stats CRUD; images (Cloudinary signed upload / URL); import (preview → commit); settings; profile; change-password; audit-log (o'qish) |

- CORS: faqat `FRONTEND_ORIGIN` (Vercel) va `http://localhost:5173`.
- OpenAPI: `/docs`, `/openapi.json`.
- Admin hisobi start vaqtida `ADMIN_EMAIL` / `ADMIN_PASSWORD` dan yaratiladi (agar mavjud bo'lmasa).
- Google/Yandex maydonlari `/api/*` javobida ToS bo'yicha faqat muddati o'tmagan kesh bo'lsa qaytadi; aks holda `null`.

---

## 5. Frontend sahifalari

| Marshrut | Mazmun |
|---|---|
| `/` | KPI kartalar (joylashtirish vositalari, xonalar, o'rinlar, turistlar, YoY) — har birida manba + sana tooltip; qisqa xarita, top tumanlar |
| `/map` | Leaflet + OSM tiles; choropleth (ko'rsatkich + yil tanlanadi); markerlar + klaster; filtrlar; ixtiyoriy Yandex qatlami (`VITE_YANDEX_MAPS_KEY`) |
| `/districts/:slug` | profil, ko'rsatkichlar, yillar dinamikasi grafiklari |
| `/hotels` | katalog: qidiruv, filtr (tuman, turi, yulduz, reyting), pagination |
| `/hotels/:id` | rasmlar, kontaktlar, mini-xarita, "Google Maps'da ochish" / "Yandex'da ochish" |
| `/rooms` | xonalar fondi tahlili (tuman/yil kesimida, o'rin/xona nisbati) |
| `/attractions` | diqqatga sazovor joylar, dam olish zonalari, ziyoratgohlar |
| `/analytics-3d` | React Three Fiber: tuman poligonlari ekstruziyasi, balandlik = ko'rsatkich |
| `/compare` | ikki tumanni yonma-yon taqqoslash |
| `/admin/*` | login, dashboard, CRUD'lar, import, rasmlar, sozlamalar, profil, audit log |

Umumiy: Excel (SheetJS) va PDF (jsPDF) eksport har jadval/grafikda; i18n (uz-Latn default, `i18next`); dark/light; skeleton; empty state "Ma'lumot yo'q"; WCAG AA.

**Cold-start:** `/health` 3 s ichida javob bermasa — "Server ishga tushmoqda…" banneri, ma'lumot `public/data-snapshot.json` dan (build vaqtida `scripts/build_snapshot.py` yaratadi), API tiklangach TanStack Query qayta yuklaydi.

Dev mock: MSW, faqat `import.meta.env.DEV && VITE_USE_MSW=1`; mock ma'lumotlarda `"__mock": true` va UI'da "MOCK" belgisi.

---

## 6. Ma'lumot yig'ish rejasi (2-bosqich)

| # | Manba | Usul | Natija | Kalit/ruxsat |
|---|---|---|---|---|
| 1 | **namstat.uz** press-relizlar (Turizm2024, Turizm2025 PDF) | PDF → `pdfplumber`; parse bo'lmasa qo'lda transkripsiya + har qiymatga sahifa raqami | tumanlar kesimida: vositalar, xonalar, o'rinlar, joylashtirilganlar, vaucherlar | xost ruxsati |
| 2 | **siat.stat.uz** (data/862, 875, 840, 849, 3337–3341, 3962, 1223, 3315) | CSV/JSON yuklab olish | viloyat darajasidagi seriyalar (2010+ / 2019+) — tuman jadvallari bilan tekshiruv uchun | xost ruxsati |
| 3 | stat.uz milliy relizlar, data.egov.uz, gov.uz/uzbektourism, gov.uz/namangan | qidiruv + yuklab olish | qo'shimcha seriyalar, tumanlar ro'yxati tasdig'i | xost ruxsati |
| 4 | **OSM Overpass** | `area(relation 178017)`; `tourism=hotel\|hostel\|guest_house\|motel\|attraction\|museum\|viewpoint`, `historic=*`, `leisure=park`, `amenity=place_of_worship`+`historic` | POI | bepul, ODbL attribution |
| 5 | **OSM chegaralar** | `boundary=administrative`, viloyat `admin_level=4`, tuman `admin_level=6`; shahar tumanlari darajasi (8/9?) tekshiriladi | GeoJSON → shapely `simplify` (≈0.001°) | bepul |
| 6 | Google Places API (New) | `places:searchText` / `searchNearby`, FieldMask bilan | `place_id` doimiy saqlanadi; qolgan maydonlar ≤30 kun kesh, keyin yangilanadi/o'chiriladi | `GOOGLE_MAPS_API_KEY` — yo'q bo'lsa o'tkazib yuboriladi |
| 7 | Yandex Geosearch (`search-maps.yandex.ru/v1/`) | `type=biz`, bbox viloyat | faqat ≤30 kun kesh, attribution; bepul tarifda saqlash taqiqlangan → faqat org ID va havola | `YANDEX_PLACES_KEY` — yo'q bo'lsa o'tkazib yuboriladi |
| 8 | Wikipedia uz/ru/en + Wikidata | MediaWiki API, "Viki yodgorliklarni sevadi — Namangan viloyati" ro'yxati | obidalar, ziyoratgohlar, dam olish zonalari | bepul, CC BY-SA |
| 9 | Wikimedia Commons | API: rasm URL, muallif, litsenziya | `images` (provider=commons) | bepul |

**Dublikat birlashtirish** (`dedupe.py`): normallashtirilgan nom (translit uz/ru/en, `rapidfuzz` ≥ 85) **va** masofa < 100 m → bitta `place`, barcha manba ID'lari `place_sources` da.

**Qamrov hisoboti** (`docs/DATA_REPORT.md`): har ko'rsatkich × tuman × yil uchun to'ldirilganlik foizi, manbalar ro'yxati, topilmaganlar, o'tkazib yuborilgan manbalar (kalit yo'qligi sababli).

### Bloklovchi omil
Hozirgi muhitda quyidagi xostlar yopiq: namstat.uz, stat.uz, siat.stat.uz, data.egov.uz, gov.uz, overpass-api.de, *.wikipedia.org, commons.wikimedia.org, wikidata.org, nominatim/openstreetmap.org, search-maps.yandex.ru (Google `places.googleapis.com` — `*.googleapis.com` orqali ochiq).
2-bosqich uchun ularni muhit ruxsat ro'yxatiga qo'shish kerak, yoki skriptlarni o'z kompyuteringizda ishga tushirasiz (skriptlar ikkala holatga tayyor bo'ladi).

---

## 7. Xavfsizlik va deploy
- Kalitlar faqat `.env` (gitignore); `.env.example` bo'sh qiymatlar bilan.
- bcrypt, JWT (HS256, `JWT_SECRET`), slowapi login limiti, Pydantic validatsiya, admin endpointlarda audit.
- Render: fayl tizimiga yozilmaydi; importlar xotirada; rasmlar Cloudinary.
- Keep-alive: cron-job.org → har 10 daqiqada `GET /health` (faqat shu).

## 8. Testlar
- Backend: pytest + httpx AsyncClient, test DB (Postgres yoki SQLite-async).
- Frontend: Vitest (unit), Playwright (e2e: bosh sahifa, katalog filtr, admin login).
- Lighthouse ≥ 90 (Performance, A11y, Best Practices, SEO).

## 9. Ochiq savollar (tasdiq uchun)
1. Ma'muriy birliklar: 11 tuman + Namangan shahri + 2 shahar tumani (jami 14) — ma'qulmi?
2. Grafiklar: **ECharts** — tasdiqlandi.
3. Tarmoq — hal qilindi: `namangan-turizm` muhiti yaratildi (kerakli xostlar ochiq).
4. Google/Yandex kalitlari bormi? Yo'q bo'lsa — faqat OSM + Wikipedia.
5. ~~Namuna saytni ochish~~ — hal qilindi (2026-12-14), qarang: SAMPLE_ANALYSIS.md.
