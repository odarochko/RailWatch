import L from 'leaflet';
import { createStore, el } from './charts.js';
import { calmMap, quietScrollZoom, satelliteTiles } from './map-kit.js';
import { createSelection, drawView, loadCaseView, mainCharts, ruleControl, STRIP_HOW, stretchCards, stretchTable, stripKey, stripReadout, trackStrip } from './viewer.js';

/** Documented damage for a page, written as `track:metres:lat:lon:label` in `data-mark`. */
function marksFrom(text) {
  return (text ?? '').split('|').filter(Boolean).map((part) => {
    const [track, atM, lat, lon, label] = part.split(':');
    return { track, atM: Number(atM), latLng: [Number(lat), Number(lon)], label };
  });
}

/**
 * The screening section of an example page: the selection rule with its
 * slider, the list on a satellite map, the line as a strip and the top of
 * the list as cards, all linked. A click on a column, a card or a stretch on
 * the map holds that stretch and brings the map to it.
 */
export async function initCase(root = document.querySelector('[data-case]')) {
  if (!root) return;
  const view = await loadCaseView(root.dataset.case, { route: root.dataset.route, anchors: root.dataset.anchors, marks: marksFrom(root.dataset.mark) });
  const selection = createSelection(view);
  const hover = createStore(null);
  const selected = createStore(null);

  const host = root.querySelector('#case-map');
  const map = L.map(host, { ...calmMap, zoomSnap: 0.25, maxZoom: 17 });
  satelliteTiles().addTo(map);
  quietScrollZoom(map);
  const drawn = drawView(map, view, { selection, hover, pin: selected });
  const fit = () => map.fitBounds(drawn.bounds.pad(0.08));
  fit();
  new ResizeObserver(() => map.invalidateSize()).observe(host);

  selected.subscribe((key) => {
    const bounds = key ? drawn.boundsOf(key) : null;
    if (bounds) map.flyToBounds(bounds.pad(2.2), { maxZoom: 15.5, duration: 0.6 }); else fit();
  });
  const onSelect = (stretch) => selected.set(stretch?.key ?? null);

  root.querySelector('#case-rule').replaceChildren(ruleControl(view, selection));

  const chartHost = root.querySelector('#case-score');
  const charts = mainCharts(view);
  const maxLengthM = Math.max(...charts.map((chart) => chart.lengthM));
  // Several tracks share one scale and scroll in a box of their own, so the map stays beside them.
  const tracks = el('div', `case-tracks${charts.length > 2 ? ' is-many' : ''}`);
  chartHost.replaceChildren(el('p', 'strip-how', STRIP_HOW), stripKey(view), tracks);
  if (charts.length > 2) tracks.before(el('p', 'small', `${charts.length} tracks, drawn to one scale. Scroll the box to see them all.`));
  charts.forEach((chart) => trackStrip(tracks, chart, { view, selection, hover, pin: selected, maxLengthM }));
  const skipped = view.charts.length - charts.length;
  if (skipped > 0) chartHost.append(el('p', 'small', `${skipped} short side ${skipped === 1 ? 'track is' : 'tracks are'} not drawn. Nothing on ${skipped === 1 ? 'it' : 'them'} stood out.`));

  root.querySelector('#case-readout').replaceChildren(stripReadout(view, { selection, hover, pin: selected }));

  stretchCards(root.querySelector('#case-stretches'), { selection, selected, onSelect, top: Number(root.dataset.top) || 3 });
  const all = root.querySelector('#case-all');
  if (all) {
    const fill = () => {
      const { stretches } = selection.get();
      all.hidden = stretches.length <= (Number(root.dataset.top) || 3);
      all.querySelector('summary').textContent = `All ${stretches.length} stretches on the list`;
      all.querySelector('.table-scroll').replaceChildren(stretchTable(stretches));
    };
    selection.subscribe(fill);
    fill();
  }
  root.querySelectorAll('[data-water-key]').forEach((node) => { node.hidden = view.leads.length === 0; });
}
