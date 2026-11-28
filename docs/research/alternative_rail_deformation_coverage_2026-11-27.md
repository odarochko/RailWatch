# Alternative earthquake deformation coverage on the railway routes · 27 November 2026

> **Original research.** This audit compares coverage on the tested routes. The [continuous screen](continuous_rail_phase_screen_2026-11-27.md) defines the sample geometry. Paths shown as code refer to the original RailWatch research checkout.

The original 0.30 coherence screen returned event phase at **9 of 2,603** positions in Türkiye and **1 of 1,120** in Kaikōura. Independently processed results improve product coverage on both routes. The strongest like-for-like comparison is in Kaikōura, where a separately processed Sentinel-1 result from the same acquisition dates provides values near both endpoints at 348 positions. Türkiye's radar and optical tracking fields stretch much farther along the line, including at the documented sites. These products have different masks, spatial support, measurement directions, and uncertainty.

## Method

I retained the exact 500 m endpoint coordinates from the [continuous route screen](continuous_rail_phase_screen_2026-11-27.md) and the three comparisons centered around each [documented site](earthquake_rail_phase_coverage_2026-11-27.md). A position has product coverage when both endpoints have a value in that same product. Optical and combined horizontal fields need values in both components at each endpoint. For those fields with ambiguous zeros, I excluded vectors whose two components were both zero. Independent rasters use their published masks. The ALOS-2 conventional phase check additionally applies the original 0.30 floor. Point data use nearest finite published samples, with distances of 50, 100, and 200 m measured in the New Zealand national projected CRS. I applied the same distance limits to the Kaikōura LiCSAR short pair for a matched spatial comparison.

The original 0.30 masks were reproduced per view from the archived rasters. The 0.20, 0.15, 0.10 and no-positive-floor settings are coverage sensitivities. The last still excludes zero-coded coherence and zero or missing phase. The 1 cm rule and its historical controls were unchanged. Published alternative products lack three matched pre-earthquake control fields in this test, so coverage counts do not represent new RailWatch flags.

## Türkiye · 2,603 comparison positions

| Product or rule | Positions with values at both endpoints | New positions relative to the 0.30 archive | Documented sites with at least one covered comparison |
|---|---:|---:|---:|
| Archived Sentinel-1 phase, coherence ≥0.30 | 9 (0.35%) | 0 | 0 of 6 |
| Archived phase, coherence ≥0.20 | 64 (2.46%) | 55 | 0 of 6 |
| Archived phase, coherence ≥0.10 | 515 (19.78%) | 506 | 0 of 6 |
| Guo et al. independently processed descending Sentinel-1 phase | 267 (10.26%) | 261 | 0 of 6 |
| GSI conventional ALOS-2 phase, either view at coherence ≥0.30 | 226 (8.68%) | 222 | 0 of 6 |
| Sentinel-1 Track 14 range offsets, also requiring a reported standard deviation | 1,153 (44.30%) | 1,144 | 4 of 6 |
| Sentinel-2 COSI-Corr optical displacement components | 1,478 (56.78%) | 1,469 | 6 of 6 |
| Sentinel-2 GIV optical displacement components | 2,545 (97.77%) | 2,536 | 6 of 6 |
| GSI ALOS-2 split-band supplied field | 2,603 (100% numerical coverage) | 2,594 | 6 of 6 |
| GSI combined ALOS-2 horizontal field, excluding joint zeros | 2,400 (92.20% numerical coverage) | 2,391 | 4 of 6 |

