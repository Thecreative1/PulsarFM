# PulsarFM — AI Assistant Guide

Neon retro web radio: single-page app with the Webamp player (Winamp clone) +
Butterchurn (Milkdrop) visualizer. 64 curated live stations in 8 genres (8 per
genre = two full rows of 4 on desktop — keep the per-genre count equal so the
grid stays uniform), PT/EN/ES
multilingual, hosted on **GitHub Pages**. The owner's goal is to monetize (AdSense)
while preserving the neon/synthwave aesthetic.

**Read this whole file before editing.** This codebase looks simple (static
HTML) but has several non-obvious traps, all documented below. Every bug listed
here was hit at least once — do not reintroduce them.

## Golden rules

1. **Canonical host is `https://pulsarfm.eu` — NO www.** The CNAME is the apex
   domain; `www` 301-redirects to it. Never write `www.pulsarfm.eu` in any URL
   (canonical, OG, JSON-LD, sitemap, robots.txt, share links, genre pages).
2. **Never add a station without verifying its stream first** (see below).
   Stream URLs rot constantly. HTTPS only — mixed content is blocked.
3. **Station data lives in THREE places** that must stay in sync:
   - the `radios` JS object in `index.html`
   - the static `<article class="radio-card">` fallback cards in `index.html`
     (SEO fallback; replaced by JS on load)
   - the genre landing pages — regenerate them, don't hand-edit (see below)
4. **Keep the neon vibe.** Colors come from CSS variables in `:root`
   (`--line-primary` cyan, `--neon-pink`, `--neon-purple`, `--neon-green`).
   New UI must use them. Font is 'Share Tech Mono'. Favorites use gold
   `#ffd93b` as a deliberate warm accent — the only non-palette color.
5. **The owner commits and pushes himself** (terse messages like "2", "3").
   Leave changes in the working tree unless he asks you to commit.
