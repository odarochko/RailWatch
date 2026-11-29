import L from 'leaflet';
import { createStore, el, svgEl } from './charts.js';

/**
 * One way of showing every example. An example is reduced to a `view`: the
 * line, a score for each piece of it, any documented damage, and a selection
 * rule with one adjustable threshold. The same chart, map layers, slider and
 * cards draw all of them, whichever rule produced the list.
 */

const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const FAMILY = { surface_change: 'The surface changed', ground_motion: 'The ground moved' };
const UNDECIDED = 'insufficient_local_context';

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];
    if (quoted) {
      if (char === '"' && text[i + 1] === '"') { cell += '"'; i += 1; } else if (char === '"') quoted = false; else cell += char;
    } else if (char === '"') quoted = true;
    else if (char === ',') { row.push(cell); cell = ''; } else if (char === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; } else if (char !== '\r') cell += char;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const [header, ...body] = rows;
  return body.filter((cells) => cells.length === header.length)
    .map((cells) => Object.fromEntries(header.map((name, index) => [name, cells[index]])));
}

const km = (metres) => (metres / 1000).toFixed(2);
const kmRange = (startM, endM) => `km ${km(startM)}–${km(endM)}`;
const whole = (value) => Math.round(Number(value));
const between = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
const beyond = (from, to) => [2 * to[0] - from[0], 2 * to[1] - from[1]];
const lineStrings = (geojson) => (geojson.features ?? [geojson]).flatMap(({ geometry }) => (
  geometry?.type === 'LineString' ? [geometry.coordinates] : geometry?.type === 'MultiLineString' ? geometry.coordinates : []
)).map((part) => part.map(([lon, lat]) => [lat, lon]));

/** Metres east and north of a reference latitude, good enough over a few kilometres. */
const flat = ([lat, lon], lat0) => [lon * Math.cos((lat0 * Math.PI) / 180) * 111320, lat * 110540];

/**
 * The piece of a drawn line that lies within `reach` metres either side of
 * the point on it nearest to `centre`. Returns null when the line is further
 * away than a stretch could be.
 */
function cutAround(lines, centre, reach) {
  const here = flat(centre, centre[0]);
  let best = null;
  lines.forEach((line) => {
    const points = line.map((point) => flat(point, centre[0]));
    let run = 0;
    for (let i = 1; i < points.length; i += 1) {
      const [ax, ay] = points[i - 1];
      const dx = points[i][0] - ax;
      const dy = points[i][1] - ay;
      const length = Math.hypot(dx, dy);
      const t = length ? Math.max(0, Math.min(1, ((here[0] - ax) * dx + (here[1] - ay) * dy) / (length * length))) : 0;
      const off = Math.hypot(here[0] - ax - t * dx, here[1] - ay - t * dy);
      if (!best || off < best.off) best = { off, line, points, at: run + t * length };
      run += length;
    }
  });
  if (!best || best.off > 400) return null;
  const { line, points, at } = best;
  const out = [];
  let run = 0;
  for (let i = 1; i < points.length; i += 1) {
    const length = Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
    const from = Math.max(at - reach, run);
    const to = Math.min(at + reach, run + length);
    if (length && from <= to) {
      const mix = (d) => { const t = (d - run) / length; return [line[i - 1][0] + (line[i][0] - line[i - 1][0]) * t, line[i - 1][1] + (line[i][1] - line[i - 1][1]) * t]; };
      if (!out.length) out.push(mix(from));
      out.push(mix(to));
    }
    run += length;
  }
  return out.length > 1 ? out : null;
}

/**
 * A view of an example screened with the shared rule. Every 500 m stretch is
 * scored by how much more of it changed than the track around it, and goes on
 * the list when the score is above the threshold.
 */
