/* Product photo stage on the guide pages (cards with an Amazon photo; rules in docs/DESIGN.md, "Product photo stage").
 * Progressive enhancement: without this script the photo, the callouts and the credit are simply shown.
 *  - A card switches on when it is well into view: the product data types itself, then the screen powers on like a CRT.
 *  - At rest, every few seconds one callout flashes and its line to the part of the product blinks on and fades.
 *  - With the mouse over the card, it tilts and the scanner runs: one callout lit at a time, its line drawn to the part.
 *  - Phones and narrow stages show the callouts in a row under the photo, without lines. Reduced motion: no animation.
 * The photo itself is never altered; lines are drawn in an SVG layer above it.
 */
(() => {
  'use strict';
  const stages = [...document.querySelectorAll('.has-photo')];
  if (!stages.length || !('IntersectionObserver' in window)) return;
  document.documentElement.classList.add('stage-js');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  const paint = (pre, text) => {
    pre.innerHTML = text.replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]))
      .replace(/"([^"]+)":/g, '<span class="k">"$1"</span>:') + '<span class="cur"> </span>';
  };
  const boot = stage => {
    const pre = stage.querySelector('.code'), text = pre ? pre.dataset.code || '' : '';
    if (!pre || reduce) { if (pre) paint(pre, text); stage.classList.add('is-on'); return; }
    let i = 0;
    const step = Math.max(2, Math.ceil(text.length / 45));
    const tick = () => {
      i += step; paint(pre, text.slice(0, i));
      if (i < text.length) setTimeout(tick, 16); else setTimeout(() => stage.classList.add('is-on'), 120);
    };
    tick();
  };
  const switchOn = new IntersectionObserver(entries => entries.forEach(entry => {
    if (entry.isIntersecting) { boot(entry.target); switchOn.unobserve(entry.target); }
  }), { threshold: .55 });
  stages.forEach(stage => switchOn.observe(stage));

  // Leader lines: from the callout towards its target (x, y fractions of the photo, see data/product-anchors.json).
  const enter = (P, A, R) => { // where the segment P->A enters rectangle R
    let t = 0; const d = { x: A.x - P.x, y: A.y - P.y };
    for (const [p, dd, lo, hi] of [[P.x, d.x, R.l, R.r], [P.y, d.y, R.t, R.b]]) if (dd) t = Math.max(t, Math.min((lo - p) / dd, (hi - p) / dd));
    return { x: P.x + d.x * t, y: P.y + d.y * t };
  };
  const HOLD = 2800, GROW = 450, FLASH = 900, EVERY = 3600, state = new Map();
  const draw = (stage, now) => {
    const svg = stage.querySelector('.leads'), callouts = [...stage.querySelectorAll('.specs li[data-anchor]')];
    if (!svg || !callouts.length || getComputedStyle(callouts[0]).position === 'static') {
      if (svg) svg.innerHTML = '';
      stage.classList.remove('is-scanning'); callouts.forEach(li => li.classList.remove('is-active', 'is-flash'));
      return;
    }
    let k = state.get(stage);
    if (!k) {
      k = { i: 0, t0: 0, tf: now + 1500, card: false, hover: false }; state.set(stage, k);
      stage.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') { k.card = true; k.t0 = performance.now(); } });
      stage.addEventListener('pointerleave', () => { k.card = false; k.hover = false; k.tf = performance.now() + EVERY; });
      callouts.forEach((li, n) => {
        li.addEventListener('pointerenter', () => { k.i = n; k.t0 = performance.now(); k.hover = true; });
        li.addEventListener('pointerleave', () => { k.hover = false; k.t0 = performance.now(); });
      });
    }
    let p, alpha = 1;
    if (k.card) { // scanner
      stage.classList.add('is-scanning');
      if (!reduce && !k.hover && now - k.t0 > HOLD) { k.i = (k.i + 1) % callouts.length; k.t0 = now; }
      callouts.forEach((li, n) => { li.classList.toggle('is-active', n === k.i); li.classList.remove('is-flash'); });
      p = reduce ? 1 : Math.min(1, (now - k.t0) / GROW);
    } else { // at rest: a flash now and then
      stage.classList.remove('is-scanning'); callouts.forEach(li => li.classList.remove('is-active'));
      if (reduce || now < k.tf) { svg.innerHTML = ''; return; }
      const q = (now - k.tf) / FLASH;
      if (q >= 1) { callouts[k.i].classList.remove('is-flash'); k.i = (k.i + 1) % callouts.length; k.tf = now + EVERY; svg.innerHTML = ''; return; }
      callouts.forEach((li, n) => li.classList.toggle('is-flash', n === k.i && q < .35));
      p = 1; alpha = q < .15 ? q / .15 : 1 - (q - .15) / .85;
    }
    const li = callouts[k.i], e = 1 - Math.pow(1 - p, 3);
    const S = stage.getBoundingClientRect(), V = stage.querySelector('.vitrine').getBoundingClientRect();
    const R = { l: V.left - S.left, t: V.top - S.top, r: V.right - S.left, b: V.bottom - S.top };
    const [ax, ay] = li.dataset.anchor.split(',').map(Number);
    // The photo sits inside the screen with a 6% margin (padding of .vitrine).
    const A = { x: R.l + (R.r - R.l) * (.06 + .88 * ax), y: R.t + (R.b - R.t) * (.06 + .88 * ay) };
    const L = li.getBoundingClientRect(), l = L.left - S.left, t = L.top - S.top, r = L.right - S.left, b = L.bottom - S.top;
    const P = { x: Math.min(Math.max(A.x, l), r), y: Math.min(Math.max(A.y, t), b) };
    const E = enter(P, A, R), f = n => n.toFixed(1);
    const T = { x: P.x + (A.x - P.x) * e, y: P.y + (A.y - P.y) * e }; // tip of the growing line
    const inside = Math.hypot(T.x - P.x, T.y - P.y) > Math.hypot(E.x - P.x, E.y - P.y);
    const out = inside ? E : T;
    svg.innerHTML = `<g opacity="${alpha.toFixed(3)}"><line x1="${f(P.x)}" y1="${f(P.y)}" x2="${f(out.x)}" y2="${f(out.y)}"/>`
      + (inside ? `<line class="in" x1="${f(E.x)}" y1="${f(E.y)}" x2="${f(T.x)}" y2="${f(T.y)}"/>` : '')
      + (p === 1 ? `<circle cx="${f(A.x)}" cy="${f(A.y)}" r="2.5"/><circle class="ring" cx="${f(A.x)}" cy="${f(A.y)}" r="5.5"/>` : '') + '</g>';
  };
  // Draw only cards that are on screen and switched on.
  const visible = new Set();
  const watch = new IntersectionObserver(entries => entries.forEach(entry => {
    if (entry.isIntersecting) visible.add(entry.target); else visible.delete(entry.target);
  }));
  stages.forEach(stage => watch.observe(stage));
  const loop = now => {
    visible.forEach(stage => { if (stage.classList.contains('is-on')) draw(stage, now); });
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);

  if (reduce) return;
  // Tilt with the mouse; on touch screens, a gentle tilt with the scroll.
  const tilt = (stage, x, y) => { // x, y in -1..1
    stage.style.setProperty('--ry', (x * 16).toFixed(2) + 'deg'); stage.style.setProperty('--rx', (-y * 10).toFixed(2) + 'deg');
    stage.style.setProperty('--px', (x * 14).toFixed(1) + 'px'); stage.style.setProperty('--py', (y * 10).toFixed(1) + 'px');
  };
  stages.forEach(stage => {
    stage.addEventListener('pointermove', e => {
      if (e.pointerType !== 'mouse') return;
      const r = stage.getBoundingClientRect();
      tilt(stage, (e.clientX - r.left) / r.width * 2 - 1, (e.clientY - r.top) / r.height * 2 - 1);
    });
    stage.addEventListener('pointerleave', () => tilt(stage, 0, 0));
  });
  if (matchMedia('(hover: none)').matches) {
    let frame = 0;
    addEventListener('scroll', () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => visible.forEach(stage => {
        const r = stage.getBoundingClientRect(), y = ((r.top + r.height / 2) / innerHeight) * 2 - 1;
        tilt(stage, y * .5, y * .6);
      }));
    }, { passive: true });
  }
})();
