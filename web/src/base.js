// Fonts and styles shared by every page of the site.
import '@fontsource-variable/archivo/wdth.css';
import '@fontsource/archivo-narrow/600.css';
import '@fontsource/archivo-narrow/700.css';
// Running text and headings are set in a book face, notes written on the figures in a hand.
import '@fontsource-variable/source-serif-4/opsz.css';
import '@fontsource-variable/source-serif-4/opsz-italic.css';
import '@fontsource-variable/caveat/wght.css';
import 'leaflet/dist/leaflet.css';
import './style.css';

// The example switcher in the header is a <details> menu: close it on a click elsewhere or Escape.
document.addEventListener('click', (event) => {
  document.querySelectorAll('.nav-switch[open]').forEach((menu) => { if (!menu.contains(event.target)) menu.open = false; });
});
document.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  document.querySelectorAll('.nav-switch[open]').forEach((menu) => { menu.open = false; menu.querySelector('summary').focus(); });
});
