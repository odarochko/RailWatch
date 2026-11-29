import { createStore, el, panelChart } from './charts.js';
import { createSelection, STRIP_HOW, stripKey, stripReadout, trackStrip } from './viewer.js';

/** Three of the measurements behind the list, named for readers new to radar. */
const MEASUREMENTS = [
  ['Track 14 coherence', 'How steady the radar signal stayed'],
  ['Track 21 range', 'Ground shift towards or away from the satellite'],
  ['Track 21 VH', 'Change in radar brightness'],
];

export function initTour({ panels, lengthM }, view) {
  const plots = document.querySelector('#tour-plots');
  const strip = document.querySelector('#tour-strip');
  if (!plots || !strip) return;
  const shared = { segments: [], lengthM, cursor: createStore(null), pin: createStore(null), selected: createStore(null) };
  plots.replaceChildren(...MEASUREMENTS.map(([title, plain]) => {
    const host = el('div');
    const { points } = panels.get(title);
    const read = points.filter((point) => point.event !== null).length;
    const summary = `${points.filter((point) => point.flagged).length} of ${read} spots unusual${read < points.length ? ` · ${points.length - read} without a reading` : ''}`;
    panelChart(host, { ...panels.get(title), title: plain }, { ...shared, height: 114, summary });
    return host;
  }));
  // The strip keeps its own pointer: sharing one with the plots moved the page under the reader.
  const linked = { view, selection: createSelection(view), hover: createStore(null), pin: createStore(null) };
  strip.replaceChildren(el('p', 'strip-how', STRIP_HOW), stripKey(view));
  trackStrip(strip, view.charts[0], linked);
  strip.append(stripReadout(view, linked));
}
