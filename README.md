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

Run `npm run dev` to preview the site and `npm run build` to build it into `web/dist/`. The page opens with the pitch, the result on a satellite image and a three-picture explanation for readers new to radar. Below that it has a map of the places where RailWatch has run, a regional map of shaking, railways and field records, the Şekeroba inspection briefing with charts linked to the route map, an interactive demonstration of each processing step, and a summary of the research reports. A second page, `web/croatia.html`, is the interactive briefing for the Petrinja 2020 earthquake at Sisak. It reads the tables in `web/public/petrinja/` directly, so it follows them when they change. The Türkiye example data is in `web/public/data/sekeroba/` and the field damage catalog in `web/public/data/catalog/`. Map tiles come from Esri's Dark Gray Canvas and the EOX Sentinel-2 cloudless mosaic, which need no API key. The places map also reads the list of monitored railways from the live monitor at `tey-33.github.io/railwatch` and falls back to a built-in list. The Pages workflow in `.github/workflows/pages.yml` publishes builds from `main` when the repository uses GitHub Actions as its Pages source. See [the app handoff](docs/inspector-app-handoff.md) for the dataset contract.

See [Reproduce the inspector report](docs/reproduce-inspector-report.md) for the analysis commands and asset export. The [research reports](docs/research/README.md) document the measurements, validation cases, and wider coverage audits.
