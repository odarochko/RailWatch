import './base.js';
import { initCase } from './case.js';

document.documentElement.classList.add('has-js');

// The page stays readable as a static report if its tables fail to load.
initCase().catch((error) => {
  document.documentElement.classList.add('data-failed');
  console.warn(error.message);
});
