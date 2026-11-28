import './base.js';
import { loadCroatiaReport } from './croatia-data.js';
import { initCroatia } from './croatia.js';

async function start() {
  document.documentElement.classList.add('has-js');
  initCroatia(await loadCroatiaReport());
}

// The page stays readable as a static report if its datasets fail to load.
start().catch((error) => {
  document.documentElement.classList.add('data-failed');
  console.warn(error.message);
});