export async function loadCaseView(dir, { route, anchors, marks = [] } = {}) {
  const base = new URL(`${import.meta.env.BASE_URL}${dir}/`, document.baseURI);
  async function read(file, as) {
    const response = await fetch(new URL(file, base));
    if (!response.ok) throw new Error(`RailWatch data could not load ${file} (HTTP ${response.status})`);
    return response[as]();
  }
  const [reachText, review, routeGeo, anchorText] = await Promise.all([
    read('unified-reaches.csv', 'text'), read('review-reaches.geojson', 'json'),
    route ? read(route, 'json') : null, anchors ? read(anchors, 'text') : null,
  ]);

  const exact = new Map();
  for (const { properties: p, geometry: g } of review.features ?? []) {
    if (g?.type === 'LineString') exact.set(`${p.route}:${Number(p.reach_start_m)}`, g.coordinates.map(([lon, lat]) => [lat, lon]));
  }

  let lines = [];
  if (routeGeo) lines = lineStrings(routeGeo);
  else if (anchorText) {
    const ways = new Map();
    for (const row of parseCsv(anchorText)) {
      if (!ways.has(row.way)) ways.set(row.way, []);
      ways.get(row.way).push({ km: Number(row.km), latLng: [Number(row.lat), Number(row.lon)] });
    }
    lines = [...ways.values()].map((points) => points.sort((a, b) => a.km - b.km).map((point) => point.latLng));
  }

  const rows = parseCsv(reachText);
  const published = Number(rows[0]?.fold_cutoff) || 0.35;
  const tracks = [...new Set(rows.map((row) => row.route))].sort((a, b) => Number(a) - Number(b));
  const several = tracks.length > 1;
  // The table is ranked, so file order breaks ties between equal scores.
  const pieces = rows.map((row, rank) => {
    const startM = Number(row.reach_start_m);
    const endM = Number(row.reach_end_m);
    const key = `${row.route}:${startM}`;
    const open = row.outcome === UNDECIDED;
    const unusual = whole(row.flagged_cells);
    const read = whole(row.measured_cells);
    const here = `${unusual} of ${read} spots unusual`;
    const nearby = `nearby ${whole(row.neighbor_flagged_cells)} of ${whole(row.neighbor_measured_cells)}`;
    const where = `${several ? `Track ${row.route} · ` : ''}${kmRange(startM, endM)}`;
    return {
      key, rank, track: row.route, startM, endM, open, water: row.water_lead === 'True',
      // Up to five 100 m spots in a stretch: how many gave a reading, and how many of those were unusual.
      spots: Math.max(whole(row.sample_cells), read, 1), read, unusual,
      nearRead: whole(row.neighbor_measured_cells), nearUnusual: whole(row.neighbor_flagged_cells),
      where, what: FAMILY[row.family] ?? '',
      value: open ? 0 : Math.max(0, Math.min(Number(row.contrast), 1)),
      centre: [Number(row.lat), Number(row.lon)], latLngs: exact.get(key) ?? null,
      tip: open ? `${where} · too few readings nearby to decide` : `${where} · ${here}, ${nearby}`,
      range: kmRange(startM, endM), sub: [several ? `Track ${row.route}` : null, FAMILY[row.family] ?? row.family].filter(Boolean).join(' · '),
      facts: [here, nearby],
    };
  });

  const charts = tracks.map((id) => {
    const own = pieces.filter((piece) => piece.track === id).sort((a, b) => a.startM - b.startM);
    // Only listed stretches are published with their geometry. The rest are cut from the drawn line around
    // their centre, or failing that drawn through the centres of their neighbours.
    own.forEach((piece, i) => {
      if (piece.latLngs) return;
      piece.latLngs = cutAround(lines, piece.centre, (piece.endM - piece.startM) / 2);
      if (piece.latLngs) return;
      const before = own[i - 1] && piece.startM - own[i - 1].endM < 1 ? own[i - 1].centre : null;
      const after = own[i + 1] && own[i + 1].startM - piece.endM < 1 ? own[i + 1].centre : null;
      const start = before ? between(before, piece.centre) : after ? beyond(between(piece.centre, after), piece.centre) : piece.centre;
      const end = after ? between(piece.centre, after) : before ? beyond(between(before, piece.centre), piece.centre) : piece.centre;
      piece.latLngs = [start, piece.centre, end];
    });
    return {
      id, name: several ? `Track ${id}` : '', pieces: own, lengthM: Math.max(...own.map((piece) => piece.endM)),
      marks: marks.filter((mark) => String(mark.track ?? id) === id && Number.isFinite(mark.atM)),
    };
  });

  return {
    lines, charts, pieces: new Map(pieces.map((piece) => [piece.key, piece])),
    leads: pieces.filter((piece) => piece.water).map((piece) => ({ key: piece.key, latLngs: piece.latLngs, tip: `${piece.tip.split(' · ').slice(0, -1).join(' · ')} · next to mapped flood water` })),
    marks: marks.filter((mark) => mark.latLng),
    rule: {
      min: 0.05, max: 0.95, step: 0.05, value: published,
      say: (value) => ['On the list: stretches that stand out from the track next to them by more than ', `${Math.round(value * 100)} points`, '.'],
    },
    select(value) {
      const picked = pieces.filter((piece) => !piece.open && piece.value > value + 1e-9).sort((a, b) => b.value - a.value || a.rank - b.rank);
      const letters = new Map(picked.map((piece, index) => [piece.key, LETTERS[index] ?? '']));
      return {
        value, letters,
        states: new Map(pieces.map((piece) => [piece.key, piece.open ? 'open' : letters.has(piece.key) ? 'listed' : 'below'])),
        stretches: picked.map((piece) => ({ ...piece, letter: letters.get(piece.key), tip: `${letters.get(piece.key)} · ${piece.tip}`, lengthM: piece.endM - piece.startM })),
      };
    },
  };
}

