/* Locale and market preferences stay on this device; explicit links win.
 * Only a click on a language switch saves the language: merely opening a
 * Spanish page (e.g. from search) must not lock the homepage into Spanish.
 */
(() => {
  const toLanguage = tag => tag.startsWith('es') ? 'es' : tag.startsWith('en') ? 'en' : 'pt';
  const language = toLanguage(document.documentElement.lang);
  const params = new URLSearchParams(location.search);
  let storedMarket = null;
  try { storedMarket = localStorage.getItem('pulsarfm-market'); } catch (_) {}
  const requestedMarket = params.get('return_lang');
  const market = language !== 'en' ? language : ['pt','es'].includes(requestedMarket) ? requestedMarket : storedMarket === 'es' ? 'es' : 'pt';
  try { localStorage.setItem('pulsarfm-market', market); } catch (_) {}
  document.addEventListener('click', event => {
    const link = event.target.closest?.('a[data-site-language], a.lang-alt');
    if (!link || !link.lang) return;
    try {
      localStorage.setItem('pulsarfm-lang', toLanguage(link.lang));
      localStorage.setItem('pulsarfm-lang-v', '2');
    } catch (_) {}
  });
  for (const link of document.querySelectorAll('a[href]')) {
    const url = new URL(link.href, location.href);
    if (url.origin !== location.origin) continue;
    if (url.pathname.startsWith('/en/') && market === 'es') url.searchParams.set('return_lang','es');
    if (language === 'en' && url.pathname === '/' && link.lang !== 'pt-PT' && url.searchParams.get('lang') !== 'pt') {
      url.searchParams.set('lang','en');
      if (market === 'es') url.searchParams.set('return_lang','es');
    }
    if (link.lang === 'pt-PT' && url.pathname === '/') url.searchParams.set('lang','pt');
    link.href = url.pathname + url.search + url.hash;
  }
})();
