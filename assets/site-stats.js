/* Cookie-free counting with GoatCounter: page visits and clicks to Amazon, as totals. No IDs, no storage, no prices.
 *
 * GOATCOUNTER_CODE is this site's OWN code (<code>.goatcounter.com), never the code of another project.
 * Empty = off: nothing is loaded and nothing is sent. Details: docs/AFILIADOS.md, "GoatCounter".
 * Event path: amazon/<page path>/<link position>/<ASIN>, e.g. amazon/recomendacoes/soundbars/quick-1/B0F1D7Y1YG
 * Anyone who declined analytics in the consent banner is not counted here either.
 */
(() => {
  'use strict';
  const GOATCOUNTER_CODE = 'pulsarfm';

  const local = ['localhost', '127.0.0.1'].includes(window.location.hostname);
  let declined = false;
  try { declined = localStorage.getItem('pulsarfm-consent') === 'denied'; } catch (_) { /* Storage blocked: no choice saved. */ }
  if (!GOATCOUNTER_CODE || local || declined) return;

  const waiting = [];
  const script = document.createElement('script');
  script.async = true;
  script.src = 'https://gc.zgo.at/count.js';
  script.dataset.goatcounter = 'https://' + GOATCOUNTER_CODE + '.goatcounter.com/count';
  script.onload = () => waiting.splice(0).forEach(event => window.goatcounter?.count?.(event));
  document.head.append(script);

  function countAmazonClick(event) {
    if (event.defaultPrevented || (event.type === 'auxclick' ? event.button !== 1 : event.button !== 0)) return;
    const link = event.target.closest?.('a[data-affiliate-link]');
    const asin = link && /\/dp\/([A-Z0-9]{10})\//.exec(link.href)?.[1];
    if (!asin) return;
    let choice = null;
    try { choice = localStorage.getItem('pulsarfm-consent'); } catch (_) { /* As above. */ }
    if (choice === 'denied') return;
    const page = window.location.pathname.replace(/^\/|\/$/g, '');
    const hit = { path: ['amazon', page, link.dataset.position || 'link', asin].join('/'), title: link.dataset.productName || asin, event: true };
    if (window.goatcounter?.count) window.goatcounter.count(hit);
    else waiting.push(hit);
  }
  document.addEventListener('click', countAmazonClick);
  document.addEventListener('auxclick', countAmazonClick);
})();
