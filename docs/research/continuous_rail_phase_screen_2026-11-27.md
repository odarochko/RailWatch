# Continuous railway radar screen and pre-earthquake coverage · 27 November 2026

> **Original research.** This route-wide phase experiment gives the baseline for the alternative-product coverage audit. Paths shown as code refer to the original RailWatch research checkout.

The earlier [documented-site experiment](earthquake_rail_phase_coverage_2026-11-27.md) used selected damage sites and short surrounding stretches. This run extends the same radar screen to two continuous historical routes. It samples 500 m differences every 100 m and checks each earthquake pair and its three earlier controls at identical endpoints.

## Routes and comparison rule

- **Türkiye, 260.70 km.** Continuous rail from south of Erenler through Fevzipaşa, Narlı, and Gölbaşı to Malatya station. The January 2023 OpenStreetMap graph determines the route. The route is one affected trunk and does not include all affected branches. [Historical OSM extract, © OpenStreetMap contributors](https://download.geofabrik.de/europe/turkey-230101.osm.pbf) · [Railway restoration report](https://openjicareport.jica.go.jp/pdf/12390621.pdf) · Mapped route (`outputs/corridor_phase_screen/turkiye/railway.geojson`)
- **Kaikōura, 112.47 km.** The continuous coastal railway in the historical extract used for the field-site screen, from approximately 42.626° S to 41.931° S. The January 2016 railway predates the earthquake and subsequent realignment. The result applies to these mapped limits. [Historical OSM extract, © OpenStreetMap contributors](https://download.geofabrik.de/australia-oceania/new-zealand-160101.osm.pbf) · Mapped route (`outputs/corridor_phase_screen/kaikoura/railway.geojson`)

A measured comparison requires unwrapped phase and coherence of at least 0.30 at both endpoints. An event flag requires an absolute difference of at least 1 cm and a difference larger than all three usable pre-earthquake controls. The controls are consecutive earlier pairs of the same duration on the same radar track. Their date ranges can share acquisition dates at the boundaries. Each control is explicitly checked for availability, magnitude and common coverage with the event. This is a radar audit, with independent visual or field condition unverified along the newly screened routes.

## Coverage and flags

Counts in the control columns are positions with usable phase in each individual pair. The three controls are listed most recent first. The fully supported column requires both usable event phase and all three usable controls at the same endpoints.

| Route and view | Positions | Event measured | Control 1 | Control 2 | Control 3 | Fully supported event | Flags |
|---|---:|---:|---:|---:|---:|---:|---:|
| Türkiye ascending 14 | 2,603 | 7 | 1,225 | 1,026 | 1,198 | 6 | 3 |
| Türkiye descending 21 | 2,603 | 2 | 1,838 | 1,531 | 2,313 | 0 | 0 |
| Türkiye ascending 116 | 2,603 | 0 | 1,118 | 2,194 | 2,139 | 0 | 0 |
| Türkiye descending 123 | 2,603 | 0 | 7 | 252 | 252 | 0 | 0 |
| Kaikōura ascending 52, 24 days | 1,120 | 1 | 75 | 115 | 246 | 1 | 0 |

Across views there were nine distinct measurable event positions in Türkiye, of which six had all three controls. The three flags were on Track 14 south of Erenler, with absolute differences of 1.50, 1.54 and 1.39 cm. The local historical maxima were 0.139, 0.109 and 0.068 cm. Their 500 m spans overlap, and track condition is unverified. Türkiye all measurements (`outputs/corridor_phase_screen/turkiye/all_comparisons.csv`) · Türkiye flags (`outputs/corridor_phase_screen/turkiye/flags.geojson`)

The sole Kaikōura position with both event and three-control coverage measured 0.55 cm. The additional 12-day Kaikōura event pair was usable at that same position only. Because the shorter pair had no three matched 12-day controls in this analysis, it serves as an event coverage check. Türkiye Track 94 was also a coverage check. The whole mapped route lay outside its raster. For Tracks 116 and 123 the continuous study used CEDA's event rasters, where missing coherence and bounds still contributed to coverage gaps. Türkiye pair details (`outputs/corridor_phase_screen/turkiye/pair_summary.csv`) · Kaikōura pair details (`outputs/corridor_phase_screen/kaikoura/pair_summary.csv`) · Kaikōura all measurements (`outputs/corridor_phase_screen/kaikoura/all_comparisons.csv`)

**No usable control measurement reached 1 cm** on either line. The largest measured historical difference was 0.55 cm in Türkiye and 0.46 cm in Kaikōura. This describes the observed controls at their own coverage levels. We did not run each historical pair as a pseudo-event with three additional earlier controls, so this scan supplies no calibrated false-alarm rate.

## Reproduce

Run `.venv/bin/python scripts/rail_corridor_phase_screen.py kaikoura` and `.venv/bin/python scripts/rail_corridor_phase_screen.py turkiye`. Both commands use the existing downloaded phase and coherence files described in the preceding [field-site report](earthquake_rail_phase_coverage_2026-11-27.md). The Türkiye route additionally uses `data/raw/turkiye_2023/historical_rail.geojson`, extracted from the January 2023 PBF with `railway=rail` in the corridor bounding box 36.48 E, 36.99 N to 38.44 E, 38.51 N. The additional CEDA event files for Tracks 116 and 123 are under `data/raw/turkiye_2023/ceda`, organized by frame. [CEDA COMET archive](https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/)
