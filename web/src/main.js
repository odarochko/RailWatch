import './base.js';
import { loadInspectorReport } from './inspector-data.js';
import { initBaseline, initHeroMap, initImplementation } from './implementation.js';
import { corridorContext, initCrossingFacts } from './inspector.js';
import { initPlaces } from './places.js';

// The Türkiye briefing used to live on this page. Old links still land on it.
const MOVED = { '#footprint': './turkiye.html#footprint', '#inspection': './turkiye.html#inspection', '#field': './turkiye.html#field', '#places': '#examples' };
const moved = MOVED[window.location.hash];
if (moved) window.location.replace(moved);

async function start() {
  document.documentElement.classList.add('has-js');
  // The examples list stands on its own, so a slow monitor never holds the page back.
  initPlaces().catch((error) => console.warn(error.message));
  // The overview borrows the Türkiye example for its picture and its demonstrations.
  const report = await loadInspectorReport();
  const corridor = corridorContext(report);
  initHeroMap(report, corridor);
  initImplementation(report, corridor);
  initBaseline(report, corridor);
  await initCrossingFacts(report, corridor);
}

// The page stays readable as a static report if its datasets fail to load.
start().catch((error) => {
  document.documentElement.classList.add('data-failed');
  console.warn(error.message);
});
