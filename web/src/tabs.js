/**
 * Tabs for a section whose panels are ordinary blocks in the page. Without
 * JavaScript every panel stays visible, one after another. A link to a panel,
 * or to anything inside one, opens that panel.
 */
export function initSectionTabs(list = document.querySelector('#method-tabs')) {
  if (!list) return;
  const tabs = [...list.querySelectorAll('[role="tab"]')];
  const panels = tabs.map((tab) => document.getElementById(tab.getAttribute('aria-controls')));
  const select = (index) => {
    tabs.forEach((tab, i) => {
      tab.setAttribute('aria-selected', String(i === index));
      tab.tabIndex = i === index ? 0 : -1;
    });
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
  };
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => {
      select(index);
      window.history.replaceState(null, '', `#${panels[index].id}`);
    });
    tab.addEventListener('keydown', (event) => {
      const move = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : move ? (index + move + tabs.length) % tabs.length : null;
      if (next === null) return;
      event.preventDefault();
      select(next);
      tabs[next].focus();
    });
  });

  const follow = () => {
    const id = decodeURIComponent(window.location.hash.slice(1));
    const target = id ? document.getElementById(id) : null;
    const index = target ? panels.findIndex((panel) => panel === target || panel.contains(target)) : -1;
    if (index < 0) return false;
    select(index);
    // A link to the panel itself lands on the tabs, so the reader sees which one opened.
    requestAnimationFrame(() => (target === panels[index] ? list : target).scrollIntoView({ block: 'start' }));
    return true;
  };
  if (!follow()) select(0);
  window.addEventListener('hashchange', follow);
}