The offset comparison uses the same Track 14 dates as the archived phase, 28 January–9 February. The typical reported standard deviation at the noisier of the two endpoints was **18.8 cm**. A half-cell grid-origin sensitivity gave 1,131 positions and 17.8 cm. These are individual endpoint uncertainties rather than an error estimate for a difference of two potentially correlated pixels. They do not establish 1 cm precision. The offset product reached Erenler, both Fevzipaşa locations, and Şekeroba. Both optical products reached all three 500 m comparisons at each of the six documented sites, including Gölbaşı. These optical rasters supply horizontal motion rather than the radar line-of-sight component. Their masks and cloud-related data coverage differ. The tested optical releases provide no per-endpoint precision bound here. [Range offset data](https://zenodo.org/records/10040732) · [GIV optical maps](https://zenodo.org/records/7626844) · [COSI-Corr optical maps](https://zenodo.org/records/7702423)

The split-band raster is populated throughout its rectangular grid and supplies no independent per-pixel quality mask. The files posted under p077 and p184 had identical SHA-256 hashes, so I counted a single field. The full numerical coverage is therefore an upper bound on usable coverage, and the two downloads provide no independent confirmation. The Guo descending grid has explicit geographic axes. The ascending file exposes only radar-coordinate axes, so it was excluded from geographic sampling. [Guo et al. data](https://zenodo.org/records/14223396) · [GSI ALOS-2 data and documentation](https://research-opendata.gsi.go.jp/tech_data/2025-007-S/download-e.html)

## Kaikōura · 1,120 comparison positions

| Product or corridor test | Covered positions |
|---|---:|
| Archived Sentinel-1 phase at the original endpoints, coherence ≥0.30 | 1 (0.09%) |
| Same-date LiCSAR short pair, coherence ≥0.30 and valid pixel center within 100 m of each endpoint | 6 (0.54%) |
| Same-date LiCSAR short pair, coherence ≥0.20 and within 100 m | 39 (3.48%) |
| UCSD independently processed Sentinel-1, 3–15 November, within 100 m | 348 (31.07%) |
| Aerial photogrammetry horizontal displacement | 59 (5.27%) |

The UCSD Sentinel-1 count ranges from **118** at 50 m to **599** at 200 m. The independent result uses the same 3–15 November acquisitions as the archive short pair. With the same spatial allowance its published mask gives more rail-adjacent values. There is no directly comparable per-pixel 0.30 coherence screen in the UCSD point product. This is a comparison of the output products, and processing, export sampling and masking could all contribute to the difference. Neither independent product recovered a comparison at the three documented Kaikōura crossings. The two cropped and sparsely sampled UCSD ALOS-2 point sets yielded no pair within 200 m of both endpoints. I excluded the GSI Kaikōura GeoTIFFs because they contain four rendered color bands without numerical displacement values or a matching quality mask. [UCSD GMT5SAR results](https://topex.ucsd.edu/NZ_EQ/) · [Photogrammetry data](https://zenodo.org/records/3561223) · [GSI Kaikōura release](https://www.gsi.go.jp/cais/topic161117-index-e.html)

## What the experiment established

Published processing recovers considerably more coastal railway coverage from the same Kaikōura acquisitions. In Türkiye, optical tracking and radar offsets fill many gaps in conventional phase and yield values at independently documented damage locations. The added products support mapping larger ground movement and deciding which sites warrant closer review. The experiment has yet to establish a centimetre-scale detection threshold for those products or their performance on pre-repair inspected clear sections. Loosening the archive coherence gate alone still supplied no phase at the documented sites at 0.10.

## Outputs and reproduction

Run `.venv/bin/python scripts/rail_deformation_coverage.py` after generating the continuous corridor and site comparison tables. The downloaded research data are under `data/raw/alternative_deformation`. The published Track 14 ISCE offset grids are reused from the sibling BogSignal project under `data/work/railwatch-step2/offsets`. Analysis script (`scripts/rail_deformation_coverage.py`) · Coverage summary (`outputs/rail_deformation_coverage/coverage_summary.csv`) · Documented-site coverage (`outputs/rail_deformation_coverage/field_site_coverage.csv`) · Archive phase by view and threshold (`outputs/rail_deformation_coverage/archive_by_view.csv`) · Position-level results (`outputs/rail_deformation_coverage/positions.csv`)