/** Load the unified Türkiye replay and its documented field location. */
export async function loadTurkiyeScreen(report) {
  const marks = await report.loadFieldComparison().then(({ features }) => features.map(({ geometry, properties }) => ({
    track: 'Şekeroba',
    atM: properties.chainage_m,
    latLng: [...geometry.coordinates].reverse(),
    label: properties.label,
  }))).catch(() => []);
  return loadCaseView('data/sekeroba', { route: 'unified-route.geojson', marks });
}

/** The current list for a view, starting from the published rule. */
export const createSelection = (view) => createStore(view.select(view.rule.value));

/** The stretch a hovered piece of line belongs to, so the chart and the map can light up together. */
const stretchOf = (selection, key) => selection.stretches.find((stretch) => stretch.key === key || stretch.pieces?.has(key));

/** How to read the strip, in one line. */
export const STRIP_HOW = 'Each column is 500 m of line, each block in it a 100 m spot. Lettered bars are the stretches to look at first, A at the top of the list. Click a column to read it.';

const percent = (part, all) => (all ? Math.round((100 * part) / all) : 0);
const spotsOf = (count, all) => `${count} of ${all} ${all === 1 ? 'spot' : 'spots'}`;

/** One stretch in plain words: what was seen there, what was seen next to it, and what the rule made of that. */
export function explain(piece, now) {
  const letter = now.letters.get(piece.key) ?? '';
  if (piece.open) return { letter, where: piece.where, verdict: 'Cannot say', tone: 'open', text: 'Too few satellite readings here or on the track next to it to decide.' };
  const here = `${spotsOf(piece.unusual, piece.read)} here ${piece.unusual === 1 ? 'looks' : 'look'} unusual (${percent(piece.unusual, piece.read)}%)`;
  const near = `${piece.nearUnusual} of ${piece.nearRead} on the track next to it (${percent(piece.nearUnusual, piece.nearRead)}%)`;
  const points = Math.round(piece.value * 100);
  const cutoff = Math.round(now.value * 100);
  const blind = piece.read && piece.spots > piece.read ? ` ${piece.spots - piece.read} more ${piece.spots - piece.read === 1 ? 'spot has' : 'spots have'} no usable reading.` : '';
  const water = piece.water ? ' Next to mapped flood water.' : '';
  let text;
  if (piece.read === 0) text = 'No usable satellite reading here.';
  else if (letter) text = `${here}, against ${near}. It stands out by ${points} points.`;
  else if (piece.unusual === 0) text = `No spot here looks unusual. On the track next to it, ${piece.nearUnusual} of ${piece.nearRead} do.`;
  else if (piece.unusual === 1) text = `${here}. One spot alone is too few to list a stretch.`;
  else if (points === 0) text = `${here}, but so do ${near}. It does not stand out.`;
  else text = `${here}, against ${near}. It stands out by ${points} points, and the list takes more than ${cutoff}.`;
  return { letter, where: piece.where, verdict: letter ? 'On the list' : 'Not on the list', tone: letter ? 'listed' : 'below', what: piece.unusual ? piece.what : '', text: `${text}${blind}${water}` };
}

/**
 * One track drawn as a strip: a column for every 500 m stretch, a block in it
 * for every 100 m spot, and under them the line itself with the listed
 * stretches lettered. Pointing at a column reads it, clicking holds it.
 */
