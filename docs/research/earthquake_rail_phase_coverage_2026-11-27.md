# Railway displacement screen at documented earthquake damage sites · 27 November 2026

> **Original research.** This report records verified damage sites and the measurement limits that motivated the continuous-route experiment. Paths shown as code refer to the original RailWatch research checkout.

**None of the nine documented railway damage or obstruction sites had usable earthquake-spanning phase at both ends of a 500 m comparison in the products tested.** The screen did flag two nearby positions south of Erenler with measured differences of 1.25 and 1.39 cm. Their track condition remains unverified. These are two overlapping comparison positions and provide no count of detected damage.

## Fixed rule and case selection

A flag requires usable phase and coherence of at least 0.30 at both endpoints, an absolute event displacement difference of **at least 1 cm over 500 m**, and a value exceeding all three usable same-duration, same-orbit historical controls. Controls use the same endpoints and end on or before the event pair's start. Missing event phase and insufficient historical support each get their own status. The primary measurements are of surrounding ground along the radar line of sight.

The analysis uses three 500 m comparisons per documented site, centered 100 m before, at, and 100 m after the mapped location along the track. Each comparison spans the mapped field location. Surrounding positions extend up to 2.5 km in each direction where the mapped track permits. Their condition is unverified unless linked to independent inspection evidence. Field sources and mapped geometry fixed site placement before this run's radar sampling. This was a targeted feasibility check. The Erenler and Şekeroba crossings had been studied before.

## Türkiye · 6 February 2023

| Documented railway site | Field evidence | Usable event phase at both endpoints |
|---|---|---|
| Erenler | Deformed track at the photographed crossing | 0 of 3 comparisons in every tested view |
| Fevzipaşa obstruction | Landslide reached the railway | 0 of 3 in every tested view |
| Fevzipaşa rail deflection | Field observation 10 | 0 of 3 in every tested view |
| Şekeroba | Deformed track at the photographed crossing | 0 of 3 in every tested view |
| Gölbaşı liquefaction | Railway embankment, field observation 416 | 0 of 3 in every tested view |
| Gölbaşı lateral spreading | Railway embankment, field observation 418 | 0 of 3 in every tested view |

