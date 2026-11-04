# Existing PulsarFM design

The editorial area extends the existing radio site. Listeners may open a guide beside the radio in a dim room or on a phone; preserve its dark background, readable pale text and restrained neon accents.

- Background: `--bg-base: #031317`; panel background near dark teal.
- Text: `--text-primary: #ecfffb`, `--text-muted: #9ad9d3`.
- Accents: `--line-primary: #00ffcc`, `--line-secondary: #00ccff`, `--neon-pink: #ff2d9b`, `--neon-purple: #c044ff`.
- Typography: existing Share Tech Mono with Courier New / monospace fallback.
- Shape: rounded panels, thin borders, subtle glow. Avoid adding decorative animation to reading surfaces.
- Editorial body measure: about 68 characters. Generous heading spacing, smaller metadata.
- Recommendations: image and copy in a horizontal row, stacked on phones, with a single affiliate CTA. Disclosure (owner's choice, 06/10/2026): a short "Contém links de afiliado" note in the date line at the top — always before the first store link — linking to the full disclosure box at the end of the article (`#divulgacao`). Never drop the top note: Amazon and EU advertising rules want it visible before the links.
- Home integration: a neon GEAR corner button (left column, under FLOAT) plus the bilingual footer link, both opening the editorial section in another tab so playback continues. Each genre page also has a GEAR box linking to its matching guide.

## Neon on the frame, calm on the text

Rule agreed with the owner (29/09/2026): the editorial pages must feel like part of PulsarFM, but neon never touches reading surfaces. Too little neon makes the section look like another site; too much tires the eyes and makes recommendations look like ads.

Neon allowed on the page frame (all in `assets/recommendations.css`, "Brand edges" block):

- Header bottom line: purple → cyan → pink gradient with glow (same as the radio's dock separator).
- Brand name and hub `h1`: soft cyan text glow.
- Hub illustration: cyan border with outer glow. `img/gear-editorial.svg` is the same 3D wireframe art as the guides, at 720×520 (see "Creating a new illustration"). Its blue details pulse with opacity only, no JS, disabled under `prefers-reduced-motion`.
- Guide list: on hover/focus only, a cyan→pink bar on the left and a glowing pink number. At rest it stays flat. Each hub entry also shows its category illustration (150px, from the article's `illustration`) before the arrow: dimmed (opacity .8) at rest, full with a cyan glow on hover; hidden below 520px. The related-guides list at the end of each guide has no thumbnails.
- Policy panel: faint purple border.
- Product badges: pink pill with a faint glow.
- Body background: the same faint radial glows as the radio home page (purple top-left, pink top-right, blue bottom).

Keep calm: article body text, checklists, product cards, the comparison table and FAQs — no glow, no animation. Transitions respect `prefers-reduced-motion`.

**Exception agreed with the owner (06/10/2026): product illustrations pulse.** Amazon photos can't be used (Associates terms), so each card shows its category illustration from `img/gear/` (auscultadores, colunas, soundbars, gira-discos, home-studio, acessorios — mapped in `categoryImages` in `data/affiliates.json`). They follow the hub illustration's rules: 480×360, same palette and background, a subtle opacity pulse inside the SVG, and `prefers-reduced-motion` turns it off. The card frame, text and CTA stay static.

**Category bar** (`.guide-nav`, under the header on every `/recomendacoes/` page, added 06/10/2026 at the owner's request): the six guides as neon pills (emoji `navIcon` + short `navLabel`), styled exactly like the genre filter buttons on the radio home page: solid cyan, pink glow on hover, neon green with glow for the current guide (it is frame, not reading surface). On desktop the pills wrap onto more rows (like the radio's genre filter) so no guide is ever hidden; below 900px they stay on one row that scrolls sideways with a fade on the right, and `affiliate-analytics.js` centres the current guide on load. No hamburger menu.

**Quick picks** (`.quick-picks`, after the disclosure): a calm panel (`--bg-panel`, thin border, no glow) with a pink uppercase label, the product name linking to its card and an inline Amazon link. Comparison tables put the store link under the model name in the first column, so it stays visible when the table scrolls sideways.

## Creating a new illustration

Every guide and product category has its own illustration in `img/gear/`: a 3D wireframe in dark blue, chosen by the owner on 04/11/2026 from a reference image. These files are generated, so never edit them by hand. A new one is a new scene in `tools/gen_gear_art.py`, built from the existing objects and shapes (`lathe`, `tube`, `rbox`, `plate`); the renderer is `tools/gear_wire.py`. Run `python tools/gen_gear_art.py <name>` (needs `numpy` and `opencv-python`; the site itself doesn't).

- **Canvas and palette** live in `tools/gear_wire.py` and apply to every file: `480×360` (720×520 for `gear-editorial`), background `#0F1115`, object fill `#0A1A30`, white outline `#EAF4FF`, mesh `#1F8FFF`, solid details `#1FA2FF`. Don't vary them per object. No text.
- **Tron floor.** Every file gets the same background from `tron_floor` in the renderer: a perspective grid fading into a lit horizon, with a soft glow under the object. The grid turns with the object's `yaw` so it runs along the object's edges (`floor_yaw=0` would point it straight at the horizon). It stays dimmer than the object's mesh.
- **One subject, generic.** The object fits inside x 64–416 and y 36–306 by itself (`Scene.fit`). Draw the kind of product, never a copy of a real model. Mark only one or two details as `hot` (record label, speaker cone, meter, ribbon): those get the solid blue and the pulse.
- **Keep the mesh light.** About 30 KB per file at most, which is around 9 KB gzip. Fewer `meridians`, `rings` and grid lines is the way down, and it also helps at small sizes.
- **Motion:** only the opacity pulse on `hot` details, set by the renderer, and it stops under `prefers-reduced-motion`.
- **Accessibility:** the `<title>` describes the object ("… em wireframe azul"). In product cards the `alt` comes from `categoryImages`; in the hub list the image is decorative (`alt=""`).
- **Check it alone** in the browser at full size and at 150px (hub thumbnail size) before wiring it up. If the object isn't recognisable at a glance, redraw — early drafts here produced a speaker that read as a robot face and RCA plugs that read as scissors.
- Wire it up: `categoryImages` in `data/affiliates.json` (product cards) and `illustration` on the article (hub list). The generator fails if a guide's illustration file is missing or a published product's category has no illustration.
