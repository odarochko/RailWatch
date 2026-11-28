# RailWatch

RailWatch is a project for the **12th CASSINI Hackathon**, under Challenge #2, Space-enabled crisis response and civil resilience.

The project explores whether Copernicus Sentinel-1 observations can help railway operators prioritize inspections after an earthquake. The goal is to combine satellite measurements of ground movement with railway geometry and seismic context, then present candidate inspection locations with the supporting evidence and gaps in coverage.

## Project layout

- `ml/` holds the Python environment and will house geospatial processing and analysis.
- `web/` will host the inspection interface on GitHub Pages.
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

Once an `index.html` is added, `npm run dev` starts the local server and `npm run build` writes the static site to `web/dist/` for GitHub Pages. The Vite build uses relative asset paths so the site can be served under the repository URL. Add the Pages deployment workflow when the first page is ready.
