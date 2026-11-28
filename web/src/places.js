import L from 'leaflet';
import { el } from './charts.js';
import { baseTiles, calmMap, labelTiles, quietScrollZoom, whenNear } from './map-kit.js';

const MONITOR = 'https://tey-33.github.io/railwatch/';

const REPORTS = 'https://github.com/oleksastepaniuk/RailWatch/blob/develop/docs/research/';

/**
 * Earthquakes RailWatch has been run on. Two are briefings on this site with
 * a pin of their own. `pin` borrows the monitor's pin for a place it shares.
 */
const EXAMPLES = [
  {
    id: 'tr-sekeroba',
    country: 'Türkiye',
    when: '6 February 2023 · Interactive briefing',
    event: 'Şekeroba corridor. Pazarcık Mw 7.8 and Elbistan Mw 7.5 earthquakes.',
    latLng: [37.2705, 36.7833],
    facts: ['4.4 km screened', '3 stretches proposed'],
    verdict: ['is-hit', 'Field check · found'],
    outcome: 'The documented track damage lies inside segment B.',
    href: './turkiye.html',
  },
  {
    id: 'hr-sisak',
    country: 'Croatia',
    when: '29 December 2020 · Interactive briefing',
    event: 'Sisak railway. Petrinja Mw 6.4 earthquake.',
    latLng: [45.4835, 16.379],
    facts: ['13.7 km screened', '1 stretch proposed'],
    verdict: ['is-miss', 'Field check · missed'],
    outcome: 'The documented bridge damage, 1\u00a0km away, was not flagged.',
    href: './croatia.html',
  },
  {
    id: 'nz-kaikoura',
    country: 'New Zealand',
    when: '14 November 2016 · Research report',
    event: 'Main North Line. Kaikōura Mw 7.8 earthquake.',
    facts: ['112.5 km of line', '5 reaches, 7.18 km'],
    verdict: ['is-study', 'What it showed'],
    outcome: 'Radar phase was readable at 1 of 1,120 positions. Reaches beside the mapped fault rupture held all three documented damage sites.',
    href: `${REPORTS}kaikoura-inspector.md`,
  },
  {
    id: 'gr-larissa',
    country: 'Greece',
    when: 'March 2021 · Research report',
    event: 'Larissa railway. Thessaly earthquake sequence.',
    pin: 'gr-thessaly-larissa',
    facts: ['13 quiet periods replayed', 'Checked against GNSS'],
    verdict: ['is-study', 'What it showed'],
    outcome: 'Ordinary weeks flagged as much track as the earthquakes did. Every position now gets its own history.',
    href: `${REPORTS}larissa_replay_and_validation_2026-11-27.md`,
  },
];

/** Railways on the team's live monitor, used when its list cannot be read. */
const MONITORED_FALLBACK = [
  { id: 'gr-thessaly-larissa', name: 'Larissa railways, Thessaly', place: 'Thessaly, Greece', center: [22.42, 39.64], lengthKm: 269.3 },
  { id: 'de-eisenach-4478a', name: 'Thüringer Bahn', place: 'Eisenach, Germany', center: [10.24063, 50.99388], lengthKm: 59.9 },
  { id: 'ua-kyiv-oblast-75384', name: 'Kyiv–Fastiv line near Boiarka', place: 'Kyiv Oblast, Ukraine', center: [30.305, 50.322], lengthKm: 59.9 },
];

const english = (value) => (typeof value === 'string' ? value : value?.en ?? '');

function passDate(latest) {
  const match = /_(\d{4})(\d{2})(\d{2})$/.exec(latest ?? '');
  if (!match) return null;
  const date = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
  return date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
}

/** Read the monitor's public site list, keeping only well-formed entries. */
async function loadMonitored() {
  try {
    const response = await fetch(`${MONITOR}data/sites/index.json`, { signal: AbortSignal.timeout(6000) });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const { sites } = await response.json();
    const clean = (Array.isArray(sites) ? sites : [])
      .filter((site) => /^[a-z0-9-]{3,60}$/.test(site.id ?? '') && site.status === 'ready'
        && Array.isArray(site.center) && site.center.every(Number.isFinite) && english(site.name))
      .map((site) => ({
        id: site.id, name: english(site.name), place: english(site.place), center: site.center,
        lengthKm: Number.isFinite(site.lengthKm) ? site.lengthKm : null, latest: passDate(site.latest),
      }));
    if (!clean.length) throw new Error('empty list');
    return { sites: clean.sort((a, b) => (b.lengthKm ?? 0) - (a.lengthKm ?? 0)), live: true };
  } catch (error) {
    console.warn(`RailWatch monitor list unavailable (${error.message})`);
    return { sites: MONITORED_FALLBACK, live: false };
  }
}

