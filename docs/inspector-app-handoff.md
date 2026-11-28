# Şekeroba inspector app handoff

The example data ships in the repository. To replace it with a fresh data ZIP, unzip that archive inside `web/public/` so the manifest is at
`web/public/data/sekeroba/manifest.json`. Run the Vite project from `web/` once the
app entry point is in place. Import `loadInspectorReport` from `web/src/inspector-data.js`.
It uses Vite’s base path so the same data URLs work locally and under a GitHub Pages repository path.

Use the PDF as the editorial reference and present the sections in this order.

1. **Regional context.** Draw `shaking.geojson` (6, 7 and 8 denote MMI VI, VII and VIII or greater)
   with `regional-rail.geojson` and the assessment polygon in `local-route.geojson`.
   The bundled regional preview is available as a static fallback. Only the outlined
   4.4 km route has local analysis.
2. **Satellite map.** Load `satellite.webp` as a Web Mercator image overlay with the
   manifest’s `leaflet_bounds` in latitude/longitude order. Draw the assessed railway
   and segments A–C on top. All GeoJSON coordinates use longitude/latitude order.
3. **Inspection summary.** Read the segment limits, lengths and evidence counts from
   `segments.geojson`. Use metres from the south end to link map selections and charts.
4. **Evidence.** `evidence.json` has twelve chart panels. Plot `event` as a line and
   `lower`–`upper` as the historical band. A null value is a gap. Preserve it as a gap
   in the chart. `controls` and `flagged` can appear in tooltips. The band describes
   historical variation and has no fixed confidence level. `samples.geojson`
   links each 100 m chainage to a point on the route.
5. **Field comparison.** Load the crossing layer only in this section. It links to the
   İTÜ photograph (Fig. 1.13). The archive points to the original figure rather than embedding it.
   Use the supplied PDF internally as the reference for the wording and layout.

The screen is retrospective. Field outcomes outside the documented location are unknown,
and the app should present the highlighted segments as proposals for field inspection.
Keep the source credits in the manifest visible on the maps, including the OpenStreetMap
attribution and licence link. Use the site’s own deployment workflow when the frontend is ready.

## Rebuild the pack

Run the exporter with the research checkout’s existing geospatial Python environment.
It reads the verified report inputs and assets from that checkout. The pack contains
no tokens, raw satellite scenes or processing caches.

```sh
../RailWatch/.venv/bin/python ml/export_inspector_report.py \
  --source ../RailWatch --out ../RailWatch/output/railwatch-sekeroba-pages-data.zip
```
