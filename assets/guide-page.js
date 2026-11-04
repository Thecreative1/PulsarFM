/* Progressive enhancement for guide pages. Without it the object still shows and the contents still open by hand.
 * As the reader advances, the object in the side rail turns and the contents list marks the current part.
 */
(() => {
  'use strict';
  // The floors keep moving only while they are on screen.
  if ('IntersectionObserver' in window) {
    const watcher = new IntersectionObserver(entries => {
      for (const entry of entries) entry.target.classList.toggle('is-paused', !entry.isIntersecting);
    }, { rootMargin: '80px' });
    document.querySelectorAll('.art-stage, .guide-stage').forEach(stage => watcher.observe(stage));
  }

  const rail = document.querySelector('.reading-rail');
  if (!rail) return;

  const contents = rail.querySelector('details');
  const wide = window.matchMedia('(min-width: 1000px)');
  const syncContents = () => { if (contents) contents.open = wide.matches; };
  syncContents();
  wide.addEventListener('change', syncContents);

  const views = [...rail.querySelectorAll('.rail-art img')];
  const links = [...rail.querySelectorAll('a[href^="#"]')];
  const parts = links.map(link => document.getElementById(link.hash.slice(1))).filter(Boolean);
  if (!parts.length || !('IntersectionObserver' in window)) return;

  const show = index => {
    views.forEach((view, i) => view.classList.toggle('is-active', i === index % views.length));
    links.forEach((link, i) => {
      if (i === index) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  };
  // A thin band across the middle of the screen decides which part is being read.
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) show(parts.indexOf(entry.target));
    }
  }, { rootMargin: '-40% 0px -55% 0px' });
  parts.forEach(part => observer.observe(part));
})();
