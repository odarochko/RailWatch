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

Run `npm run dev` to preview the site and `npm run build` to build it into `web/dist/`. The site has five pages:

- `web/index.html` is the overview. It presents RailWatch as a tool for railway companies after any earthquake: the pitch, pictograms of how earthquakes damage track, a three-picture explanation for readers new to radar, a diagram of what goes in and comes out, one real earthquake walked through with its plots, the examples by country with a map, an interactive demonstration of each processing step, and a summary of the research reports.
- `web/turkiye.html` is the Türkiye 2023 example: a regional map of shaking, railways and field records, the Şekeroba inspection briefing with charts linked to the route map, and the field check.
- `web/croatia.html` is the Croatia 2020 example, the interactive briefing for the Petrinja earthquake at Sisak. It reads the tables in `web/public/petrinja/` directly, so it follows them when they change.
- `web/greece.html` is the Greece 2021 example, built from the figures and tables of the Thessaly screening report in `web/public/thessaly/`.
- `web/new-zealand.html` is the New Zealand 2016 case study, written from the Kaikōura research report.

The overview borrows the Türkiye data for its opening picture, its walkthrough and its step demonstrations. The Türkiye example data is in `web/public/data/sekeroba/` and the field damage catalog in `web/public/data/catalog/`. `web/public/gallery/` holds web-sized crops of the report figures, used for the example cards and the Greece page. `web/public/data/monitor/` holds a saved copy of the pass-by-pass readings shown under "Between earthquakes", which the page refreshes from the live monitor at `tey-33.github.io/railwatch` when it can. Map tiles come from Esri's Dark Gray Canvas and the EOX Sentinel-2 cloudless mosaic, which need no API key. The Pages workflow in `.github/workflows/pages.yml` publishes builds from `main` when the repository uses GitHub Actions as its Pages source. See [the app handoff](docs/inspector-app-handoff.md) for the dataset contract.

See [Reproduce the inspector report](docs/reproduce-inspector-report.md) for the analysis commands and asset export. The [research reports](docs/research/README.md) document the measurements, validation cases, and wider coverage audits.
