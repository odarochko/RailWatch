import L from 'leaflet';
import { el } from './charts.js';
import { baseTiles, calmMap, labelTiles, quietScrollZoom, whenNear } from './map-kit.js';

const MONITOR = 'https://tey-33.github.io/railwatch/';

/** Earthquake briefings published on this site. */
const BRIEFINGS = [
  {
    id: 'tr-sekeroba',
    country: 'Türkiye',
    date: '6 February 2023',
    title: 'Şekeroba corridor',
    event: 'Pazarcık Mw 7.8 and Elbistan Mw 7.5',
    latLng: [37.2705, 36.7833],
    facts: ['4.4 km screened', '3 stretches proposed'],
    outcome: 'The documented track damage lies inside segment B.',
    hit: true,
    href: '#footprint',
  },
  {
    id: 'hr-sisak',
    country: 'Croatia',
    date: '29 December 2020',
    title: 'Sisak railway',
    event: 'Petrinja Mw 6.4',
    latLng: [45.4835, 16.379],
    facts: ['13.7 km screened', '1 stretch proposed'],
    outcome: 'The documented bridge damage, 1\u00a0km away, was not flagged.',
    hit: false,
    href: './croatia.html',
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

function briefingCard(place) {
  const card = el('a', 'place-card is-briefing');
  card.href = place.href;
  card.dataset.place = place.id;
  card.append(
    el('span', 'place-when', `${place.country} · ${place.date}`),
    el('strong', 'place-title', place.title),
    el('span', 'place-event', place.event),
  );
  const facts = el('span', 'place-facts');
  place.facts.forEach((fact) => facts.append(el('span', '', fact)));
  card.append(facts, el('span', `place-outcome ${place.hit ? 'is-hit' : 'is-miss'}`, place.outcome),
    el('span', 'place-go', 'Open the briefing →'));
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

export async function initPlaces(section = document.querySelector('#places')) {
  if (!section) return;
  const briefingHost = section.querySelector('#place-briefings');
  const monitorHost = section.querySelector('#place-monitor');
  briefingHost.replaceChildren(...BRIEFINGS.map(briefingCard));

  const { sites, live } = await loadMonitored();
  monitorHost.replaceChildren(...sites.map(monitorRow));
  section.querySelector('#place-monitor-note').textContent = live
    ? 'Read live from the monitor. Anyone can add a railway there.'
    : 'The monitor’s list could not be read just now. These are the railways it carried on 28 November 2026.';

  const cards = new Map([...section.querySelectorAll('[data-place]')].map((card) => [card.dataset.place, card]));
  const lift = (id, on) => cards.get(id)?.classList.toggle('is-active', on);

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
      const card = cards.get(id);
      card?.addEventListener('mouseenter', () => marker.getElement()?.classList.add('is-active'));
      card?.addEventListener('mouseleave', () => marker.getElement()?.classList.remove('is-active'));
    };
    sites.forEach((site) => pin([site.center[1], site.center[0]], site.id, 'is-monitor', site.name, `${MONITOR}#site=${site.id}`, true));
    BRIEFINGS.forEach((place) => pin(place.latLng, place.id, 'is-briefing', `${place.country} · ${place.title}`, place.href, false));
    map.fitBounds(L.latLngBounds(points).pad(0.22));
  });
}
