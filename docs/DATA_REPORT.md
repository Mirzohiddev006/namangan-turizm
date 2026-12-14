# Ma'lumot yig'ish hisoboti (2-bosqich)

Sana: 2026-12-14. Batafsil: [DATA_REPORT_stats.md](DATA_REPORT_stats.md) (rasmiy statistika), [DATA_REPORT_geo.md](DATA_REPORT_geo.md) (chegaralar, POI, Wikipedia).

Qoida: hech bir qiymat o'ylab topilmagan; har yozuvda `source_name`, `source_url`, `fetched_at`; topilmagan = `null`.

## Umumiy holat

| Yo'nalish | Holat | Fayl |
|---|---|---|
| Ma'muriy birliklar (14) | ✅ rasmiy ro'yxat bilan to'liq mos (stat.uz MHOBT/SOATO, gov.uz); SOATO kodlari, ruscha nomlar, aholi (01.01.2026, 12/14) | `data/clean/districts.json` |
| Tuman statistikasi | ⚠️ qisman — 846 yozuv, 2020–2025 | `data/clean/district_stats.json` |
| Viloyat seriyalari (siat.stat.uz) | ✅ 24 ko'rsatkich (asosan respublika; Namangan qatori: 864, 1223, 3962) | `data/clean/region_stats.json` |
| Chegaralar (OSM) | ✅ 14/14 moslandi, 69 KB GeoJSON | `data/clean/boundaries/*`, `frontend/public/geo/namangan-districts.geojson` |
| Obidalar (uz.wikipedia) | ⚠️ 274 ta, lekin faqat 8 tasida koordinata | `data/clean/places.json` |
| Rasmlar (Commons) | ⚠️ 5 ta (CC BY-SA 4.0, muallif bilan) | `data/clean/images_commons.json` |
| Mehmonxonalar / OSM POI | ❌ 0 — Overpass bu muhitdan ishlamadi | `scripts/fetch_osm_pois.py` tayyor |
| Google Places | ⏭️ o'tkazib yuborildi — `GOOGLE_MAPS_API_KEY` yo'q | `scripts/fetch_google.py` tayyor |
| Yandex Geosearch | ⏭️ o'tkazib yuborildi — `YANDEX_PLACES_KEY` yo'q | `scripts/fetch_yandex.py` tayyor |
| data.egov.uz | ❌ server ulanishni uzadi, tekshirib bo'lmadi | — |

## Statistika qamrovi (14 birlik × 2020–2025 = 84 katak)

| Ko'rsatkich | Raqamli | Tuman kesimida yillar |
|---|---|---|
| accommodation_count | 84.5% | 2020–2025 |
| rooms | 47.6% | 2020, 2024, 2025 |
| beds | 47.6% | 2020, 2024, 2025 |
| guests_total | 46.4% | 2020, 2024, 2025 |
| guests_domestic / guests_foreign | 0% | faqat viloyat, 2020 |
| overnights | 13.1% | 2020 |
| tourism_services_volume | 0% | yo'q |
| tour_operators | 33.3% | 2020–2025 |
| vouchers_sold | 10.7% | 2024, 2025 |

2021–2023 relizlarida faqat diagrammalar bor — ko'rinadigan yorliqlar sahifa raqami bilan qo'lda ko'chirildi (`data/manual/namstat_transcription.json`, `method: manual_transcription`).

## Manbalardagi nomuvofiqliklar (o'zgartirilmagan, izoh bilan saqlangan)
- 2025 relizi: viloyat jami 33 ≠ tumanlar yig'indisi 36 (matn va siat 36 ni tasdiqlaydi).
- siat.stat.uz 2021–2023 qiymatlarini keyinchalik qayta ko'rib chiqqan (masalan 29/26/26 vs relizda 20/22/22).
- 2020 mehmonxona jadvali faqat kichik korxona va mikrofirmalarni qamraydi.
- Batafsil — DATA_REPORT_stats.md §4.

## Ochiq muammolar
1. **OSM POI (mehmonxonalar):** overpass-api.de va download.geofabrik.de TLS bosqichida uziladi, overpass.kumi.systems ichki xato qaytaradi. Yechim: `python scripts/fetch_osm_pois.py && python scripts/fetch_wiki.py && python scripts/dedupe.py` ni oddiy internetli kompyuterda ishga tushirish (kod o'zgarishi shart emas).
2. **Obidalar koordinatalari** — 266/274 da yo'q; OSM bilan birlashtirilganda to'ldiriladi.
3. **"-" katakchalar** — `value: null`, `raw_value: "-"`; UI: "—" (qayd etilmagan). Tasdiqlandi.
4. **`district_stats` kaliti** — (district, year, indicator, category). Tasdiqlandi.
5. Wikimedia 429 limit beradi — `fetch_wiki.py` ~4 daqiqa ishlaydi.

## Litsenziyalar
OSM — © OpenStreetMap contributors, ODbL. Wikipedia matnlari — CC BY-SA. Commons rasmlari — har birining o'z litsenziyasi va muallifi saqlangan. Google/Yandex — faqat ID doimiy saqlanadi, qolgani ≤30 kun.

## Eslatma: `scripts/seed.py`
Bazaga yuklovchi `seed.py` 3-bosqichda backend modellari bilan birga yoziladi (modellarga bog'liq).