export function trackStrip(host, chart, { view, selection, hover, pin = createStore(null), maxLengthM = chart.lengthM, compact = false }) {
  const figure = el('figure', 'track-strip');
  if (chart.name) figure.append(el('figcaption', 'score-name', `${chart.name} · ${(chart.lengthM / 1000).toFixed(1)} km`));
  const plot = el('div', 'chart-plot');
  figure.append(plot);
  host.append(figure);

  const pad = { left: 14, right: 14, top: 5 };
  const block = compact ? 7 : 9;
  const gap = 2;
  const slots = Math.max(...chart.pieces.map((piece) => piece.spots));
  const stack = slots * block + (slots - 1) * gap;
  const railY = pad.top + stack + (compact ? 27 : 31);
  const height = railY + 30 + (chart.marks.length ? 20 : 0);
  const order = chart.pieces.map((piece) => piece.key);
  let lastWidth = 0;
  let place = null;
  let svg = null;
  let box = null;

  const tipOf = (piece) => { const said = explain(piece, selection.get()); return `${said.letter ? `${said.letter} · ` : ''}${piece.where} · ${said.verdict}`; };
  const light = () => {
    if (!box) return;
    const key = hover.get()?.key ?? pin.get();
    const piece = chart.pieces.find((item) => item.key === key);
    if (!piece) { box.setAttribute('visibility', 'hidden'); return; }
    const [from, to] = place(piece);
    box.setAttribute('x', from - 2);
    box.setAttribute('width', to - from + 4);
    box.setAttribute('visibility', 'visible');
    box.classList.toggle('is-pinned', pin.get() === piece.key);
  };
  const draw = (width = lastWidth) => {
    if (width < 140) return;
    lastWidth = width;
    const { states, letters } = selection.get();
    const inner = width - pad.left - pad.right;
    const x = (metres) => pad.left + (metres / maxLengthM) * inner;
    const end = x(chart.lengthM);
    // A column sits over its own stretch of the line, with a little air between neighbours.
    place = (piece) => {
      const from = x(piece.startM);
      const to = x(piece.endM);
      const wide = Math.max(to - from - (to - from > 9 ? Math.max(3, (to - from) * 0.14) : 1), 2);
      return [(from + to - wide) / 2, (from + to + wide) / 2];
    };
    const listed = chart.pieces.filter((piece) => letters.has(piece.key)).length;
    svg = svgEl('svg', {
      class: 'chart-svg track-svg', width, height, viewBox: `0 0 ${width} ${height}`, role: 'group', tabindex: 0,
      'aria-label': `${(chart.lengthM / 1000).toFixed(1)} km of line in ${chart.pieces.length} stretches of 500 m. ${listed} lettered ${listed === 1 ? 'stretch is' : 'stretches are'} on the list. Arrow keys step through the stretches, Enter holds one.`,
    });

    for (const piece of chart.pieces) {
      const [from, to] = place(piece);
      const state = states.get(piece.key);
      for (let i = 0; i < piece.spots; i += 1) {
        const kind = i < piece.unusual ? (state === 'listed' ? 'is-unusual' : 'is-unlisted') : i < piece.read ? 'is-normal' : 'is-blank';
        const inset = kind === 'is-blank' ? 0.5 : 0;
        svg.append(svgEl('rect', {
          class: `spot ${kind}`, x: from + inset, y: pad.top + stack - (i + 1) * block - i * gap + inset,
          width: Math.max(to - from - 2 * inset, 1), height: block - 2 * inset, rx: 1,
        }));
      }
    }

    svg.append(svgEl('line', { class: 'strip-rail', x1: x(0), x2: end, y1: railY - 3, y2: railY - 3 }));
    svg.append(svgEl('line', { class: 'strip-rail', x1: x(0), x2: end, y1: railY + 3, y2: railY + 3 }));
    const sleeper = [100, 250, 500, 1000].find((size) => x(size) - x(0) >= 5) ?? 1000;
    for (let at = 0; at <= chart.lengthM + 1; at += sleeper) {
      svg.append(svgEl('line', { class: 'strip-sleeper', x1: x(at), x2: x(at), y1: railY - 6, y2: railY + 6 }));
    }
    for (const piece of chart.pieces) {
      if (piece.water) svg.append(svgEl('rect', { class: 'strip-water', x: x(piece.startM) + 1, y: railY + 8, width: Math.max(x(piece.endM) - x(piece.startM) - 2, 2), height: 4, rx: 1 }));
      const letter = letters.get(piece.key);
      if (!letter) continue;
      const from = x(piece.startM);
      const to = x(piece.endM);
      const group = svgEl('g', { class: 'strip-segment' });
      group.append(svgEl('rect', { x: from + 0.75, y: railY - 6, width: Math.max(to - from - 1.5, 2), height: 12, rx: 2 }));
      group.append(svgEl('text', { x: (from + to) / 2, y: railY - 11, 'text-anchor': 'middle' }, letter));
      svg.append(group);
    }

    const lengthKm = chart.lengthM / 1000;
    const step = [0.5, 1, 2, 5, 10].find((size) => (lengthKm / size) * 46 <= end - pad.left) ?? 10;
    for (let at = 0; at <= lengthKm + 1e-6; at += step) {
      svg.append(svgEl('text', { class: 'chart-tick', x: x(at * 1000), y: railY + 25, 'text-anchor': at === 0 ? 'start' : 'middle' }, at === 0 ? 'km 0' : `${at % 1 ? at.toFixed(1) : at}`));
    }
    for (const point of chart.marks) {
      const at = x(point.atM);
      svg.append(svgEl('path', { class: 'strip-crossing', d: `M${at} ${railY - 9}l7 9-7 9-7-9z` }));
      const side = at > width * 0.68 ? 'end' : at < width * 0.32 ? 'start' : 'middle';
      svg.append(svgEl('text', { class: 'strip-crossing-label', x: at + (side === 'end' ? 8 : side === 'start' ? -8 : 0), y: railY + 44, 'text-anchor': side }, `${point.label} · km ${km(point.atM)}`));
    }

    box = svgEl('rect', { class: 'strip-cursor', y: pad.top - 3, height: railY + 9 - pad.top + 3, rx: 3, visibility: 'hidden' });
    svg.append(box);
    // One target per stretch, as wide as the stretch, so slim columns are easy to hit.
    for (const piece of chart.pieces) {
      const target = svgEl('rect', { class: 'strip-target', x: x(piece.startM), y: 0, width: Math.max(x(piece.endM) - x(piece.startM), 1), height: railY + 12 });
      target.append(svgEl('title', {}, tipOf(piece)));
      target.addEventListener('pointerenter', () => hover.set({ key: piece.key, tip: tipOf(piece) }));
      target.addEventListener('pointerleave', () => hover.set(null));
      target.addEventListener('click', () => pin.set(pin.get() === piece.key ? null : piece.key));
      svg.append(target);
    }
    svg.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') { pin.set(null); return; }
      const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
      if (!move) return;
      event.preventDefault();
      const at = order.indexOf(pin.get());
      pin.set(order[Math.max(0, Math.min(order.length - 1, at < 0 ? (move > 0 ? 0 : order.length - 1) : at + move))]);
    });
    plot.replaceChildren(svg);
    light();
  };
  const stop = [hover.subscribe(light), pin.subscribe(light), selection.subscribe(() => draw())];
  const observer = new ResizeObserver(([entry]) => draw(Math.round(entry.contentRect.width)));
  observer.observe(plot);
  return () => { stop.forEach((off) => off()); observer.disconnect(); };
}

