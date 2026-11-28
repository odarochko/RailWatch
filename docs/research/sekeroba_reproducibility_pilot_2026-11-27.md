# Şekeroba railway reproducibility pilot · 27 November 2026

> **Original run.** The [Cassini reproduction guide](../reproduce-inspector-report.md) has the current commands. The first sections record earlier experiments. The expanded controls and range-correction sections document the measurements used in the inspector report. Paths shown as code refer to the original RailWatch research checkout.

We reproduced Sentinel-2 optical tracking, Sentinel-1 VV/VH backscatter change, and slope and shaking context. We also recalculated coherence loss and line-of-sight phase coverage from the LiCSAR archive. Optical tracking recovered 39–45 of 45 comparisons, depending on the matching window. At the documented crossing its estimated 500 m displacement difference was 0.79–0.98 m, and it exceeded the local pre-earthquake maximum at one of the two settings. The crossing showed a local VH contrast, while coherence loss extended throughout the pilot stretch. The subsequent raw Sentinel-1 range-offset replay returned values at all 45 positions. Its crossing result varied from about 4 to 55 cm with the processing and sampling choices.

## Field reference and sampling

The İTÜ field photograph documents damage at the Şekeroba railway crossing. It establishes damage at that location. It supplies no surveyed ground-displacement vector, rail-geometry measurement, or inspection outcome for the neighboring sections. I retained the same historical OpenStreetMap centerline and seven 300 m sections used in the previous experiment. The displacement and coherence analyses use 45 centers every 100 m from 2.2 km south to 2.2 km north of the crossing. The displacement at each center is the difference between measurements 250 m either side along the line. Consecutive 500 m windows overlap. Earlier railway experiment and field reference (`docs/rail_watch_experiment_report_2026-11-25.md#şekeroba-and-erenler`)

## Sentinel-2 horizontal image tracking

