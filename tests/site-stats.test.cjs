/* Cookie-free counter: off without a code, totals only, and never another project's code. No network. */
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const read = name => fs.readFileSync(path.join(__dirname, '..', name), 'utf8');
const source = read('assets/site-stats.js');
const CODE = /const GOATCOUNTER_CODE = '([a-z0-9-]*)';/;

function setup({ code = 'test-site', consent = null, hostname = 'pulsarfm.eu', loaded = true } = {}) {
  const events = {}, scripts = [], hits = [];
  const document = { addEventListener(type, fn) { events[type] = fn; }, createElement: () => ({ dataset: {} }), head: { append(s) { scripts.push(s); } } };
  const window = { location: { hostname, pathname: '/recomendacoes/soundbars/', search: '?email=private' } };
  const counter = { count: hit => hits.push(hit) };
  if (loaded) window.goatcounter = counter;
  vm.runInNewContext(source.replace(CODE, `const GOATCOUNTER_CODE = '${code}';`), { window, document, localStorage: { getItem: () => consent } });
  const link = { href: 'https://www.amazon.es/dp/B0F1D7Y1YG/?tag=pulsarfm-21', dataset: { position: 'quick-1', productName: 'Samsung HW-B400F' } };
  const click = (type = 'click', button = 0, target = link) => events[type]?.({ type, button, target: { closest: () => target } });
  return { scripts, hits, click, load() { window.goatcounter = counter; scripts[0].onload(); } };
}

test('off without a code, on localhost and after a refusal', () => {
  for (const options of [{ code: '' }, { hostname: 'localhost' }, { consent: 'denied' }]) {
    const state = setup(options);
    state.click();
    assert.equal(state.scripts.length + state.hits.length, 0, JSON.stringify(options));
  }
});

test('one event per Amazon click, with page, position and ASIN and no query string', () => {
  const state = setup();
  assert.equal(state.scripts[0].dataset.goatcounter, 'https://test-site.goatcounter.com/count');
  state.click();
  state.click('auxclick', 1);
  state.click('auxclick', 2);
  state.click('click', 0, null);
  assert.equal(state.hits.length, 2);
  assert.deepEqual({ ...state.hits[0] }, { path: 'amazon/recomendacoes/soundbars/quick-1/B0F1D7Y1YG', title: 'Samsung HW-B400F', event: true });
});

test('a click before the counter loads is kept and sent once', () => {
  const state = setup({ loaded: false });
  state.click();
  assert.equal(state.hits.length, 0);
  state.load();
  assert.equal(state.hits.length, 1);
});

test('the code is PulsarFM\'s own, and the privacy pages match what is running', () => {
  const code = source.match(CODE)[1];
  assert.ok(!['ondecortar', 'mundodela'].includes(code), 'never count PulsarFM visits in another project');
  for (const page of ['privacidade.html', 'es/privacidad/index.html']) {
    assert.equal(read(page).includes('GoatCounter'), Boolean(code), `${page} must mention GoatCounter only when it is on`);
  }
});