6. **Deploy = push to `main`.** GitHub Pages builds in ~1–2 min (up to 7 on
   2026-12-13; run `tools/indexnow.py` only once the live page shows the change), but the CDN
   caches pages for 10 min AND browsers cache aggressively. When the owner
   says "still broken" right after a deploy, suspect cache first — tell him to
   hard-refresh (Ctrl+Shift+R) before debugging anything. But first check
   the commit actually left this computer: `git status -sb` showing
   `[ahead N]` means nothing is live yet (2026-12-04: "I don't see the new
   photos" was an unpushed commit). `tools/indexnow.py` refuses to run in that state.
7. **Show before changing.** A new idea for a page (layout, feature, visual) is
   first shown as a local preview only: a copy under `proto/` (git-ignored,
   served at `http://localhost:4173/proto/...`), with the real files untouched.
   The owner looks at it and decides; only then is it built into the site.

## File map

```
index.html            — the whole app: CSS + HTML + JS in one file
privacidade.html      — privacy policy (GDPR), standalone neon page
404.html              — neon "sem sinal" page GitHub Pages serves for unknown addresses (noindex, not in the
                        sitemap, no trackers; every URL in it must be absolute)
radios-*/index.html   — 8 SEO genre landing pages, PT (GENERATED — do not hand-edit)
en/*-radio/index.html — the same 8 pages in English (GENERATED, same generator)
tools/gen_genre_pages.py — generator for the genre pages (run: python tools/gen_genre_pages.py)
assets/site-stats.js  — cookie-free GoatCounter totals, every page except 404 and the PT privacy page (see GDPR section)
assets/radio-local.js, radio-local.css — the "Perto de ti" radar view (see below)
data/local-stations.json — the local stations for it, one reviewed entry per station
tools/check-local-streams.cjs — do the local stations still play? Run monthly
tools/refresh_product_images.py — asks the Amazon Creators API for product photo URLs → data/product-images.json
                        (daily via .github/workflows/refresh-product-images.yml; needs the AMAZON_CREDENTIAL_* secrets)
tools/check_product_stock.py — read-only: which published products the API doesn't show as new and in stock, per guide
docs/negocio/         — audit, metrics, SEO and money plans. Git-ignored ON PURPOSE: the repo is public and the site serves docs/
tools/product_stage.py, assets/product-stage.js — the product photo stage on guide cards (PT + ES)
data/product-anchors.json — where each spec callout points on a product photo; data/product-specs.es.json — ES words for them
data/winamp.json      — copy for the Winamp/Milkdrop landing pages (/winamp-online/, /en/ and /es/ versions, built by gen_genre_pages.py)
tools/gen_gear_art.py — generates the wireframe art in img/gear/ (framed) and img/gear/stage/ (3 angles, no background), plus img/gear-editorial.svg (renderer: tools/gear_wire.py;
                        needs numpy and opencv-python). Never hand-edit those SVGs
tools/indexnow.py     — pings Bing/IndexNow with changed pages; run after a push is live
                        (default: pages changed in the last commit; --all, --since <rev>)
BingSiteAuth.xml, 50e4b799….txt — Bing Webmaster verification + IndexNow key. Never delete.
sitemap.xml           — 75 URLs; dates come from SITEMAP_LASTMOD in tools/gen_spain.py
robots.txt            — points to the sitemap (apex domain)
manifest.webmanifest  — PWA manifest
img/                  — pulsar-logo.webp/png (hero), pulsar-og.jpg (social), icon-*.png (PWA)
skins/                — 21 Winamp .wsz skins for the SKINS drawer (list in `skins` array in index.html).
                        pulsarfm.wsz is OUR skin and the default (`DEFAULT_SKIN`, loaded as Webamp's
                        `initialSkin`; a stored `pulsarfm-skin` choice wins). It is GENERATED by
                        tools/gen_skin.py (Pillow; `--sheet` draws a contact sheet in proto/skin/) — never edit the .wsz.
                        The others come from the Winamp Skin Museum (skins.webamp.org): download
                        r2.webampskins.org/skins/<md5>.wsz (the museum ID is the file's MD5 — check it),
                        confirm main.bmp and no executables inside. The museum CDN has no CORS, so
                        skins must be local files, never hotlinked.
.claude/launch.json   — preview server config (python -m http.server 4173)
```

## Webamp traps (the #1 source of bugs)

Webamp is loaded from unpkg (`webamp@2.3.1/built/webamp.bundle.min.js`).
Butterchurn + presets also from unpkg. Pinned versions — don't bump casually.

- **Webamp does NOT render into the node you pass.** It creates `#webamp`
  directly under `<body>`. Selectors like `#winamp > div` match nothing.
  The `#winamp` div is only used by Webamp to compute initial centering,
  and by us as the visual "dock panel" (fixed, opaque, `z-index: 999`).
  Webamp **empties** that node on render — never put children in `#winamp`.
  Dock decorations (now-playing/clock wings) live in the sibling `#dock-deco`,
  which shares the dock's geometry rule. The dock width must equal
  `#container`'s (`calc(100% - 48px)`, `- 32px` ≤560px, border-box) and
  `layoutPlayerWindows()` centers on `documentElement.clientWidth` (not
  `innerWidth`, which includes the scrollbar) so the bezel lines up.
- **z-index layering (dock mode):** dock panel `#winamp` = 999, `#webamp`
  (player) = 1000 (via the `zIndex` constructor option + CSS `!important`),
  `#container` = 1001 (so corner buttons stay clickable). Consequence: any
  fixed overlay (skin drawer, modals) needs **z-index > 1001** or it opens
  BEHIND the content panel when docked. Skin drawer = 1600, consent = 2000.
- **`windowLayout` constructor option is unreliable**: it is ignored for the
  Milkdrop window (registers after the constructor runs). Layout is instead
  applied post-render by `layoutPlayerWindows()`, which dispatches directly
  on the internal store:
  `webampInstance.store.dispatch({type:"UPDATE_WINDOW_POSITIONS", positions:{main:{x,y},...}, absolute:true})`
  and `{type:"WINDOW_SIZE_CHANGED", windowId:"milkdrop", size:[w,h]}`.
- **Resize units are SEGMENTS, not pixels**: width unit = 25px, height unit =
  29px added to the 275×116 base. Milkdrop desktop size `[7, 8]` = 450×348.
- **`layoutPlayerWindows()` must be called** after render, on window resize
  (debounced, skipped in trip mode), and when re-docking from float mode —
  otherwise dragged windows stay stuck behind `#container`.
- **Two canvases exist inside `#webamp`**: a tiny oscilloscope canvas in the
  main window and the real Milkdrop canvas. Always select the Milkdrop one
  with `#webamp .gen-window canvas` — never bare `#webamp canvas`.
- **Inline transforms trap `position: fixed`** (even identity transforms).
  Webamp window wrappers all have inline `transform: translate(...)`. Trip
  mode neutralizes the Milkdrop ancestor chain with
  `body.trip-active #webamp div:has(.gen-window), body.trip-active #webamp .gen-window { transform: none !important; }`.
  If a fixed element inside `#webamp` renders in a weird offset position,
  this is why.
- The dock/float toggle works by toggling `body.player-floating`; in dock
  mode `#webamp` itself is `position: fixed`. Player windows keep their store
  coordinates across the toggle — hence the re-layout on dock.
- `webamp.onClose()` re-opens the player after 300ms (intentional: the player
  IS the product, closing it would strand the user).

## Adding / replacing a station

1. Verify the stream (Python, from repo root):
   ```python
   import urllib.request
   req = urllib.request.Request(URL, headers={"User-Agent":"Mozilla/5.0","Icy-MetaData":"1","Range":"bytes=0-1023"})
   urllib.request.urlopen(req, timeout=8)   # want 200/206 + audio/* content type
   ```
   Reject: 4xx, SSL errors, timeouts, `http://` URLs.
   Then confirm in a real browser what the player does: an `Audio()` with
   `crossOrigin = "anonymous"` must fire `loadeddata` (Milkdrop needs CORS).
   Redirecting URLs can pass the Python check and still fail in the browser:
   laut.fm must use the direct `https://<name>.stream.laut.fm/<name>` form,
   never `stream.laut.fm/<name>`. **Every redirect hop needs CORS**: if the
   first URL answers 302 without `Access-Control-Allow-Origin`, the browser
   blocks the whole chain (this broke Lofi Radio, NRJ France and Radio FG
   until 2026-10-06) — point at the hop that has CORS, never at a URL with an
   expiring token. A Python certificate error on stream.nightride.fm is local
   (the browser accepts it). SomaFM blocks short/script user agents and the
   in-app browser (its UA contains "Claude/"), but serves real Chrome,
   Firefox and Safari with CORS — check it with a full browser UA, not by
   playing it in the in-app browser.
2. Update the `radios` object in `index.html` (name + URL).
3. Update the matching static `<article class="radio-card"><h3>Name</h3></article>` in `index.html`.
4. Update `GENRES` in `tools/gen_genre_pages.py` (name + one-line PT
   description; each genre also has a `faq` list of 3 (question, answer)
   tuples rendered as a visible FAQ section + FAQPage JSON-LD) AND the
   matching entry in `GENRES_EN` (same station order — the generator asserts
   the count), then run `python tools/gen_genre_pages.py`.
5. If the total station count changed, update "64 estações/64 live stations"
   in: `<title>`, meta description, hero intro (static + translations, including
   `data/radio.en.json`, `data/radio.es.json` and `data/winamp.json`),
   `pageTitle`/`metaDesc` in the translations (applyLanguage sets the tab
   title and meta description; PT must match the static tags),
   og:description, JSON-LD description, `manifest.webmanifest`.
6. Bump `<lastmod>` in `sitemap.xml`.

## Perto de ti (local stations)

A virtual filter (`?genre=local`, PT and EN only) with a radar: a beam sweeps around the listener and each station's
light sits at its real distance and direction. Press a light or a card and it plays in the same Webamp, with Milkdrop.
These stations live only in `data/local-stations.json`, loaded on demand: they are NOT in `radios`, the 64-station grid
stays untouched and its per-genre rule doesn't apply.

- **Location stays on the device.** `navigator.geolocation` runs only after a click on "Usar a minha localização".
  Coordinates measure distances locally, are never sent and never stored; only the district name is saved
  (`pulsarfm-zone`). The privacy pages say so: keep them true. Never replace this with an IP lookup: Country.is is
  approved for the country only.
- **Adding a station:** the rules for streams above apply, plus: the stream's `icy-name` must match the station (the
  directory is often wrong, and a stream can turn out to be another station's), and the town must be confirmed by the
  station's site or by ERC. Leave a station out rather than guess. Directory `http://centova.radio.com.pt:9xxx/` entries
  often have a working `https://centova.radio.com.pt/proxy/xxx?mp=/stream`.
- **Rádio Santiago (Guimarães), the owner's first choice, is waiting for its stream to come back:** its only stream is `http://eu6.fastcast4u.com:5002/stream`, plain HTTP without CORS, which browsers block inside an HTTPS page. On 2026-11-04 it played when opened directly, then refused connections from about 17:03. The owner decided that it goes in as soon as it answers again, as `externalUrl` instead of `url`: a hollow light and an outlined link that open the stream in a new tab and pause the player, with no Webamp, no Milkdrop, no star, never suggested by the mini radar or "Tocar a mais próxima". The code is live and unused. To turn it on, confirm in a browser that the link plays, add this line to `data/local-stations.json` and bump `DATA_URL` in `assets/radio-local.js`: `{"name": "Rádio Santiago", "town": "Guimarães", "district": "Braga", "lat": 41.44, "lon": -8.29, "externalUrl": "http://eu6.fastcast4u.com:5002/stream"}`. It is the only exception allowed, and a test guards that. If it ever offers HTTPS with CORS, it becomes a normal `url` (once listed, the monthly check says so if the same address starts answering over HTTPS). No `homepage`: radiosantiago.com now hosts a gambling site.
  plain HTTP, which browsers block on an HTTPS page (checked 2026-11-04). It goes in the moment the station offers HTTPS with CORS.
- Stations with a star but outside the 64 appear in a `local-favs` group, only in the favorites view.
- **Mini radar in the dock's left wing** (`#dock-radar`, wide screens): replaces the empty "A tocar" while nothing plays. One press: with a known zone it plays the last local station heard, or else the nearest; with no zone it opens the radar. It never asks for the location by itself. Browsers forbid audio without a press, so nothing autoplays.

## Layout rules learned the hard way

- Genre grid: `grid-template-columns: repeat(N, minmax(0, 1fr))` — the
  `minmax(0, …)` is required; plain `1fr` lets long station names blow the
  grid out of the container at mid viewports.
- Single-genre filter view: `#radio-groups.single-genre` makes the visible
  group full-width with a responsive station grid (`auto-fill, minmax(220px, 1fr)`).
  The class is toggled in `updateFilterState()`.
- Corner buttons (SCAN/SKINS/FLOAT/GEAR left; PT-EN/TRIP/SHARE/SLEEP right) are
  absolute in `#container`, base rule `.scan-btn, .lang-switcher` sets
  `top:16px` and `z-index:2` (must stay above the hero logo or mobile taps
  fail). A new corner button needs `.scan-btn.<yourclass>` specificity to
  override `top`, and goes at top 16/52/88/124…
- Breakpoints: **760px** is the player breakpoint (desktop cluster is 725px
  wide: 275 column + 450 milkdrop). `isMobile` in JS uses `< 760` for the
  initial `windowLayout` (eq/playlist start closed on mobile);
  `layoutPlayerWindows()` re-checks `window.innerWidth` live. `--stack-height`:
  380px desktop, 300px below 760px. 820px/560px queries handle content only.
- In `applyLanguage()`, `updateFilterState()` must run AFTER
  `renderStations()` (rendering recreates the groups unhidden).

## Editorial voice

Any copy written for PulsarFM (guides, product descriptions, FAQs, hub and
genre-page text) follows the persona in **`docs/VOZ.md`**: someone born in the
early/mid 80s who lived the Winamp/MP3/rave era and loves modern tech. Useful
information first, personality second; dry humour, short sentences, at most
one or two retro references per guide. Never marketing clichés, never
invented personal experiences or product tests. Legal text (affiliate
disclosure, privacy) stays neutral. Keep SEO titles and FAQ questions
search-shaped; the voice goes in the answers.

## i18n

All user-facing strings live in the `translations` object (`pt` / `en` / `es`; EN data in `data/radio.en.json`, ES data in `data/radio.es.json`) in
`index.html`. `applyLanguage()` re-renders everything and must update any new
translatable element — add your element's update line there. Static HTML holds
the PT version (also the SEO fallback). Genre pages exist in PT (`/radios-*/`)
and EN (`/en/*-radio/`), linked with hreflang (x-default = PT) and a language
link in the breadcrumb. EN pages have no GEAR box (guides are PT/Amazon.es) and
their CTAs open the static English home `/en/`. `?lang=en` still works and lands
on `/en/`. In EN mode the home's genre links point to the EN pages
(`genrePagesEn`). The Spanish and English radios are generated at `/es/` and `/en/` from the same homepage by `render_home()` in `tools/gen_spain.py`. Spanish genres extend the existing generator; Spanish guides/categories/privacy live under `/es/`. Reviewed equivalents are in `data/locale-routes.json`. Rebuild all editions with `python tools/build_site.py`. The radio PT | ES links change language in place; the existing EN button stays supported.

SEO copy deliberately mixes pt-PT and pt-BR vocabulary ("em direto" + "ao
vivo", "telemóvel" + "celular", "eletrónica" + "eletrônica") to capture
Brazilian searches — keep both variants when editing titles, descriptions
and the genre-page FAQs.

## localStorage keys

`pulsarfm-lang` (pt|en|es — written ONLY on a manual language click, never on page view;
`pulsarfm-lang-v`=2 marks the new format, older values are dropped once by `radio-region.js`) ·
`pulsarfm-market` (pt|es; EN return market) · `pulsarfm-skin` (skin file path) ·
`pulsarfm-floating` (bool) · `pulsarfm-consent` (granted|denied) ·
`pulsarfm-zone` (district name for Perto de ti, never coordinates) · `pulsarfm-favs` (JSON array of stream URLs) · `pulsarfm-last` (JSON {url,name})

## GDPR / monetization (the reason this site exists)

- GA4 (`G-YRD1BYXB78`) runs with **Consent Mode v2, default all-denied**, on
  every page. The home, guides, genre and Winamp pages all ask for consent (search
  visitors land on them first; `assets/affiliate-analytics.js` handles the
  answer outside the home); a stored choice is honored everywhere. Never add a tracker outside this mechanism.
  One exception, asked for by the owner (2026-12-13): `assets/site-stats.js`, cookie-free GoatCounter totals. On since
  then with code `pulsarfm`, never another project's code; not counted after a refusal.
  Ad blockers stop it, the owner's Chrome included (2026-12-13): "my visit doesn't show" is usually that, not a bug. The privacy pages must mention it
  exactly while `GOATCOUNTER_CODE` is set (a test checks). Details: `docs/AFILIADOS.md`, "GoatCounter".
- The AdSense slot is **commented out** in `index.html` (search "Ad slot") with
  instructions — it needs the owner's approved `ca-pub` ID. The neon-framed
  `.ad-slot` CSS is ready. One slot between the radio grid and SEO blocks;
  do not add ads above the player.
- Ko-fi float button (bottom right) and footer link: `https://ko-fi.com/pfm80`.
- Privacy contact e-mail is in `privacidade.html`.

## Verifying changes locally

- Preview: the `pulsarfm` config in `.claude/launch.json` serves the repo at
  `http://localhost:4173` (`python -m http.server 4173`).
- Browser caches this site hard — when re-testing after an edit, load
  `/?v=<timestamp>` to cache-bust.
- Headless screenshots may time out while Butterchurn's WebGL canvas is
  animating — verify with DOM queries (getBoundingClientRect, elementFromPoint)
  instead of pixels.
- Deep links to test: `/?genre=rock` (filter), `/?genre=favs` (favorites).
- Fullscreen (trip mode) cannot be triggered headlessly; validate by adding
  `document.body.classList.add('trip-active')` and measuring the
  `.gen-window canvas` rect against the viewport.

## Feature inventory (so you don't rebuild what exists)

Genre filter bar + favorites filter · per-card favorite stars · SCAN (random
station) · SKINS drawer (21 .wsz, our own PulsarFM skin first and default, persisted, kept on screen) · dock/float player modes ·
TRIP mode (fullscreen visualizer) · SLEEP timer (15/30/60 min → pause) ·
resume-last-station chip · SHARE button (Web Share API + clipboard fallback) ·
PT/EN switch · consent banner · PWA manifest · 8 SEO genre pages (PT + EN) ·
static English home `/en/` · Winamp/Milkdrop landing page (PT/EN/ES) · Perto de ti radar (88 local stations) ·
`?genre=` deep links with URL sync · dock bezel + side wings (now playing,
clock; ≥1180px) · idle Milkdrop overlay (`.md-idle`, injected next to the
Butterchurn canvas and re-attached by a MutationObserver; click = resume
last station or random) · GEAR corner link → `/recomendacoes/` (new tab so
the radio keeps playing; mobile logo is `min(34%,150px)` to clear 4-high
columns) · per-genre GEAR box on genre pages (`GEAR` dict in the generator
maps each genre page to a `/recomendacoes/<guide>/`) · home "Guias de áudio" SEO card
(last `seo` entry, `guides: [{href,label}]`; PT in `index.html`, ES in `data/radio.es.json`,
EN uses `guides: "market"`): crawlable links from the strongest page to all 13 guides —
add a new guide there too. Sitemap dates come from `SITEMAP_LASTMOD` in `tools/gen_spain.py`. ·
product photo stage on guide cards (Amazon photo via the Creators API, real-data callouts with
lines to the product, typed spec code, CRT power-on, flash at rest, scanner + tilt on hover).

## Affiliates / recommendations

`recomendacoes/` = content hub with 13 guides (the "product categories").
Strategy (agreed with owner): editorial guides with affiliate links inside —
NOT a product-grid "loja" (thin affiliate content hurts SEO/AdSense).
Guides are GENERATED by `tools/gen_recommendations.py` from
`data/affiliates.json` + `data/recommendations.json` — never hand-edit
`recomendacoes/**`. Full workflow in `docs/AFILIADOS.md`. **Monetized via Amazon.es Associates.** PT keeps `pulsarfm-21`; ES uses the owner-confirmed `pulsarfmes-21`, validated in `data/affiliate-markets.json` by `tools/market_config.py`. Never substitute one market tag for the other or invent an ID. Products carry an `asin` and the generator builds
`https://www.amazon.es/dp/<ASIN>/?tag=pulsarfm-21` with
`rel="sponsored nofollow noopener noreferrer"`. No prices on the pages.
**Product photos (since 2026-12-04):** a card shows the real Amazon photo ONLY from the URL the
Creators API returns (`data/product-images.json`, refreshed daily), served by Amazon's server,
never downloaded, cropped, filtered or recoloured, with an "Imagem: Amazon.es" credit. Its callouts
are real comparison-table data, each pointing at its part of the product (`data/product-anchors.json`;
a new product with a photo needs its targets, a test enforces it). Design: `docs/DESIGN.md`
"Product photo stage"; rules and setup: `docs/AFILIADOS.md` "Fotografias dos produtos". Products
without an API photo keep the per-category 3D wireframe illustrations in `img/gear/`, mapped by
`categoryImages`; their dark blue palette, chosen by the owner, is the deliberate exception to rule 4.
The privacy pages say the browser loads these photos from Amazon: keep that true. Some ASINs answer
`ItemNotAccessible` in the API (Amazon hides them; 9 on 2026-12-04, Sony/Samsung/Sennheiser among them):
they keep the wireframe. The owner decided not to swap an ASIN to a third-party listing just to get a photo.
`bestFor`/`pros`/`cons` are data-only. Spanish editorial copy is in `data/recommendations.es.json`; published ASINs come from the existing catalog and manufacturer sources must accompany the localized facts. The Spanish generator adds visible pros/cons and comparison tables; no static Amazon prices. Guides have `seoTitle`/`metaDescription`
(title tag only; H1 stays `title`), `quickPicks`, `related` and
`comparison.rowProducts` — see `docs/AFILIADOS.md`.
**Reinforcing a guide** ("reforça o guia de X"): follow "Reforçar um guia existente" in `docs/AFILIADOS.md`: searches,
stock and maker facts, local preview PT + ES, then one OK to apply and a separate OK to publish.
**New guide:** follow "Criar um guia novo" in `docs/AFILIADOS.md` (start from
`templates/article.json`; new category art is a new scene in `tools/gen_gear_art.py`,
rules in `docs/DESIGN.md` "Creating a new illustration"). The generator refuses a
guide missing `navLabel`/`navIcon`/`illustration`/`seoTitle`/`metaDescription`/
`related`/`quickPicks`, an orphan guide, or a product category without art —
fix the data, don't loosen the check.
Before adding a product, verify on amazon.es that the ASIN is in stock and
not only sold second-hand ("Segunda mano"). The Amazon Associates statement
("Como Afiliado da Amazon…") must stay in the disclosure, hub and privacy page.
**Amazon's report hides low volumes:** 30 days can show 0 while 68 days show 31 clicks (2026-12-13). Judge PulsarFM on
long ranges (max 90 days) with both tags ticked before calling anything broken.
Tests: `python -m pytest -q tests` + `node --test tests/affiliate-analytics.test.cjs tests/site-stats.test.cjs`.
Design rule for these pages: neon on the frame, calm on the text — see
`docs/DESIGN.md` before adding any glow. Guides open on a stage (object on the Tron
floor plus quick picks); see "Guide pages: the stage" there. CSS-only changes need no
regeneration, but `/assets/recommendations.css` is cached hard: bump its `?v=` in
`templates/recommendations/page.html` when you change it, then rebuild.


Spanish editorial navigation mirrors all 13 Portuguese guides in order, selection, illustrations and quick picks; the two existing specialist Spanish guides remain supplementary. The 75 localized products reuse catalog ASINs; never change the original listing verification dates when merely translating. Preserve all existing Spanish URLs. Build-time parity validation in gen_spain.py must stay enabled. Current sitemap: 75 pages including 40 Spanish.


Homepage language precedence: explicit lang query, explicit /es/ or /en/ path, saved language, then Country.is detection on a fresh neutral / visit. "Saved language" means a manual click only: until 2026-10-28 every page view saved its language, so one visit to any /es/ page locked the homepage into Spanish — never persist the language from a URL, a page view or country detection. Country.is was expressly approved by the owner on 12/10/2026. It reads only the country code, uses no cookies/referrer, times out after 2 seconds and must never overrule a manual choice. EN returns to the PT/ES market of origin; preserve pulsarfm-market and return_lang=es through genre/player links. Run tools/check-language-navigation.cjs with the Playwright module directory before deployment and against https://pulsarfm.eu after deployment. Country cases are mocked; its separate connectivity probe makes one real approved request.