/** The key that goes with `trackStrip`, worded for this view. */
export function stripKey(view) {
  const list = el('ul', 'key strip-key');
  const item = (className, text) => { const li = el('li'); li.append(el('span', `swatch ${className}`), text); return li; };
  list.append(item('is-outside', 'Unusual spot'), item('is-unlisted', 'Unusual, but the stretch does not stand out'), item('is-within', 'Normal spot'));
  const pieces = [...view.pieces.values()];
  if (pieces.some((piece) => piece.spots > piece.read)) list.append(item('is-gap', 'No usable reading'));
  if (pieces.some((piece) => piece.water)) list.append(item('is-water', 'Next to mapped flood water'));
  if (view.charts.some((chart) => chart.marks.length)) list.append(item('is-mark', 'Documented damage'));
  return list;
}

/**
 * What the strip says about one stretch, in words: the one pointed at, else
 * the one held by a click, else the top of the list.
 */
export function stripReadout(view, { selection, hover, pin = createStore(null) }) {
  const box = el('div', 'strip-readout');
  box.setAttribute('aria-live', 'polite');
  const paint = () => {
    const now = selection.get();
    const pointed = hover.get()?.key;
    const key = (view.pieces.has(pointed) ? pointed : null) ?? pin.get() ?? now.stretches[0]?.key ?? null;
    const piece = key ? view.pieces.get(key) : null;
    if (!piece) { box.replaceChildren(el('p', 'strip-readout-text', 'Nothing is on the list at this setting. Click a column to read that stretch.')); return; }
    const said = explain(piece, now);
    const head = el('p', 'strip-readout-head');
    if (said.letter) head.append(el('b', 'strip-readout-letter', said.letter));
    head.append(el('strong', '', said.where), el('span', `strip-tag is-${said.tone}`, said.verdict));
    if (said.what) head.append(el('span', 'strip-readout-what', said.what));
    box.replaceChildren(head, el('p', 'strip-readout-text', said.text));
  };
  const stop = [selection.subscribe(paint), hover.subscribe(paint), pin.subscribe(paint)];
  paint();
  box.stop = () => stop.forEach((off) => off());
  return box;
}

