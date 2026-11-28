import './style.css';
import { loadInspectorReport } from './inspector-data.js';

async function updateSegmentCards() {
  const { segments } = await loadInspectorReport();
  const list = document.querySelector('#segment-list');
  const cards = segments.features.map(({ properties }) => {
    const { id, start_m, end_m, length_m, positions, exceedances } = properties;
    const card = document.createElement('article');
    const label = document.createElement('span');
    label.className = 'segment-id';
    label.textContent = id;
    const heading = document.createElement('h3');
    heading.textContent = `km ${(start_m / 1000).toFixed(2)}–${(end_m / 1000).toFixed(2)}`;
    const extent = document.createElement('p');
    extent.textContent = `${length_m} m · ${positions} consecutive positions`;
    const evidence = document.createElement('small');
    evidence.textContent = Object.entries(exceedances).map(([key, n]) => `${key} ${n}/${positions}`).join(' · ');
    card.append(label, heading, extent, evidence);
    return card;
  });
  list.replaceChildren(...cards);
}

// The HTML keeps the report readable while its datasets load.
updateSegmentCards().catch((error) => console.warn(error.message));
