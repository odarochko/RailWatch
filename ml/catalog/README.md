# RailWatch — каталог пошкоджень інфраструктури (v1, 25.11.2026)

Каталог точок пошкодження після землетрусів Туреччина 2023 (Кахраманмараш) і Хорватія 2020 (Петриня):
залізниця, дороги й мости, будівлі, енергетика, вода, дамби, порти, а також руйнування ґрунту.
У кожному записі є координати, дата, причина, опис, посилання на фото або рисунок у джерелі та саме джерело.

## Файли

| Файл | Що це |
|---|---|
| `railwatch_damage_catalog.csv` / `.geojson` | 327 записів, курований шар (див. нижче) |
| `catalog_overview_map.png` | контрольна карта точок |
| `build_catalog.py` | відтворює каталог із даних у коді (`python build_catalog.py out`) |
| `geer_points.py` | точки, переписані зі звіту GEER-EERI 2023 (розділи 2–9 + Appendix A) |
| `refine_coords.py` | уточнює наближені координати залізниці (USGS rupture × OSM) і ріже колію на сегменти з мітками |
| `fetch_bulk.py` | завантажує й «сплющує» Copernicus EMS EMSR648 + EMSR491 (будівлі, дороги, залізниця — тисячі об'єктів) |

## Склад каталогу

- 20 записів по залізниці (TR-01…TR-16, TR-N01/N02, HR-01/02), зібрані вручну зі звітів ITU, JICA, METU, Aydan 2024, Yan 2024, GEER, HŽI. Описи — українською (`lang=uk`).
- 142 спостереження з координатами з тексту звіту GEER-EERI 2023 (`G2-*`…`G9-*`, `lang=en`).
- 165 об'єктів з Appendix A того ж звіту (`GA-*`): підстанції, мости, водоочисні споруди, дамби тощо. Для 19 з них у звіті є опис пошкодження. Решта має мітку `visited_no_info`: об'єкт оглядали, але про стан нічого не сказано.

## Колонки

`id, country, asset_type, label, cause, damage_type, event_name, event_time_utc, site_name, lat, lon, coord_quality, coord_uncertainty_m, coord_note, chainage_km, description, lang, observed_date, photo_refs, sources`

**label**
- `damage`, `minor_damage` — пошкодження є.
- `ground_failure` — лише руйнування ґрунту.
- `no_damage` — оглянуто, пошкоджень немає. Це корисні негативи.
- `visited_no_info` — оглянуто, але стан не описано. **Не використовувати як негатив.**
- `candidate` — перетин колії з розломом без підтвердженого пошкодження.
- `damage_unverified` — інформація з одного непідтвердженого джерела.

**coord_quality** (типова похибка)
- `exact_published` — ≤50 м, координати надруковані в джерелі.
- `station` — ≤300 м.
- `crossing_estimate` — ±1,5 км, перетин колії Natural Earth з розломом GEM.
- `settlement` — ±2,5 км, центр населеного пункту.
- `segment` — відрізок між станціями.
- `unknown` — `lat`/`lon` порожні.

**cause:** `fault_rupture`, `liquefaction`, `lateral_spreading`, `settlement`, `landslide`, `rockfall`, `shaking`, `flooding_post_eq`, `unknown`. Кілька причин розділено `;`.

**event_name / event_time_utc**
- Mw7.8 Pazarcık — 2023-02-06 01:17:34 UTC.
- Mw7.5 Elbistan — 10:24 UTC.
- «sequence» — для Хатаю, Іскендеруна й Малатьї. Там свій внесок могли дати і обидва поштовхи, і Mw6.3 від 20.02, тому розділити їх неможливо.

**observed_date** — дата огляду або фото, а не дата землетрусу. Порожня, якщо джерело дати не дає.

**photo_refs** — номер рисунка або фото в джерелі. Самі фото не копіювались через авторські права. Відкрийте джерело на вказаному рисунку.

## Відомі застереження

- Антакійські мости (`G46-*`): у звіті дата надрукована як «31.03.2022», в каталозі стоїть 2023-03-31.
- `G42-05`: точку підписано як Іскендерун, але координата лежить біля Дьортйола. Позначено в `coord_note`.
- Залізничні `crossing_estimate` побудовані на грубих даних (колія Natural Earth + розломи GEM, а не лінія розриву 2023 р.). Біля Шекероби оцінка розійшлася з опублікованою точкою на 0,8 км. Біля Тюркоглу, судячи з точки GEER G45-04, різниця може сягати кількох кілометрів. Запустіть `refine_coords.py`.
- Розлом Нарли в базі GEM відсутній, тому зсув колії біля Нарли (TR-02) поки має лише точність населеного пункту.

## Як отримати повні дані (потрібен інтернет)

```bash
pip install geopandas pyogrio requests
python fetch_bulk.py --out bulk          # ~40 архівів Copernicus EMS → bulk/cems_damage_points.gpkg
# USGS surface_rupture_lines (GeoJSON) завантажити вручну: https://doi.org/10.5066/P985I7U2
python refine_coords.py --catalog out/railwatch_damage_catalog.geojson \
    --rupture surface_rupture_lines.geojson --out refined --seg-m 200
```

`fetch_bulk.py` перевірено на синтетичному архіві тієї ж структури. Схема атрибутів CEMS відрізняється між версіями продуктів, тому після першого запуску перегляньте `cems_layer_summary.csv`.

## Джерела

Повні URL є в колонці `sources`. Основні: GEER-EERI 2023 (doi:10.18118/G6PM34), ITU 2023, JICA/TCDD 2025, METU 2023, Aydan 2024, Yan et al. 2024, звіт про редизайн тунелю T3 (2025), Moss et al. 2025, Copernicus EMS EMSR648/EMSR491, HŽ Infrastruktura, IFRC.
