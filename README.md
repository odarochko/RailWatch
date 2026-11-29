# RailWatch

RailWatch is a project for the **12th CASSINI Hackathon**, under Challenge #2, Space-enabled crisis response and civil resilience.

The project explores whether Copernicus Sentinel-1 observations can help railway operators prioritize inspections after an earthquake. The goal is to combine satellite measurements of ground movement with railway geometry and seismic context, then present candidate inspection locations with the supporting evidence and gaps in coverage.

## Project layout

- `ml/` holds the Python environment and will house geospatial processing and analysis.
- `ml/catalog/` builds the field damage catalog shown on the site. `python build_catalog.py OUT_DIR` reproduces the published CSV and GeoJSON.
- `web/` holds the project site and interactive inspection briefing published on GitHub Pages.
- `docs/` is reserved for project notes and research.

## Environments

Use Python 3.11 and uv for the analysis workspace. From the repository root, run:

```sh
cd ml
uv sync
```

This creates `ml/.venv`. Add analysis dependencies as needed with `uv add`.

The web workspace uses Node.js 24 and Vite, matching BogSignal. From the repository root, run:

```sh
cd web
nvm use
npm ci
```

Run `npm run dev` to preview the site and `npm run build` to build it into `web/dist/`. The site has six pages:

- `web/index.html` is the overview, written as a short pitch: a small title, how it works in three pictures, the examples in four countries, and the methodology in tabs (a walkthrough of one earthquake, how the list is made, what was tested, monitoring between disasters, and limits).
- `web/turkiye.html` is the Türkiye 2023 earthquake example: a regional map of shaking, railways and field records, the Şekeroba inspection briefing with charts linked to the route map, and the field check.
- `web/croatia.html` is the Croatia 2020 earthquake example at Sisak. It shows the list from the shared rule first, then the first version's briefing, which read ground movement alone and missed the bridge.
- `web/greece.html`, `web/storm-daniel.html` and `web/ahr-valley.html` are the Greece 2021 earthquake, Greece 2023 flood and Germany 2021 flood examples.

Every example is shown through one viewer, `web/src/viewer.js`: the line as a strip with a column for each 500 m stretch and a block for each 100 m spot, a readout in words for the stretch that is pointed at or clicked, a selection rule with an adjustable threshold, and the listed stretches on a satellite map and as cards. On the overview a pin or a chip switches the viewer between examples. The four examples screened with the shared rule read `unified-reaches.csv` and `review-reaches.geojson` from `web/public/petrinja/`, `thessaly/`, `daniel/` and `ahr/`, so they follow those tables when they change. Türkiye is adapted from its own data pack in `web/public/data/sekeroba/`. The field damage catalog is in `web/public/data/catalog/`. `web/public/gallery/` holds web-sized crops of the report figures. `web/public/data/monitor/` holds a saved copy of the pass-by-pass readings shown under "Between disasters", which the page refreshes from the live monitor at `tey-33.github.io/railwatch` when it can. Map tiles come from Esri's Dark Gray Canvas and the EOX Sentinel-2 cloudless mosaic, which need no API key. The Pages workflow in `.github/workflows/pages.yml` publishes builds from `main` when the repository uses GitHub Actions as its Pages source. See [the app handoff](docs/inspector-app-handoff.md) for the dataset contract.

See [Reproduce the inspector report](docs/reproduce-inspector-report.md) for the analysis commands and asset export. The [research reports](docs/research/README.md) document the measurements, validation cases, and wider coverage audits.