function exampleCard(place) {
  const external = place.href.startsWith('http');
  const card = el('a', `place-card is-example${place.latLng ? '' : ' is-study'}`);
  card.href = place.href;
  if (external) card.rel = 'noopener';
  card.dataset.place = place.id;
  card.append(
    el('span', 'place-when', place.when),
    el('strong', 'place-title', place.country),
    el('span', 'place-event', place.event),
  );
  const facts = el('span', 'place-facts');
  place.facts.forEach((fact) => facts.append(el('span', '', fact)));
  const outcome = el('span', 'place-outcome');
  outcome.append(el('b', `place-verdict ${place.verdict[0]}`, place.verdict[1]), place.outcome);
  card.append(facts, outcome, el('span', 'place-go', external ? 'Read the report ↗' : 'Open the briefing →'));
  return card;
}

function monitorRow(site) {
  const row = el('a', 'place-card is-monitor');
  row.href = `${MONITOR}#site=${site.id}`;
  row.rel = 'noopener';
  row.dataset.place = site.id;
  const detail = [site.place, site.lengthKm ? `${Math.round(site.lengthKm)} km` : null, site.latest ? `latest pass ${site.latest}` : null]
    .filter(Boolean).join(' · ');
  row.append(el('strong', 'place-title', site.name), el('span', 'place-event', detail), el('span', 'place-go', '↗'));
  return row;
}

export async function initPlaces(section = document.querySelector('#examples')) {
  if (!section) return;
  const monitorHost = section.querySelector('#place-monitor');
  section.querySelector('#example-list').replaceChildren(...EXAMPLES.map(exampleCard));

  const { sites, live } = await loadMonitored();
  monitorHost.replaceChildren(...sites.map(monitorRow));
  section.querySelector('#place-monitor-note').textContent = live
    ? 'Read live from the monitor. Anyone can add a railway there.'
    : 'The monitor’s list could not be read just now. These are the railways it carried on 28 November 2026.';

  const cards = new Map([...section.querySelectorAll('[data-place]')].map((card) => [card.dataset.place, card]));
  // A pin lifts its own card and any example that shares the place.
  const lift = (id, on) => [id, ...EXAMPLES.filter((place) => place.pin === id).map((place) => place.id)]
    .forEach((key) => cards.get(key)?.classList.toggle('is-active', on));

  whenNear(section, () => {
    const map = L.map(section.querySelector('#places-map'), { ...calmMap, zoomSnap: 0.25, minZoom: 3, maxZoom: 9 });
    quietScrollZoom(map);
    baseTiles().addTo(map);
    labelTiles(map, 420).addTo(map);
    map.attributionControl.setPrefix(false);

    const points = [];
    const pin = (latLng, id, className, label, href, external) => {
      points.push(latLng);
      const marker = L.marker(latLng, {
        icon: L.divIcon({ className: `place-pin ${className}`, html: '<span></span>', iconSize: [26, 26], iconAnchor: [13, 13] }),
        title: label, alt: label,
      }).addTo(map);
      marker.bindTooltip(label, { direction: 'top', offset: [0, -12], className: 'place-tooltip' });
      marker.on('mouseover', () => lift(id, true));
      marker.on('mouseout', () => lift(id, false));
      marker.on('click', () => {
        if (external) window.open(href, '_blank', 'noopener');
        else window.location.assign(href);
      });
      // A card lights its own pin, and an example without one lights the pin it shares.
      const lit = [cards.get(id), ...EXAMPLES.filter((place) => place.pin === id).map((place) => cards.get(place.id))];
      lit.forEach((card) => {
        card?.addEventListener('mouseenter', () => marker.getElement()?.classList.add('is-active'));
        card?.addEventListener('mouseleave', () => marker.getElement()?.classList.remove('is-active'));
      });
    };
    sites.forEach((site) => pin([site.center[1], site.center[0]], site.id, 'is-monitor', site.name, `${MONITOR}#site=${site.id}`, true));
    EXAMPLES.filter((place) => place.latLng)
      .forEach((place) => pin(place.latLng, place.id, 'is-briefing', `${place.country} · example briefing`, place.href, false));
    map.fitBounds(L.latLngBounds(points).pad(0.22));
  });
}
