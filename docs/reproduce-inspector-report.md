# Reproduce the Şekeroba inspector report

Run the Python commands from `ml/` with Python 3.11 and the locked dependencies.

```sh
uv sync --locked
export MPLBACKEND=Agg
export PYTHONPATH="$PWD/src"
```

By default the case root is `ml/`. To reuse an existing measurement cache, set
`RAILWATCH_CASE_ROOT` to its absolute path. Only the data layout matters. The
scripts and the dependency lock are in this checkout. Keep raw archives, working
rasters and Earthdata credentials outside version control.

## Use the local report checkpoint

The Cassini working copy can hold a separate, Git-ignored case checkpoint under
`ml/data/` and `ml/outputs/`. It contains the report's saved Şekeroba measurements,
map inputs, and selected archived audit results. Its local checksum inventory
is at `ml/data/workspace-checkpoint.json`.

With the checkpoint installed and no case-root or output overrides set, run
these from `ml/`:

```sh
.venv/bin/python export_inspector_report.py --out output/sekeroba-web.zip
.venv/bin/python -m railwatch.replay configs/replay/sekeroba.json \
  --root . --out outputs/historical_replay/sekeroba
```

Use the original research workspace as the data root for fresh Larissa and
regional coverage reruns. Full radar reprocessing uses separately installed
software and the raw scenes and processing caches listed below.

## Regenerate the six figures and browser data

If you already have the four measurement tables, skip directly to the exporter.

```sh
.venv/bin/python export_inspector_report.py \
  --source "$RAILWATCH_CASE_ROOT" --out output/sekeroba-web.zip
```

Omit `--source` to use `ml/`. The pinned Şekeroba rail alignment ships with the code. The ZIP contains `data/sekeroba/` and `figures/`
ready for `web/public/`. It takes the following inputs from the case root.

| Relative path | What it contains |
|---|---|
| `outputs/sekeroba_pilot/optical_iqr_controls.csv` | Optical event line and historical bands |
| `outputs/sekeroba_pilot/radar_14_21_era5_set_controls.csv` | Range and azimuth event offsets and bands |
| `outputs/sekeroba_pilot/radar_brightness_controls.csv` | VV/VH brightness event and bands |
| `outputs/sekeroba_pilot/radar_coherence_controls.csv` | Interferometric coherence event and bands |
| `data/raw/sekeroba_pilot/us6000{jllz,jlqa}_shakemap.xml` | The two USGS intensity grids |
| `data/raw/sekeroba_pilot/brief_2023-01-25_{red,green,blue}.tif` | Pre-earthquake Sentinel-2 image |
| `data/work/inspector_brief/{background_source.json,countries.zip,region_rail.json}` | Sentinel-2 source metadata, Natural Earth boundaries and OSM rail network |

Set `RAILWATCH_REPORT_OUTPUT` to direct measurement outputs to another directory.
Set `RAILWATCH_FIGURE_DIR` to save figures separately from map input assets.
The exporter applies the track-wide selection rule to the regenerated bands.
The web report uses fixed narrative copy and numbers in its HTML. Review that copy
if you update the inputs or screening rule.

For map input preparation, use `inspector/prepare_report_assets.py --basemaps`.
To rebuild the regional network from the same Türkiye and Syria OSM extracts, run
`uv sync --locked --extra regional` and pass both PBFs with `--rail-pbf`.
Keep [OpenStreetMap attribution and licensing](https://www.openstreetmap.org/copyright)
with map derivatives. The Turkey extract used in the example was the 1 January
2023 snapshot. Reusing the saved rail layer preserves that example's coverage.

## Regenerate the measurement tables

From an existing cache with the optical crops, RTC crops, ISCE2 alignment and
offset products, and downloaded ERA5 profiles, run the following.

```sh
.venv/bin/python inspector/sekeroba_optical_controls_broad.py
.venv/bin/python inspector/sekeroba_radar_controls.py
.venv/bin/python inspector/sekeroba_radar_corrections.py --era5
.venv/bin/python inspector/sekeroba_radar_context_controls.py
```

The radar corrections use precise scene times, terrain, tide projections and
pressure-level ERA5 data. Put Xu et al.'s two range and two azimuth product
directories under `data/raw/sekeroba_pilot/published_radar/` or point
`RAILWATCH_PUBLISHED_RADAR` to the directory containing them. See the
[published range and azimuth products](https://zenodo.org/records/10040732).

## Prepare raw inputs

- `fetch_sekeroba_pilot.py` retrieves the event optical crops, elevation and
  ShakeMaps. `sekeroba_optical_controls_broad.py --fetch` retrieves the pinned
  historical optical crops and runs the measurement.
- `fetch_sekeroba_rtc_controls.py` retrieves the pinned Track 14 and 21 RTC VV/VH
  crops. Its `--discover` option re-queries the catalog.
- Set `EDL_TOKEN_FILE` to a local Earthdata token file. Run
  `fetch_sekeroba_slc.py` for the two Track 14 event scenes, then
  `fetch_sekeroba_radar_inputs.py` with default settings and again with
  `--extended` for the remaining SLC pairs. Supply the [ESA precise orbit files](https://step.esa.int/auxdata/orbits/Sentinel-1/POEORB/S1A/)
  in `data/raw/sekeroba_pilot/orbits/`.
- Install ISCE2 2.6.5 with its GDAL bindings in a separate environment. Set
  `ISCE2_ENV` to the absolute path to that environment. Use its Python to run
  `run_sekeroba_radar_controls.py` with default settings, then with `--extended`.
  The 10–22 January 2022 Track 21 control failed the alignment criterion in the
  original run. Process the additional coherence control with
  `--coherence-replacement`, then run `sekeroba_track21_edge_offsets.py --track 14`
  and again with `--track 21` to produce the matched offsets.
- `fetch_sekeroba_era5.py` uses a separate Python 3.13 environment with Icechunk 2,
  Xarray, Zarr and `numcodecs[pcodec]`. Run it after generating the matched
  measurements. It fetches the 36 pressure profiles used by the range correction.

The published example uses overlapping 500 m comparisons. Bands describe
historical observations and have no fixed confidence level. Verification against
the saved imagery and processing cache covers the measurements and export. A
fresh ASF download and full ISCE2 run are separate steps.
