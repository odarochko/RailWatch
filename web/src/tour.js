import { createStore, el, panelChart, ruleStrip } from './charts.js';

/** The rule's three measurements, named for readers new to radar. */
const MEASUREMENTS = [
  ['Track 21 range', 'Ground shift towards or away from the satellite'],
  ['Track 21 azimuth', 'Ground shift along the satellite’s path'],
  ['Track 21 VH', 'Change in radar brightness'],
];

/**
 * The same three measurements as row names beside a strip, and the room
 * those names need. The overview uses them in place of the radar terms.
 */
export const PLAIN_ROWS = { labels: ['Towards', 'Along', 'Brightness'], left: 80 };

/**
 * The overview's worked example: the rule's three measurements and the rule
 * itself, drawn from the published Türkiye corridor data. The three plots
 * share one cursor. The strip keeps its own: a cursor shared between two
 * cards moved the page under the pointer.
 */
export async function initTour(report, { panels, drivers, labels, left, lengthM }) {
  const plots = document.querySelector('#tour-plots');
  const strip = document.querySelector('#tour-strip');
  if (!plots || !strip) return;
  const stores = () => ({ cursor: createStore(null), pin: createStore(null), selected: createStore(null) });
  const shared = { segments: report.segments.features, lengthM, ...stores() };

  plots.replaceChildren(...MEASUREMENTS.map(([title, plain]) => {
    const host = el('div');
    panelChart(host, { ...panels.get(title), title: plain }, { ...shared, height: 114 });
    return host;
  }));

  // The documented crossing is marked once the field layer has loaded.
  const crossing = await report.loadFieldComparison()
    .then((field) => field.features[0].properties.chainage_m)
    .catch(() => null);
  ruleStrip(strip, { drivers, labels, left, ...shared, ...stores(), crossing });
}
