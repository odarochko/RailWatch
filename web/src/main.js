import '@fontsource/barlow/400.css';
import '@fontsource/barlow/500.css';
import '@fontsource/barlow/600.css';
import '@fontsource/barlow-condensed/600.css';
import '@fontsource/barlow-condensed/700.css';
import '@fontsource/ibm-plex-mono/400.css';
import '@fontsource/ibm-plex-mono/500.css';
import 'leaflet/dist/leaflet.css';
import './style.css';
import { loadInspectorReport } from './inspector-data.js';
import { initBaseline, initHeroMap, initImplementation } from './implementation.js';
import { initInspector } from './inspector.js';
import { initPlaces } from './places.js';
import { initRegionalMap } from './regional-map.js';

const catalogUrl = new URL(
  `${import.meta.env.BASE_URL}data/catalog/railwatch_damage_catalog.geojson`, document.baseURI,
);

async function start() {
  document.documentElement.classList.add('has-js');
  // The places list stands on its own, so a slow monitor never holds the briefing back.
  initPlaces().catch((error) => console.warn(error.message));
  const report = await loadInspectorReport();
  const corridor = initInspector(report);
  initHeroMap(report, corridor);
  initImplementation(report, corridor);
  initBaseline(report, corridor);
  await initRegionalMap(report, catalogUrl);
}

// The page stays readable as a static report if its datasets fail to load.
start().catch((error) => {
  document.documentElement.classList.add('data-failed');
  console.warn(error.message);
});