The Earth Search API supplied Level-2A near-infrared B08 imagery and scene classification. The event pair is 25 January–9 February 2023, the dates used in the published GIV map. We estimated local shifts by sliding 320 m and 480 m image windows on a 10 m UTM grid and finding the peak normalized cross-correlation in both directions. A local fit refines the peak to a fraction of a pixel. We required both correlations to reach 0.70, round-trip mismatch of at most 3.5 m, and valid land in both search areas after buffering masked pixels by 20 m. The method tracks the surrounding image texture. A detected shift can include surface motion, changes in that texture, and residual image misalignment. [Earth Search API and source collections](https://github.com/Element84/earth-search) · [Published Sentinel-2 GIV maps](https://zenodo.org/records/7626844)

| Matching window | Event comparisons usable | Usable event and all three controls | Event above all three controls at the same position | 500 m difference at crossing | Largest pre-event difference at crossing |
|---|---:|---:|---:|---:|---:|
| 320 m | 39/45 | 35/45 | 12/35 | 0.98 m | 1.29 m |
| 480 m | 45/45 | 38/45 | 23/38 | 0.79 m | 0.64 m |

The 16–31 December 2022 pre-earthquake pair produced zero usable comparisons at both settings. The 16 December scene was classified as high-probability cloud across the crossing section. The three usable control pairs were 27 October–11 November, 5–20 January, and the backup 10–25 January. The January controls overlap in time and the backup shares its final image with the earthquake pair. Across the stretch, the usable control pairs' 95th percentiles ranged from 0.99 to 1.69 m at 320 m and 0.73 to 1.10 m at 480 m. The corresponding event percentiles were 1.68 m and 1.45 m. These figures describe observed background differences. The short and partly overlapping record cannot provide a confidence interval, a centimetre-scale detection threshold, or a false-alarm rate.

The median of the worse endpoint's round-trip mismatch over the usable event comparisons was 0.32 m at 320 m and 0.19 m at 480 m. This tests whether the same matching algorithm returns to the starting point when the images are reversed. An error shared in both directions can pass this check. A synthetic known-shift check verifies the algorithm's direction and displacement units.

At the crossing the east/north difference was (−0.88, −0.43) m at 320 m and (−0.68, −0.41) m at 480 m, with the southern endpoint's vector subtracted from the northern endpoint's vector. GIV estimated (−0.50, +0.54) m and COSI-Corr (−0.08, −0.14) m. Both published maps agree with our westward component, and COSI-Corr also agrees with our southward component. Across the paired samples, the median magnitude of the difference between the vectors was 1.26/1.19 m against GIV and 0.82/0.63 m against COSI-Corr at 320/480 m. The maps have different processing and spatial support and provide a cross-check on the scale of disagreement, with no surveyed ground-motion measurement here. [GIV maps](https://zenodo.org/records/7626844) · [COSI-Corr maps](https://zenodo.org/records/7702423) · Optical agreement summary (`outputs/sekeroba_pilot/optical_benchmark_agreement.csv`)

Sentinel-2 earthquake-pair differences and maximum of three pre-event pairs along the railway (`outputs/sekeroba_pilot/optical_event_and_controls.png`)

## Sentinel-1 backscatter, coherence, and radar tracking

| Metric | Reproduced at Şekeroba | Interpretation |
|---|---|---|
| VV/VH backscatter change | At the crossing the median absolute VV change was 1.50 dB versus a local pre-event maximum of 2.18 dB. VH was 1.76 dB versus 1.89 dB. The signed median VH change was +0.10 dB while all six neighboring sections were −0.77 to −1.97 dB. In each of the three pre-earthquake pairs, at least one neighbor had a larger signed VH change than the crossing. | The crossing differed from its surroundings in the earthquake pair. Its local change magnitude was within its observed pre-event range. These are brightness changes in the radar image. |
| Coherence loss | At the crossing center the event coherence was about 0.035 in both views. Local pre-event medians were 0.549 ascending and 0.592 descending. At every one of 45 comparison centers in each view, event coherence was below all three pre-event samples. | This shows broad loss of radar phase consistency along the study stretch. A low-coherence location gives little basis for singling out the damaged crossing. |
| LiCSAR phase displacement | **0/45** event comparisons passed the 0.30 coherence requirement at both endpoints in either view. | Archived phase supplies no usable 500 m event difference on this stretch under this rule. |
| Radar image tracking on terrain-corrected VV | The same map-based matcher used for optical imagery gave **0/45** usable event comparisons at either window size. Most endpoint correlations were below the 0.70 requirement. | This tests tracking on the terrain-corrected intensity product at the tested scale. The published Track 14 range-offset grid comes from a different workflow that matches raw radar imagery in sensor coordinates. |

Backscatter uses Planetary Computer's Sentinel-1 terrain-corrected Track 14 VV/VH power images. We calculated the before/after ratio in dB and aggregated signed and absolute changes in the same seven sections with a 120 m buffer. All intervals are 12 days. The event pair is 28 January–9 February, and controls are 23 December–4 January, 4–16 January, and 16–28 January. Coherence and phase use existing LiCSAR Track 14 ascending and Track 21 descending rasters with each view's own three pre-earthquake pairs. The archive supplied the processed radar rasters. The local scripts do the change calculation, track sampling and coverage checks. [Sentinel-1 RTC catalog](https://planetarycomputer.microsoft.com/dataset/sentinel-1-rtc) · [LiCSAR product definitions](https://comet.nerc.ac.uk/comet-lics-portal-product-details/) · [Published radar range offsets](https://zenodo.org/records/10040732)

The published Track 14 range-offset grid provided values at both endpoints for all three comparisons centered at or immediately beside Şekeroba in the earlier audit. The published standard deviation describes individual endpoints. Estimating uncertainty in their difference also requires information about the correlation between endpoint errors. [Published grid comparison](alternative_rail_deformation_coverage_2026-11-27.md)

The raw sensor-coordinate offset replay is documented below. The pre-earthquake SLC controls are documented in the two-track follow-up below. Independent GMTSAR interferogram processing remains pending. The ASF catalog returned two Track 14 VV/VH SLC candidates for each of the five dates. After sign-in to ASF Vertex, Earthdata authentication authorized byte-range reads from both event-date downloads. Frame 119 covers the full pilot footprint on both dates. Both event archives were downloaded successfully and matched the ASF file sizes and MD5 checksums. They total 9.1 GB before extraction or processing. The catalog manifest preserves the acquisition and download identifiers. The raw offset replay used a local ISCE2 installation. Independent GMTSAR phase processing still requires its own software setup. [ASF API and authentication](https://docs.asf.alaska.edu/api/basics/) · [GMTSAR processing documentation](https://gmtsar.github.io/documentation/Quick_Start_Guide.html) · [Local SLC catalog manifest](../../ml/inspector/manifests/asf_slc_manifest.geojson)

## Terrain and earthquake shaking

Slope from the Copernicus GLO-30 elevation model at the crossing section had a median of 1.15° and a 90th percentile of 2.88°. The nearest USGS ShakeMap grid node was about 422 m from the crossing. The Pazarcık earthquake map estimates a peak ground acceleration of 40.03% of gravity and Modified Mercalli intensity of 7.8. The separate Elbistan event estimates 6.07% of gravity and intensity of 5.8. These characterize the surrounding terrain and modeled shaking exposure at their native scales. [Earth Search GLO-30 collection](https://github.com/Element84/earth-search) · [Pazarcık ShakeMap](https://earthquake.usgs.gov/earthquakes/eventpage/us6000jllz/shakemap) · [Elbistan ShakeMap](https://earthquake.usgs.gov/earthquakes/eventpage/us6000jlqa/shakemap)

## What an inspector could use from this pilot

The visible track damage is independently documented. The optical field provides a map of possible larger ground movement around the crossing, and the local VH contrast provides another observation to compare with the route surroundings. Both findings are qualified by the pre-event variation. The broad coherence loss identifies where conventional phase is unavailable and where an inspector would need other evidence. The pilot supplies no calibrated rail-damage score or clearance criterion. Testing inspection ranking would require surveyed track movement or documented inspection outcomes, including clear neighboring sections, and more non-overlapping pre-event pairs.

## Reproduction and local outputs

Run from the RailWatch root with the project environment:

```sh
.venv/bin/python scripts/fetch_sekeroba_pilot.py
.venv/bin/python scripts/sekeroba_image_tracking.py
.venv/bin/python scripts/sekeroba_radar_context.py
```

The fetch script records catalog item IDs and asset URLs and saves the cropped optical, terrain-corrected backscatter, and elevation rasters and ShakeMap XMLs. The analysis also uses the existing historical railway geometry under `data/raw/turkiye_2023/geometry`, LiCSAR rasters under `data/raw/turkiye_2023` and the published Sentinel-2 benchmarks under `data/raw/alternative_deformation/turkiye`. The prior reports link to those data and describe their preparation. Fetched source manifest (`data/raw/sekeroba_pilot/source_manifest.json`) · [Prior phase report](earthquake_rail_phase_coverage_2026-11-27.md) · [Published product comparison](alternative_rail_deformation_coverage_2026-11-27.md)

Endpoint measurements and quality flags (`outputs/sekeroba_pilot/image_tracking_endpoints.csv`) · 500 m differences (`outputs/sekeroba_pilot/image_tracking_500m.csv`) · Pair summaries (`outputs/sekeroba_pilot/image_tracking_summary.csv`) · Event and control support (`outputs/sekeroba_pilot/image_tracking_event_support.csv`) · Backscatter by section (`outputs/sekeroba_pilot/backscatter.csv`) · Coherence by center (`outputs/sekeroba_pilot/archive_coherence.csv`) · Archived phase and masks (`outputs/sekeroba_pilot/archive_phase_500m.csv`) · Slope (`outputs/sekeroba_pilot/slope.csv`) · Shaking (`outputs/sekeroba_pilot/shakemap.csv`)

The raw event scenes use a separate [ASF SLC downloader](../../ml/inspector/fetch_sekeroba_slc.py). It accepts an Earthdata token via EDL_TOKEN or reads it from the local path set in EDL_TOKEN_FILE. The token stays in its existing local file. The downloader checks the size and MD5 from ASF before retaining each archive under data/raw/sekeroba_pilot/slc.

The two precise orbit files are stored under data/raw/sekeroba_pilot/orbits. Both were checked against the full acquisition time of their scene. [ESA January orbit](https://step.esa.int/auxdata/orbits/Sentinel-1/POEORB/S1A/2023/01/S1A_OPER_AUX_POEORB_OPOD_20230217T080747_V20230127T225942_20230129T005942.EOF.zip) · [ESA February orbit](https://step.esa.int/auxdata/orbits/Sentinel-1/POEORB/S1A/2023/02/S1A_OPER_AUX_POEORB_OPOD_20230301T080758_V20230208T225942_20230210T005942.EOF.zip)

## Raw Sentinel-1 range-offset replay

ISCE2 recovered a usable event-pair range difference at **45 of 45** railway positions with both tested settings. LiCSAR phase had **0 of 45** at the same positions. The 500 m difference at the photographed crossing depended strongly on how the radar matches were sampled and filtered.

| Event result | Usable 500 m comparisons | Signed difference at the crossing | Median absolute disagreement with the published grid at its nominal origin |
|---|---:|---:|---:|
| Local ISCE2 with finer sampling | 45/45 | −54.6 cm | 29.0 cm |
| Local ISCE2 with finer sampling and 1.5 × 2.2 km map median | 45/45 | −47.3 cm | 18.3 cm |
| Local ISCE2 using the published matching settings and native 5 × 5 median | 45/45 | −3.6 cm | 29.1 cm |
| Published Xu et al. grid at its nominal origin | 45/45 | −43.7 cm | — |
| Published grid sampled with a half-cell origin shift | 45/45 | −3.7 cm | — |

Each difference is the north endpoint’s signed range offset minus the south endpoint’s, following the positive pixel-to-metre conversion in the authors’ notebook. A range offset describes motion along the radar range direction over the matching window around each point. The coarser local run and the shifted published grid gave nearly the same crossing value, but still differed by a median of **25.5 cm** across the stretch. The half-cell shift is a sampling sensitivity and changes which published raster cell represents an endpoint. The crossing results span roughly **4–55 cm in magnitude**. Agreement at a single position depends on the chosen combination of processing and sampling. [Xu et al. methods](https://www.nature.com/articles/s43247-023-01030-x) · [Authors’ offset notebook](https://github.com/yunjunz/2023-Turkey-EQ/blob/v1.0/prep_s1_off.ipynb) · [Published rasters](https://zenodo.org/records/10040732)

Both local runs start from the same 28 January and 9 February Sentinel-1A SLCs. ISCE2 2.6.5 aligns two VV bursts in subswath IW3 using precise orbits, a 30 m Copernicus DEM converted to ellipsoid height with EGM2008, and enhanced spectral diversity. Ampcor used a 128 × 64 pixel matching window and a factor of 32 for subpixel peak refinement. The finer run stepped by 32 range and 12 azimuth pixels and searched 8 pixels in each direction. The second used the authors’ steps of 64 and 32 pixels and search width of 20 pixels in each direction. It also used the native 5 × 5 median. ISCE2 geocoded both with nearest-neighbor sampling. The local calculations used the published range-offset, signal-to-noise, and fit thresholds. The replay omits the full regional alignment, water mask, and ERA5 and solid Earth tide corrections from the published product.

At the crossing, the worse endpoint's Ampcor fit standard deviation was **26 cm** in the finer run and **27 cm** in the run using the published matching settings. The published value was **17 cm**. The local estimates describe the correlation peak at each endpoint. The matching windows overlap and the errors can be correlated. The figures therefore cannot be interpreted as confidence bounds for a 500 m difference. No pre-earthquake SLC pairs were processed in this run. These results show the added range-offset coverage, while a centimetre-scale inspection threshold and the specificity of the crossing signal remain unverified.

The local comparison and plot can be rebuilt after installing ISCE2 2.6.5 with Python 3.11 in a separate conda-forge environment. The following commands record the original RailWatch run in WSL. The default environment path is `isce/`. The published range-offset and fit raster files are reused from the sibling BogSignal workspace under `data/work/railwatch-step2/offsets`.

```sh
export ISCE2_ENV="$PWD/isce"
export PROJ_DATA="$ISCE2_ENV/share/proj"
export GDAL_DATA="$ISCE2_ENV/share/gdal"
"$ISCE2_ENV/bin/python" scripts/prepare_sekeroba_isce.py
"$ISCE2_ENV/bin/python" scripts/prepare_sekeroba_isce.py --published-settings

bash scripts/run_sekeroba_isce.sh
work=data/work/sekeroba_isce/event
mkdir -p "$work/fine"
cp "$work"/merged/dense_offsets*.bil.geo{,.vrt} "$work/fine/"
ISCE2_CONFIG=topsApp_published_settings.xml bash scripts/run_sekeroba_isce.sh \
  --start=denseoffsets --end=geocodeoffsets

MPLBACKEND=Agg .venv/bin/python scripts/sekeroba_isce_range.py
```

Endpoint data and quality (`outputs/sekeroba_pilot/isce_range_endpoints.csv`) · All 45 range differences (`outputs/sekeroba_pilot/isce_range_500m.csv`) · Range difference plot (`outputs/sekeroba_pilot/isce_range_500m.png`) · [ISCE2 terrain and configuration script](../../ml/inspector/prepare_sekeroba_isce.py) · Railway comparison script (`scripts/sekeroba_isce_range.py`)

## Expanded optical pre-earthquake controls

The fall and winter search selected 14 non-overlapping 15-day pairs from 2018 to January 2023 using catalog cloud cover and the same satellite order as the event pair. Only two pairs passed the existing image-matching rules at the crossing at either window size. The follow-up searched February 2022 to January 2023, using the local scene classification mask to select 10 disjoint 15-day pairs before inspecting any displacement estimates. The selected dates run from April 2022 to January 2023. The sample therefore describes a broader-season background, with a mix of satellite orders.

The plot shows the standard Tukey screening band from Q1 − 1.5 × IQR to Q3 + 1.5 × IQR at each position, with the lower bound clipped to zero. Between eight and ten usable control pairs support each band. The band has no fixed confidence level.

| Matching window | Usable controls at crossing | Event difference | Screening band at crossing | Event positions above the upper bound |
|---|---:|---:|---:|---:|
| 320 m | 9 | 0.98 m | 0.27–1.24 m | 2/39 |
| 480 m | 10 | 0.79 m | 0.00–1.44 m | 6/45 |

The crossing lies inside both bands. The new result means we did not distinguish the earthquake reading at that location from pre-earthquake optical variation using the expanded sample. Other exceedances are overlapping positions on a route without verified nearby field outcomes. The band and counts are exploratory.

Plot (`outputs/sekeroba_pilot/optical_iqr_controls.png`) · Position-level bands (`outputs/sekeroba_pilot/optical_iqr_controls.csv`) · Pair-level measurements (`outputs/sekeroba_pilot/optical_iqr_control_measurements.csv`) · [Broad control scene manifest](../../ml/inspector/manifests/optical_controls_broad_sources.json) · [Analysis script](../../ml/inspector/sekeroba_optical_controls_broad.py)




## Two-track radar controls · 28 November 2026

The descending Sentinel-1 Track 21 run recovered a measurable signal at the photographed crossing in both sensor directions. Both magnitudes exceeded every usable pre-earthquake comparison at the crossing. The ascending Track 14 earthquake readings stayed within their screening bands. The local measurements use the 28 January–9 February 2023 (Track 14) and 29 January–10 February 2023 (Track 21) pairs. Range is along the radar viewing direction and azimuth is along the satellite flight direction. Each observation subtracts the south endpoint offset from the north endpoint offset 500 m away along the route. These radar matches describe the image pattern in a window around each endpoint.

| View and component | Signed crossing difference | Screening limit for magnitude | Largest control magnitude | Crossing controls | Event coverage | Positions over limit |
|---|---:|---:|---:|---:|---:|---:|
| Track 14 range | −3.6 cm | 3.6 cm | 7.3 cm | 10 | 45/45 | 18/45 |
| Track 14 azimuth | −22 cm | 41 cm | 22 cm | 10 | 45/45 | 16/45 |
| Track 21 range, edge configuration | −29 cm | 9.1 cm | 3.6 cm | 9 | 37/45 | 22/37 |
| Track 21 azimuth, edge configuration | +1.32 m | 0.99 m | 0.66 m | 9 | 37/45 | 13/37 |

The screening limit is Q3 + 1.5 × IQR of the absolute 500 m control differences at each position. The figure draws it symmetrically around zero to show the signed event offsets. Each band uses at least eight usable 12-day controls. The three recent control pairs are consecutive and share acquisitions at their boundaries. The other seven planned windows are non-overlapping earlier pairs. One Track 21 control, 10–22 January 2022, failed the ISCE2 enhanced spectral diversity alignment check. In a leave-one-pair-out replay using at least eight other usable controls, Track 21 had zero of nine crossing exceedances in either component. Away from the crossing, Track 21 had 29 of 333 range and 24 of 333 azimuth exceedances across the replayed position-pairs. Track 14 had two of ten range and three of ten azimuth exceedances at the crossing when replaying the earlier pairs. The bands describe these historical observations and have no fixed confidence level. Overlapping 500 m comparisons and shared images limit how independently the counts can be interpreted.

The original coarse local Track 21 configuration recovered 6/45 positions and a first finer run recovered 17/45. Both stopped short of the crossing. The recovered version sampled closer to the edge with the same 128 × 64-pixel Ampcor window, an 8-pixel search in each direction, and steps of 32 range by 12 azimuth pixels. It applied no extra Ampcor margin or median filter. Real image support was checked in each patch before using a match. The same configuration and quality rules were used for the Track 21 event and all surviving controls. The worse crossing endpoint had a match-fit standard deviation of 17 cm in range and 80 cm in azimuth. Those are per-endpoint fit measurements. The published Track 21 grid had no valid crossing difference at its nominal sampling origin. Shifting the sampling origin by half a cell gave +40 cm in range and +1.32 m in azimuth. The range sign changed between the published and local results. The local configuration was chosen after diagnosing the coverage gaps, so independent validation should use a fixed recipe.

In Xu et al.’s published products, combining both tracks increased nominal-grid coverage across the 2,603 sampled Türkiye route positions to 2,218 (85.2%) in range and 2,091 (80.3%) in azimuth. Track 21 added 1,065 range positions and 1,026 azimuth positions beyond Track 14. Coverage requires two usable endpoints and uses the published fit quality rasters. The historical-control analysis applies to the Şekeroba pilot only. [Xu et al. methods](https://www.nature.com/articles/s43247-023-01030-x) · [Published grids](https://zenodo.org/records/10040732)

The Track 21 crossing is a candidate for inspection review based on a ground-motion anomaly. Other nearby positions exceeded their bands too. The offsets do not quantify displacement of the rails, and the pilot lacks inspection outcomes for neighboring clear sections to measure how reliably it would prioritize damage.

The ASF scene inventories pin the VV inputs, and the raw runs use ESA precise orbits. Use the input and ISCE2 runners first with their default arguments and then with the extended-pair option. With the aligned scenes available, run the Track 21 edge script in the ISCE2 environment, then rerun the analysis script in the project environment. The rejected alignment is expected to remain absent from the local comparison.

Four-panel screening plot (`outputs/sekeroba_pilot/radar_14_21_edge_controls.png`) · Position-level screening bands (`outputs/sekeroba_pilot/radar_14_21_edge_controls.csv`) · Pair-level measurements (`outputs/sekeroba_pilot/radar_14_21_edge_measurements.csv`) · Historical replay (`outputs/sekeroba_pilot/radar_14_21_control_replay.csv`) · Published route coverage (`outputs/sekeroba_pilot/radar_14_21_published_route_coverage.csv`)

[Initial ASF inventory](../../ml/inspector/manifests/asf_radar_control_scenes.geojson) · [Extended ASF inventory](../../ml/inspector/manifests/asf_radar_extended_scenes.geojson) · [Selected extended pairs](../../ml/inspector/manifests/asf_radar_extended_pairs.json) · [Input fetcher](../../ml/inspector/fetch_sekeroba_radar_inputs.py) · [ISCE2 runner](../../ml/inspector/run_sekeroba_radar_controls.py) · [Track 21 edge matching](../../ml/inspector/sekeroba_track21_edge_offsets.py) · [Analysis script](../../ml/inspector/sekeroba_radar_controls.py)

### Matching settings and range-correction sensitivity

Track 14 was rerun with the Track 21 small-margin matcher for the event and ten controls. Both tracks use the 128 × 64-pixel amplitude window, ±8-pixel search, 32 × 12-pixel steps, no extra margin, no median filtering, and the same valid-window checks. The crops follow their respective swaths. The per-track SNR thresholds remain as in the earlier comparison. Track 14 recovered 43/45 range comparisons and 45/45 azimuth comparisons. Track 21 retained 37/45 in both directions.

With the updated matcher and before geophysical corrections, Track 14 range moved from −3.6 to −40.0 cm. Its historical screening limit widened from 3.6 to 41.4 cm. The new event reading was larger than every Track 14 control at the crossing and still within the IQR band. The Track 14 azimuth magnitude increased from 22 to 88 cm, and its screening limit increased from 41 to 266 cm. Track 21 continued to exceed both crossing limits. The matched-settings run and its control bands are linked below.

PySolid evaluates the tide at the ASF scene midpoint, interpolating the east, north and up components to the railway endpoints and projecting them into slant range with local radar incidence and published track heading. Each pair correction subtracts the secondary-minus-reference modeled range change at the north endpoint minus the same change at the south endpoint. At the crossing, tide correction changed the Track 14 event difference by 0.029 mm and the Track 21 difference by 0.006 mm. The same correction was applied to controls before rebuilding the screening bands. Xu et al. applied the tide and atmospheric corrections to range. The azimuth series retains the measured offsets. [Xu et al. methods](https://www.nature.com/articles/s43247-023-01030-x) · [PySolid](https://github.com/insarlab/PySolid)

Matched settings plot (`outputs/sekeroba_pilot/radar_14_21_matched_controls.png`) · Tide-corrected plot (`outputs/sekeroba_pilot/radar_14_21_set_only_controls.png`) · Tide adjustments (`outputs/sekeroba_pilot/radar_14_21_set_only_adjustments.csv`)

The atmospheric sensitivity used 36 hourly ERA5 profiles from Earthmover’s public pressure-level archive. The local model interpolates geopotential, temperature and specific humidity horizontally, evaluates hydrostatic and integrated wet delay above the Copernicus DEM elevation, then maps the delay into slant range with local incidence. It uses 13 pressure levels and the nearest ERA5 hour. This reproduces the two physical corrections as a local sensitivity test. The paper used PyAPS for its regional atmosphere processing. [Public ERA5 archive](https://registry.opendata.aws/earthmover-era5/)

| View at the crossing | Matched settings before correction | After both corrections | Updated screening limit | Exceeds limit |
|---|---:|---:|---:|---|
| Track 14 range | −40.039 cm | −40.032 cm | ±41.352 cm | No |
| Track 14 azimuth | −87.9 cm | −87.9 cm | ±266.4 cm | No |
| Track 21 range | −29.120 cm | −29.135 cm | ±9.053 cm | Yes |
| Track 21 azimuth | +131.8 cm | +131.8 cm | ±98.9 cm | Yes |

The tables retain extra digits to show the modeled correction size. The combined changes at the crossing were +0.07 mm for Track 14 and −0.16 mm for Track 21. Across all event and control endpoint differences, the largest atmospheric adjustment was 0.73 mm and the largest tide adjustment was approximately 0.03 mm. One Track 21 range position 1.2 km south of the crossing switched to just above the IQR limit, by 0.36 mm, and remained inside the range of observed controls. Matching settings drove the substantive changes in this pilot.

To reproduce, run the [Ampcor runner](../../ml/inspector/sekeroba_track21_edge_offsets.py) in ISCE2 with the Track 14 option and generate the matched data with the [control analysis](../../ml/inspector/sekeroba_radar_controls.py) and its matched option. Run the [ERA5 fetcher](../../ml/inspector/fetch_sekeroba_era5.py) with Python 3.13, Icechunk 2, Xarray, Zarr and the pcodec codec. Run the [correction analysis](../../ml/inspector/sekeroba_radar_corrections.py) in the RailWatch environment with PySolid installed and enable its ERA5 option.

Corrected four-panel plot (`outputs/sekeroba_pilot/radar_14_21_era5_set_controls.png`) · Corrected screening bands (`outputs/sekeroba_pilot/radar_14_21_era5_set_controls.csv`) · Atmospheric and tide adjustments by pair (`outputs/sekeroba_pilot/radar_14_21_era5_set_adjustments.csv`)

### Historical bands for radar brightness and phase consistency

The experiment compares each earthquake pair against the same ten planned 12-day controls per track used for radar range tracking. The plots use a green band from Q1 − 1.5 × IQR to Q3 + 1.5 × IQR, bounded by the range of each metric, with at least eight usable controls at a position. They show empirical screening bands with no fixed confidence level. The blue line is the earthquake pair and the dotted line marks the documented crossing.

**Phase consistency.** Interferometric coherence estimates how consistently the complex radar signals match between acquisitions, on a scale from zero to one. We use the coregistered VV SLCs from ASF, apply the ISCE2 burst range-offset phase flattening, and estimate normalized complex correlation over an 11 × 61 radar-pixel neighborhood at each of the 45 route positions. A window requires at least 80% valid samples. Ten controls were usable at every point for each track. The Track 21 pair from 10–22 January 2022 failed alignment and was replaced with 25 October–6 November 2022, a 12-day gap between existing controls. The replacement shares endpoint acquisitions with its neighboring pairs. The ISCE2 runner reproduces it with the coherence-replacement option.

| Phase consistency | Event at crossing | Historical band | Below band along the pilot |
|---|---:|---:|---:|
| Track 14 | 0.042 | 0.361–0.854 | 26/45 |
| Track 21 | 0.030 | 0.413–0.790 | 44/45 |

Both event values are smaller than the smallest historical crossing value. The existing LiCSAR event product gives about 0.035 on both tracks at the crossing. This independently processed archive provides a check on the scale of the low coherence from the same acquisitions. The drop is widespread, particularly on Track 21. It identifies where phase-based displacement is likely unreliable and where other evidence is needed. The experiment lacks the field outcomes needed to attribute these flags to damaged track.

Phase consistency plot (`outputs/sekeroba_pilot/radar_coherence_controls.png`) · Phase consistency bands (`outputs/sekeroba_pilot/radar_coherence_controls.csv`) · Pair measurements (`outputs/sekeroba_pilot/radar_coherence_control_measurements.csv`)

**Brightness change.** Planetary Computer Sentinel-1 RTC VV and VH were sampled on the same 10 m projected grid for both tracks. For each of the 45 centers, the value is the median absolute pixel-level change in dB over a 500 m railway section with a 120 m buffer. Sections require at least 80% valid pixel support. All ten historical pairs were usable in each of the four views at all 45 positions. Adjacent Track 21 RTC slices were mosaicked, giving priority to the slice covering the crossing.

| Brightness view | Event at crossing | Historical band | Above band along the pilot |
|---|---:|---:|---:|
| Track 14 VV | 1.64 dB | 0.49–2.32 dB | 0/45 |
| Track 14 VH | 1.77 dB | 0.83–2.03 dB | 0/45 |
| Track 21 VV | 2.35 dB | 0.85–2.52 dB | 4/45 |
| Track 21 VH | 2.14 dB | 1.45–1.96 dB | 20/45 |

Track 21 VH provides a second cue at the crossing alongside the earlier range and azimuth offsets. Its brightness exceeds the band along many nearby sections, and the phase consistency loss is more widespread still. The brightness metric measures how much radar return changed and can respond to changes in vegetation, moisture or surface structure. These satellite cues support inspection review in combination. The experiment cannot establish which neighboring stretches were damaged.

Brightness plot (`outputs/sekeroba_pilot/radar_brightness_controls.png`) · Brightness bands (`outputs/sekeroba_pilot/radar_brightness_controls.csv`) · Pair measurements (`outputs/sekeroba_pilot/radar_brightness_control_measurements.csv`) · [RTC item IDs and assets](../../ml/inspector/manifests/rtc_historical_sources.json) · [Fetch script](../../ml/inspector/fetch_sekeroba_rtc_controls.py) · [Analysis script](../../ml/inspector/sekeroba_radar_context_controls.py)
