# Namuna sayt tuzilishi tahlili

> Manba: `https://tourism-in-kazakhstan.ai.studio` (2026-12-14 da curl orqali yuklab olindi).
> Faqat **tuzilish** tasvirlangan. Namunaning kodi va matni repoga ko'chirilmaydi.
> Namunada bor, lekin `SPEC.md` da yo'q funksiyalar **foydalanuvchi tasdig'isiz amalga oshirilmaydi** (8-bo'limga qarang).

## 1. Assets va kutubxonalar

| Fayl | Hajmi | Izoh |
|---|---|---|
| `index.html` | ~1 KB | `<div id="root">`, `lang="uz"`, OG/Twitter meta, Google Fonts (JetBrains Mono, Outfit, Plus Jakarta Sans) |
| `/assets/index-*.js` | ~2.19 MB | bitta Vite bundle, code-splitting yo'q |
| `/assets/index-*.css` | ~54 KB | bitta stylesheet |

Bundle'dagi kutubxona izlari:

| Kutubxona | Holat | Qayerda |
|---|---|---|
| React 19 (`react-dom`, versiya 19.x) | bor | butun UI |
| three.js (`WebGLRenderer`, `PerspectiveCamera`, `OrbitControls`, Sphere/Box geometry) | bor | 3D "globus" (hero) va 3D tahlil vizuallari; `@react-three/*` **yo'q** — xom three.js |
| SheetJS (`xlsx`) | bor | admin import (`sheet_to_json`) va eksport (`json_to_sheet`, `.xlsx`) |
| jsPDF + html2canvas | bor | PDF hisobot (portrait A4) va mehmonxona taqqoslash PDF (landscape A4) |
| framer-motion | iz bor (1 marta) | animatsiyalar |
| lucide (ikonlar) | iz bor | tab/ikonkalar |
| react-router | **yo'q** | marshrutlash React state orqali |
| Leaflet / MapLibre / Mapbox | **yo'q** | xarita — qo'lda chizilgan SVG (`svgPath`, `svgCenter`, viewBox 1000×560) |
| Recharts / ECharts / Chart.js / d3 | **yo'q** | grafiklar qo'lda SVG (polyline, donut, bar) |
| zustand / TanStack Query / i18next | **yo'q** | holat — `useState`; i18n — o'zining `uz/en/ru` lug'at obyektlari |

`localStorage` kalitlari: `kz_language`, `kz_theme_mode`, `kz_reduce_motion`. Admin tokeni faqat xotirada (React state), sahifa yangilansa yo'qoladi.

## 2. Marshrutlar

URL marshrutlari **yo'q** — bitta sahifa, bo'limlar o'rtasida state orqali almashinadi (`scrollIntoView` ham ishlatiladi). Navigatsiya ro'yxati (id → guruh):

| id | Bo'lim (qisqa) | Guruh |
|---|---|---|
| `overview` | 01 Umumiy sharh | Asosiy tahlil |
| `infrastructure` | 02 Joylashtirish infratuzilmasi | Asosiy tahlil |
| `directory` | 03 Mehmonxonalar katalogi | Asosiy tahlil |
| `brands` | 04 Xalqaro brendlar | Bozor va sifat |
| `classification` | 05 Tasnif va sifat (yulduz, MICHELIN, Green Key, eco, halal tablari) | Bozor va sifat |
| `capacity` | 06 Xonalar va o'rinlar | Samaradorlik |
| `occupancy` | 07 Bandlik va daromad | Samaradorlik |
| `regions` | 08 Hududiy tahlil + ko'p hududli taqqoslash | Geografiya |
| `resorts` | 09 Kurort zonalari va aholi punktlari | Geografiya |
| `destinations` | 10 Turistik yo'nalishlar | Geografiya |
| `flows` | 11 Turizm oqimlari va iqtisod | Iqtisod va eksport |
| `report` | 12 Yakuniy hisobot va eksport markazi | Iqtisod va eksport |
| `methodology` | Manbalar, metodologiya, QA | Boshqaruv |
| (admin) | Admin konsoli — modal/alohida ko'rinish, URL'siz | — |

## 3. Ommaviy API

| Metod | Yo'l | Holat | Izoh |
|---|---|---|---|
| GET | `/api/data` | 200, `application/json`, ~119 KB | butun platforma bitta snapshot'da; frontend faqat shuni o'qiydi |
| GET | `/health` | 200, lekin `text/html` | haqiqiy health endpoint **yo'q** — SPA fallback `index.html` qaytaradi |
| GET | `/api/health` | 200, lekin `text/html` | xuddi shunday, SPA fallback |
| GET | `/api/auth/status` | — | `{setupRequired, envOverrideActive}` — birinchi ishga tushirishni aniqlash |

Alohida filtrlash/pagination endpointlari yo'q — qidiruv, filtr, taqqoslash brauzerda bajariladi.

## 4. Admin API

Hamma so'rovlar `Authorization: Bearer <token>` bilan; 401 bo'lsa — logout.

| Metod | Yo'l | Vazifa |
|---|---|---|
| POST | `/api/auth/setup` | birinchi super-admin yaratish (username, fullName, password) — faqat `setupRequired` bo'lsa |
| POST | `/api/auth/login` | username + password → `{token, profile}`; server env parol (`ADMIN_PASSCODE`) override rejimi bor |
| GET | `/api/admin/dashboard` | `{stats, activityLogs}` |
| POST | `/api/admin/hotels` | mehmonxona yaratish |
| PUT | `/api/admin/hotels/:id` | tahrirlash |
| DELETE | `/api/admin/hotels/:id` | o'chirish (tasdiq modali, audit) |
| POST | `/api/admin/images` | rasm yozuvi (entityType: hotel/destination/resort/admin, URL) |
| PUT | `/api/admin/images/:id` | rasm URL'ini almashtirish yoki fayl yuklash (base64 data URL, ~2.5 MB limit) |
| DELETE | `/api/admin/images/:id` | rasmni reyestrdan o'chirish |
| PUT | `/api/admin/regions/:id` | hududning joriy davr (H1) ko'rsatkichlarini tahrirlash |
| PUT | `/api/admin/resorts/:id` | kurort zonasiga aholi punkti (`settlements`) qo'shish |
| POST | `/api/admin/import` | `{importType: hotels\|regions, rows}` — Excel/CSV brauzerda parse qilinadi, preview ≤200 qator |
| PUT | `/api/admin/appearance` | ko'rinish sozlamalari |
| PUT | `/api/admin/profile` | profil (ism, avatar) → yangi token qaytadi |
| POST | `/api/admin/change-password` | `{currentPassword, newPassword}` |

## 5. `/api/data` sxemasi

Yuqori darajadagi kalitlar: `regions`, `nationalSeries`, `resortAreas`, `hotels`, `brands`, `destinations`, `images`, `sources` (massivlar), `appearance` (obyekt), `lastSyncedAt` (ISO sana satri).

| Kalit | Soni | Maydonlar (tur, null ulushi faqat >0% bo'lsa) |
|---|---|---|
| `regions` | 20 | `id` str, `name` str, `shortName` str, `type` str, `capitalCity` str, `lat`/`lng` float, `svgCenter` [int,int], `svgPath` str (SVG path), `establishmentsQ1_<yil>` int (2023–2026), `establishmentsAnnual_<yil>` int (2023–2025), `roomsQ1_<yil>` int, `roomsAnnual_<yil>` int, `h1_2026_visitorsServed` int, `h1_2026_servicesBnKzt` float, `h1_2026_roomOccupancyPct` float, `h1_2026_establishmentsJuly1` int, `h1_2026_rooms` int |
| `nationalSeries` | 25 | `year` int, `periodLabel` str, `periodType` str (`Annual`…), `establishments` int, `rooms` int, `sourceId` str (→`sources.id`), `resortEstablishments` int (68% null), `resortServiceVolumeThousandKzt` num (68% null), `isRevised2026ResortMethodology` bool (92% null) |
| `resortAreas` | 21 | `id` str, `code` int, `name` str, `regionName` str, `lat`/`lng` float, `svgCoords` [int,int], `establishmentsQ1` / `establishmentsH1` / `establishmentsAnnual` dict {yil→int}, `serviceVolumeQ1ThousandKzt` / `…H1…` / `…Annual…` dict {yil→float}, `methodologyNote` str (48% null), `settlements` list[str] |
| `hotels` | 42 | `id`, `name`, `brand`, `city`, `regionId`, `regionName`, `address` str; `lat`/`lng` float; `category` str; `officialStarRating` int (33% null); `starVerificationNote` str; `guestRating` float (38% null); `reviewCount` int (38% null); `description` str; `roomCount` int (38% null); `bedCapacity` int (98% null); `facilities` list[str]; `hasRestaurant/hasConference/hasPool/hasSpa/hasFitness/hasParking/hasWifi/hasAccessibility` bool; `officialWebsite` str (33% null); `bookingUrl` str (38% null); `sourceName`, `sourceClassification`, `lastVerifiedDate` str; `isResortLocation` bool; `verifiedImageId` str (76% null); `michelinAward` str (67% null); `greenKeyCertified` bool (88% null); `resortAreaId` str (71% null); `ecoConcept` str (88% null); `halalFriendly` str (90% null) |
| `brands` | 7 | `id`, `name`, `parentGroup`, `countryOfOrigin`, `officialWebsite` str; `operatingPropertiesCount`, `underConstructionCount`, `announcedCount`, `plannedCount` int; `operatingCities`, `categories` list[str]; `pipelineNotes`, `verificationSource`, `lastVerified` str |
| `destinations` | 9 | `id`, `name`, `regionId`, `regionName`, `description` str; `tourismTypes`, `attractions` list[str]; `lat`/`lng` float; `imageUrl`, `imageCaption`, `imageSource` str; `resortAreaId` str (22% null) |
| `images` | 24 | `id`, `name`, `entityType` (hotel/destination/resort/admin), `entityId`, `entityName`, `category`, `caption`, `source`, `url`, `verificationStatus`, `uploadedAt` — hammasi str |
| `sources` | 14 | `id`, `indicatorCode` (71% null), `indicatorName`, `organization`, `title`, `url`, `publicationDate`, `lastUpdated`, `classification`, `notes` — hammasi str |
| `appearance` | obyekt | `defaultTheme` str, `enableFloatingAnimations` bool, `showMethodologyBanners` bool, `heroHeadline` str, `heroSubtitle` str |

Kuzatuvlar: ko'rsatkichlar **"keng" formatda** (yil maydon nomida: `roomsQ1_2025`) yoki `{yil: qiymat}` dict'da; har bir fakt yozuvida manba/tekshiruv sanasi bor; joriy davr ko'rsatkichlari maydon nomiga qattiq bog'langan (`h1_2026_*`).

## 6. UI bo'limlari va KPI'lar

- **Header:** brend, global qidiruv (mehmonxona/shahar/hudud/kurort/aholi punkti), "Solishtirish" tugmasi, til (uz/en/ru), mavzu (yorug'/o'rta/qorong'i — 3 rejim), "3D harakat / sokin" (reduce motion).
- **Hero:** 3D globus (three.js, aylantirish/yaqinlashtirish), 4 ta KPI kartasi: joylashtirish obyektlari, xonalar, turizm investitsiyalari, xizmatlar hajmi (har birida davr/izoh satri).
- **01 Overview:** 4 ta ko'rsatkich kartasi (obyektlar, xonalar+o'rinlar, tashrif+bandlik, kiruvchi oqim+aviatsiya), 20+ yillik o'sish chizig'i (2 seriya), hududlar ulushi donut, tasdiqlangan foto mehmonxonalar.
- **02 / 06:** obyektlar va xonalar uzoq muddatli seriyalari (bazaviy yil vs joriy, o'sish karrasi, Q1 / 1-iyul kesimlari).
- **03 Katalog:** karta/ro'yxat, filtrlar, mehmonxonani taqqoslashga qo'shish → taqqoslash PDF.
- **04 Brendlar:** ishlayotgan / qurilayotgan / e'lon qilingan / rejalashtirilgan soni.
- **05 Tasnif:** tablar — barchasi, yulduzlar, MICHELIN, Green Key, eco, halal.
- **07 Bandlik:** bandlik %, xizmatlar hajmi, metodologik izohlar.
- **08 Hududlar:** SVG xarita (hudud poligonlari), ko'p hududli taqqoslash.
- **09 Kurortlar:** zona kodlari, yillik/Q1/H1 dinamika, aholi punktlari ro'yxati.
- **10 Yo'nalishlar:** rasm, turizm turlari, diqqatga sazovor joylar.
- **11 Oqimlar:** chegara kesishlar, xorijiy/ichki turistlar, investitsiya, avia yo'lovchilar (KPI ro'yxati `id/label/value/unit/period/source` ko'rinishida bundle'ga qattiq yozilgan).
- **12 Hisobot:** davr / hudud / yo'nalish tanlash → PDF, XLSX, CSV, JSON eksport.
- **Manbalar va QA:** `sources` jadvali, metodologiya bannerlari.

## 7. Admin funksiyalari

Admin konsoli 8 tab: Umumiy (dashboard statistikasi: mehmonxonalar, foto, media, hududlar, kurortlar, manbalar + so'nggi audit), Mehmonxonalar CRUD, Media reyestri (URL yoki fayl → base64), Hududlar va kurortlar (H1 ko'rsatkichlari, aholi punkti qo'shish), Excel/CSV import (brauzerda parse, preview, `hotels`/`regions`), Ko'rinish (default mavzu, animatsiya, metodologiya bannerlari, hero matni), Admin profili (ism, avatar), Harakatlar jurnali (doimiy audit).
Auth: birinchi ishga tushishda setup oqimi, username+parol, env parol override, Bearer token (refresh yo'q, faqat xotirada). Bitta rol — super admin.

## 8. Bizning SPEC bilan farqlar

> **Muhim:** "Namunada bor, SPEC'da yo'q" ro'yxatidagi funksiyalar foydalanuvchi aniq tasdiqlamaguncha **amalga oshirilmaydi**.

### Namunada bor, SPEC'da yo'q (tasdiq talab qilinadi)
1. 3D globus hero (three.js) — SPEC'da faqat `/analytics-3d` (tuman ekstruziyasi).
2. Xalqaro brendlar bo'limi (pipeline: qurilayotgan/e'lon qilingan/rejalashtirilgan).
3. Sifat/tan olinish belgilari: MICHELIN, Green Key, eco-konsepsiya, halal.
4. Kurort zonalari + ularning aholi punktlari ro'yxati (alohida entity, admin'da tahrirlanadi).
5. Turizm oqimlari va makroiqtisod bo'limi (chegara kesishlar, investitsiya, aviatsiya).
6. Yakuniy hisobot markazi (davr/hudud/yo'nalish tanlab PDF/XLSX/CSV/JSON); mehmonxonalarni taqqoslash PDF.
7. Ko'p hududli taqqoslash (SPEC'da `/compare` faqat 2 tuman).
8. Global qidiruv (barcha entity'lar bo'yicha) va header'dagi "Solishtirish".
9. Uchinchi mavzu rejimi ("o'rta") va reduce-motion tugmasi; ru/en tillari.
10. Admin "Ko'rinish" sozlamalari: default mavzu, animatsiya, metodologiya bannerlari, hero matni (SPEC `settings` da faqat site_name, logo, rang).
11. Birinchi ishga tushirish setup oqimi (`/api/auth/setup`, `/api/auth/status`) va env parol override.
12. Media reyestri `entityType: admin` (avatar) va `brands`/`destinations`/`sources` entity'lari; `appearance` va `sources` `/api/data` ichida.
13. Manbalar/metodologiya alohida bo'limi va `sources` jadvali (SPEC'da manba maydonlari bor, lekin alohida `sources` jadvali/sahifa yo'q).

### SPEC'da bor, namunada yo'q (bizning afzalliklar — saqlanadi)
1. Haqiqiy `/health` JSON endpoint (namunada SPA fallback) + cold-start banner va `data-snapshot.json` fallback.
2. URL marshrutlari (react-router: `/map`, `/districts/:slug`, `/hotels/:id` …) — namunada URL yo'q.
3. Leaflet + OSM tile xaritasi, choropleth, marker klasterlari, Yandex qatlami (namunada qo'lda SVG xarita).
4. Filtr/pagination'li REST endpointlar (`/api/hotels`, `/api/attractions`, `/api/stats`, `/api/districts/*`).
5. JWT access+refresh, `/api/auth/me`, login rate-limit, bcrypt, CORS cheklovi, OpenAPI.
6. Cloudinary orqali rasm (namunada base64 data URL JSON ichida).
7. Import: preview → commit server tomonida, `import_jobs`; namunada faqat brauzer preview.
8. Uzun ("long") stat modeli `district_stats(district, year, indicator)` — namunadagi "keng" maydonlar (`roomsQ1_2025`) o'rniga.
9. `place_sources` (OSM/Google/Yandex ID'lari, kesh muddati ToS bo'yicha), dedupe, `DATA_REPORT.md` qamrov hisoboti.
10. Attraksionlar (museum, viewpoint, pilgrimage, park…) alohida katalog sahifasi; tuman profili sahifasi.
11. TanStack Query, i18next, ECharts/Recharts, MSW mock, Vitest/Playwright testlar, Lighthouse ≥ 90, WCAG AA.
12. Code-splitting imkoniyati (namunada 2.2 MB bitta bundle).