The Fevzipaşa obstruction coordinate snapped approximately 61 m to the railway. The field coordinates for the other newly added Türkiye sites snapped within 8 m. The two previous crossings use the saved BogSignal centerlines. The newly added sites use current OpenStreetMap geometry, so the exact historical alignment at those positions remains unverified. Prior crossing evidence (`docs/rail_watch_experiment_report_2026-11-25.md`) · [Fevzipaşa reconnaissance, Figures 313–314](https://lfestorage.s3.us-east-2.amazonaws.com/images/2023_02_06_nurdagi_turkey/Turkiye_Earthquake_Sequence_Reconnaissance_Report-Ozkula.pdf) · [Pucci et al. field observations](https://zenodo.org/records/15480234) · Sample locations (`outputs/turkiye_2023_phase_screen/field_sites.csv`)

| Track and event pair | What happened at the 18 documented-site comparison positions |
|---|---|
| Ascending 14, 28 Jan–9 Feb | 12 below the coherence floor and 6 with missing coherence at an endpoint |
| Descending 21, 29 Jan–10 Feb | All 18 below the coherence floor. The best coherence at the weaker endpoint was under 0.09 |
| Ascending 116, 4–16 Feb | All 18 with missing coherence at an endpoint |
| Descending 123, 5–17 Feb | Six with missing coherence and 12 with an endpoint outside the raster |
| Descending 94, 3–27 Feb | All 18 outside the raster. This longer interval was checked for coverage only |

A missing coherence value includes encoded zeros within the raster bounds. Controls were retrieved for the usable Track 14 comparisons. Some historical products on the other tracks were unavailable or unneeded after the event phase failed. [COMET event catalog](https://comet.nerc.ac.uk/earthquakes/us6000jllz.html) · Türkiye position-level results (`outputs/turkiye_2023_phase_screen/all_comparisons.csv`)

**Outside the Erenler damage location.** On ascending Track 14, the positions centered 1.3 km and 1.1 km south of the photographed crossing flagged at 1.25 cm and 1.39 cm, with historical maxima of 0.090 cm and 0.068 cm. The comparison centered 1.4 km south measured 0.69 cm and fell below the 1 cm rule. All three comparisons had three usable controls. The two flags are close together and their 500 m spans overlap. The TCDD reopening timeline is at line-section scale and can include repaired sites. It cannot supply a pre-repair condition label for these positions. The reported undamaged Bahçe–Nurdağı tunnel segments describe a different asset from the exposed track tested here. [TCDD/JICA report, §§6.1.4 and 6.2.1](https://openjicareport.jica.go.jp/pdf/12390621.pdf) · [METU tunnel reconnaissance, §6](https://emergeo.ingv.it/images/pdf_emergeo/DMAM_Report_2023_Kahramanmaras-Pazarcik_and_Elbistan_Earthquakes_Report_final_ENG.pdf)

## Kaikōura · 14 November 2016

The fallback uses the January 2016 OpenStreetMap railway. The Oaro/Hundalee center comes from the published photo coordinates, rounded in the source and snapped about 71 m to the line. The two Papatēa centers are figure-based locations inferred from the rail overlaps with the mapped southern and northern rupture strands. Their exact photography positions remain approximate. [Field photographs, Figures 7, 11 and 12](https://bulletin.nzsee.org.nz/article/download/67/53) · [Environment Canterbury rupture mapping](https://gis1.ecan.govt.nz/arcgis/rest/services/Public/EarthquakeFaults/MapServer/1) · [Historical railway source, © OpenStreetMap contributors](https://download.geofabrik.de/australia-oceania/new-zealand-160101.osm.pbf)

Track 52's 24-day pair (3–27 November) has three contiguous 24-day historical controls. The shorter 12-day pair (3–15 November) was checked for event coverage. All nine comparisons at the photographed damage locations failed the 0.30 coherence screen on both pairs. The highest value at the weaker endpoint was about 0.05. The 1 cm rule could not be evaluated at those locations. [Kaikōura radar context](https://comet.nerc.ac.uk/kaikoura-new-zealand-earthquake/) · Kaikōura position-level results (`outputs/kaikoura_2016_phase_screen/all_comparisons.csv`)

## Assessment

The two experiments exposed a coverage limitation at known damaged sites. Larissa showed the screen could measure many positions, but the sampled track missed the strongest deformation. Türkiye and Kaikōura supplied documented damage, but it fell inside gaps in usable phase in the tested interferograms. Detection and false-flag rates remain unmeasured because none of the documented damage sites supported the fixed comparison and the sampled nearby positions lack documented pre-repair condition.

The two Erenler flags identify the first locations where independent inspection evidence would directly help interpret the result. Future validation also needs a documented damaged stretch with a usable event pair and three controls. Geometry and phase availability should be checked before committing to another corridor. Consider an independent motion product such as optical image correlation when the event destroys phase coherence. [Published optical deformation data for Türkiye](https://www.usgs.gov/data/surface-deformation-and-slip-distribution-2023-mw-78-pazarcik-and-mw-75-elbistan-turkiye)

## Reproduce

In the RailWatch Python environment, run the Türkiye screen (`scripts/turkiye_rail_phase_screen.py`) and the Kaikōura screen (`scripts/kaikoura_rail_phase_screen.py`). The scripts pin the event and control dates. Raw phase and coherence GeoTIFFs are grouped by frame under `data/raw/turkiye_2023` and `data/raw/kaikoura_2016`. COMET products came from [JASMIN's public archive](https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products.public/) or [CEDA](https://dap.ceda.ac.uk/neodc/comet/data/licsar_products/). Track 21 used the JASMIN `.geo.unw.orig.tif` event file with CEDA event coherence, checked for matching geocoded grids. All Kaikōura radar products came from CEDA. Kaikōura railway geometry was extracted from the January 2016 Geofabrik PBF with `railway=rail` in the study area. The field-site tables identify the geometry used for each comparison.