/**
 * The selection rule as a sentence with a slider. Moving it changes the
 * threshold, and the chart, the map and the cards follow.
 */
export function ruleControl(view, selection) {
  const box = el('div', 'rule-control');
  const id = `rule-${Math.random().toString(36).slice(2, 8)}`;
  const label = el('label', 'rule-label', 'Selection rule');
  label.htmlFor = id;
  const sentence = el('p', 'rule-say');
  const slider = el('input', 'rule-slider');
  Object.assign(slider, { id, type: 'range', min: view.rule.min, max: view.rule.max, step: view.rule.step, value: view.rule.value });
  const result = el('p', 'rule-result');
  const reset = el('button', 'rule-reset', 'Back to the rule we used');
  reset.type = 'button';
  const tell = () => {
    const now = selection.get();
    const [before, strong, after] = view.rule.say(now.value);
    sentence.replaceChildren(before, el('strong', '', strong), after);
    const total = now.stretches.reduce((sum, stretch) => sum + stretch.lengthM, 0);
    const count = now.stretches.length;
    // Whole hundreds of metres read as 7.5 km, anything finer as 1.95 km.
    result.replaceChildren(el('strong', '', `${count} ${count === 1 ? 'stretch' : 'stretches'}`), count ? ` · ${(total / 1000).toFixed(Math.round(total) % 100 ? 2 : 1)} km to look at first` : ' · nothing stands out this much');
    slider.setAttribute('aria-valuetext', strong);
    reset.hidden = Math.abs(now.value - view.rule.value) < 1e-6;
  };
  slider.addEventListener('input', () => selection.set(view.select(Math.round(Number(slider.value) * 1000) / 1000)));
  reset.addEventListener('click', () => { slider.value = view.rule.value; selection.set(view.select(view.rule.value)); });
  const stop = selection.subscribe(tell);
  tell();
  const row = el('div', 'rule-row');
  row.append(el('span', 'rule-end', 'longer list'), slider, el('span', 'rule-end', 'shorter list'));
  box.append(label, sentence, row, result, reset);
  box.stop = stop;
  return box;
}

/** Draw a view on a map: the line in white, listed stretches in orange with their letters. */
export function drawView(map, view, { selection, hover, pin = createStore(null) }) {
  const group = L.layerGroup().addTo(map);
  const casing = L.polyline(view.lines, { color: '#04161b', weight: 6, opacity: 0.7, interactive: false }).addTo(group);
  L.polyline(view.lines, { color: '#fff', weight: 2.5, opacity: 0.95, interactive: false }).addTo(group);
  view.leads.forEach((lead) => {
    L.polyline(lead.latLngs, { color: '#6db7e8', weight: 6, opacity: 0.95, lineCap: 'butt' }).bindTooltip(lead.tip, { sticky: true, direction: 'top' }).addTo(group);
  });
  view.marks.forEach((point) => {
    L.marker(point.latLng, {
      icon: L.divIcon({ className: 'damage-pin', html: el('span'), iconSize: [22, 22], iconAnchor: [11, 11] }), keyboard: false, interactive: false,
    }).bindTooltip(point.label, { direction: 'right', offset: [10, 0], permanent: true, className: 'damage-tooltip' }).addTo(group);
  });

  const listed = L.layerGroup().addTo(group);
  // A white halo under the stretch being read, so one that is not on the list can be found on the map too.
  const halo = L.polyline([], { color: '#fff', weight: 18, opacity: 0.55, lineCap: 'round', interactive: false });
  let layers = new Map();
  const light = () => {
    const key = hover.get()?.key ?? pin.get();
    const stretch = key ? stretchOf(selection.get(), key) : null;
    layers.forEach((layer, id) => layer.setStyle(id === stretch?.key ? { weight: 13, color: '#ffb295' } : { weight: 8, color: '#f0764c' }));
    const piece = key ? view.pieces.get(key) : null;
    if (piece?.latLngs) halo.setLatLngs(piece.latLngs).addTo(group).bringToBack(); else halo.remove();
  };
  const paint = () => {
    listed.clearLayers();
    layers = new Map();
    const { stretches } = selection.get();
    stretches.forEach((stretch) => {
      const layer = L.polyline(stretch.latLngs, { color: '#f0764c', weight: 8, opacity: 0.96, lineCap: 'butt' }).addTo(listed);
      layer.bindTooltip(stretch.tip, { sticky: true, direction: 'top' });
      layer.on('mouseover', () => hover.set({ key: stretch.key, tip: stretch.tip }));
      layer.on('mouseout', () => hover.set(null));
      layer.on('click', () => pin.set(pin.get() === stretch.key ? null : stretch.key));
      layers.set(stretch.key, layer);
    });
    // Letters would pile up on a long list, so only the top of it is lettered on the map.
    stretches.slice(0, 6).forEach((stretch) => {
      L.marker(stretch.centre, {
        icon: L.divIcon({ className: 'segment-badge', html: el('span', '', stretch.letter), iconSize: [26, 26], iconAnchor: [13, 36] }),
        interactive: false, keyboard: false,
      }).addTo(listed);
    });
  };
  paint();
  const stop = [selection.subscribe(() => { paint(); light(); }), hover.subscribe(light), pin.subscribe(light)];
  return {
    bounds: casing.getBounds(),
    boundsOf: (key) => layers.get(key)?.getBounds() ?? (view.pieces.get(key)?.latLngs ? L.latLngBounds(view.pieces.get(key).latLngs) : null),
    remove() { stop.forEach((off) => off()); group.remove(); },
  };
}

/** The top of the list as cards, kept in step with the selection rule. */
export function stretchCards(host, { selection, selected, onSelect, top = 3 }) {
  const paint = () => {
    const { stretches } = selection.get();
    if (!stretches.length) { host.replaceChildren(el('p', 'small', 'Nothing is on the list at this threshold.')); return; }
    host.replaceChildren(...stretches.slice(0, top).map((stretch) => {
      const card = el('button', 'segment-card is-stretch');
      card.type = 'button';
      card.setAttribute('aria-pressed', String(selected.get() === stretch.key));
      const facts = el('span', 'segment-evidence');
      stretch.facts.forEach((fact) => facts.append(el('span', '', fact)));
      card.append(el('span', 'segment-id', stretch.letter), el('span', 'segment-range', stretch.range), el('span', 'segment-extent', stretch.sub), facts);
      card.addEventListener('click', () => onSelect(selected.get() === stretch.key ? null : stretch));
      return card;
    }));
  };
  paint();
  const stop = [selection.subscribe(() => { selected.set(null); paint(); }), selected.subscribe(paint)];
  return () => stop.forEach((off) => off());
}

/** Every listed stretch as a table. */
export function stretchTable(stretches) {
  const table = el('table', 'stretch-table');
  const head = el('tr');
  ['', 'Where', 'What stood out', 'Here', 'Nearby'].forEach((label) => { const th = el('th', '', label); th.scope = 'col'; head.append(th); });
  const thead = el('thead'); thead.append(head);
  const body = el('tbody');
  for (const stretch of stretches) {
    const row = el('tr');
    const first = el('th', '', stretch.letter); first.scope = 'row';
    row.append(first, el('td', '', stretch.range), el('td', '', stretch.sub), el('td', '', stretch.facts[0]), el('td', '', stretch.facts[1] ?? ''));
    body.append(row);
  }
  table.append(thead, body);
  return table;
}

/** Tracks worth a chart: long ones, and any with something on the published list. */
export function mainCharts(view) {
  const { letters } = view.select(view.rule.value);
  return view.charts.filter((chart) => chart.pieces.length >= 4 || chart.pieces.some((piece) => letters.has(piece.key)));
}
