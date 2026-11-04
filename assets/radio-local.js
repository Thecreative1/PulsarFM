/* "Perto de ti": local stations on a radar, nearest first. Runs after the main inline script and uses its globals.
 * The location stays on this device: coordinates only measure distances here, and are never sent or stored.
 * Only the district name is remembered, so the view can reopen in the same place.
 */
(() => {
  'use strict';
  const panel = document.getElementById('local-panel');
  if (!panel) return;

  const ZONE_KEY = 'pulsarfm-zone';
  const DATA_URL = '/data/local-stations.json?v=20261104b';
  const PAGE = 12;
  const RADAR_STATIONS = 12;
  const RADAR_MAX_KM = 420;
  const FAR_KM = 300;
  const SWEEP_SECONDS = 6;
  const SCALES = [10, 15, 20, 30, 40, 50, 75, 100, 150, 200, 300, 400, 500];

  let data = null;
  let loading = null;
  let origin = null;
  let status = '';
  let locating = false;
  let shown = PAGE;
  let failed = false;

  const copy = () => translations[currentLang].local;
  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  const load = () => {
    loading = loading || fetch(DATA_URL)
      .then(response => { if (!response.ok) throw new Error(String(response.status)); return response.json(); })
      .then(json => { data = json; failed = false; return json; })
      .catch(error => { loading = null; failed = true; throw error; });
    return loading;
  };

  const measure = (from, to) => {
    const midLat = (from.lat + to.lat) / 2 * Math.PI / 180;
    const east = (to.lon - from.lon) * Math.cos(midLat) * 111.32;
    const north = (to.lat - from.lat) * 110.57;
    return { km: Math.hypot(east, north), bearing: (Math.atan2(east, north) * 180 / Math.PI + 360) % 360 };
  };

  const sorted = from => data.stations
    .map(station => ({ ...station, ...measure(from, station) }))
    .sort((a, b) => a.km - b.km);

  const formatKm = km => {
    const value = km < 1 ? '< 1' : Math.round(km).toLocaleString(document.documentElement.lang);
    return copy().km.replace('{km}', value);
  };

  // ── Mini radar in the dock: fills the empty wing while nothing plays ──
  const dockButton = document.getElementById('dock-radar');
  let dockStation = null;

  function paintDock(station, nearby) {
    const t = copy();
    dockStation = station;
    document.getElementById('dock-radar-hint').textContent = station
      ? t.dockPlay.replace('{station}', station.name)
      : t.dockAsk;
    dockButton.setAttribute('aria-label', station ? t.dockPlayLabel.replace('{station}', station.name) : t.dockOpenLabel);
    const dots = document.getElementById('dock-radar-dots');
    dots.textContent = '';
    placeBlips(nearby, radarScale(nearby)).forEach(place => {
      const dot = el('span', 'dock-radar-dot');
      dot.style.left = place.x + '%';
      dot.style.top = place.y + '%';
      dot.style.setProperty('--passes', (place.angle / 360 * 4).toFixed(2) + 's');
      dots.append(dot);
    });
    // The beam restarts with the dots, so each one lights up as the beam passes over it.
    const sweep = dockButton.querySelector('.dock-radar-sweep');
    sweep.replaceWith(sweep.cloneNode());
  }

  function refreshDock() {
    if (!dockButton) return;
    const t = copy();
    document.body.classList.toggle('dock-has-radar', !!t);
    dockButton.hidden = !t;
    if (!t) return;
    // Shown at once: the stations file may still be on its way.
    document.getElementById('dock-radar-title').textContent = '📍 ' + t.title;
    const saved = preferenceStorage.getItem(ZONE_KEY);
    if (!origin && !saved) { paintDock(null, []); return; }
    load().then(() => {
      const from = origin || data.districts.find(district => district.name === saved);
      if (!from) { paintDock(null, []); return; }
      const list = sorted(from);
      // The station you actually listen to beats the nearest one on the map.
      const usual = lastPlayed && list.find(station => station.url === lastPlayed.url);
      paintDock(usual || list.find(station => station.url), list.filter(station => station.km <= RADAR_MAX_KM).slice(0, 6));
    }).catch(() => paintDock(null, []));
  }

  if (dockButton) {
    dockButton.addEventListener('click', () => {
      // One press: a known zone plays straight away; otherwise the radar opens. The location is never asked here.
      if (dockStation && playerReady) {
        playStation(dockStation.url, dockStation.name);
        markPlaying();
        return;
      }
      filterRadios('local');
      setTimeout(() => panel.scrollIntoView({ behavior: 'smooth', block: 'start' }), 120);
    });
  }

  function setZone(name, keepLabel) {
    const zone = data.districts.find(district => district.name === name);
    if (!zone) return;
    if (!keepLabel) origin = { label: zone.name, lat: zone.lat, lon: zone.lon };
    preferenceStorage.setItem(ZONE_KEY, zone.name);
    status = '';
    shown = PAGE;
    render();
    refreshDock();
  }

  function locate() {
    if (!navigator.geolocation || locating) return;
    locating = true;
    status = copy().locating;
    render();
    navigator.geolocation.getCurrentPosition(position => {
      locating = false;
      const here = { lat: position.coords.latitude, lon: position.coords.longitude };
      const nearest = sorted(here)[0];
      if (nearest.km > FAR_KM) {
        origin = null;
        status = copy().far;
        render();
        return;
      }
      origin = { label: copy().here, ...here };
      setZone(nearest.district, true);
    }, error => {
      locating = false;
      status = error.code === error.PERMISSION_DENIED ? copy().denied : copy().unavailable;
      render();
    }, { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 });
  }

  // A stream browsers refuse inside an HTTPS page opens in its own tab, outside the player.
  function externalLink(className, station, text) {
    const link = el('a', 'external-station ' + className, text);
    link.href = station.externalUrl;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    return link;
  }

  // ── Radar ──
  function radarScale(blips) {
    const far = blips.length ? blips[blips.length - 1].km * 1.1 : SCALES[0];
    return SCALES.find(scale => scale >= far) || SCALES[SCALES.length - 1];
  }

  function placeBlips(blips, scale) {
    const placed = [];
    for (const blip of blips) {
      let angle = blip.bearing;
      let radius = Math.max(9, blip.km / scale * 46);
      let spot;
      // Stations in the same town would sit on top of each other: step around until they can be told apart.
      for (let tries = 0; tries < 14; tries++) {
        const rad = angle * Math.PI / 180;
        spot = { x: 50 + Math.sin(rad) * radius, y: 50 - Math.cos(rad) * radius };
        if (!placed.some(other => Math.hypot(other.x - spot.x, other.y - spot.y) < 6.5)) break;
        angle += 47;
        radius = Math.min(47, radius + 2.5);
      }
      placed.push({ ...blip, ...spot, angle: (angle + 360) % 360 });
    }
    return placed;
  }

  function buildRadar(list) {
    const t = copy();
    const radar = el('div', 'local-radar');
    radar.setAttribute('role', 'group');
    radar.setAttribute('aria-label', t.radarLabel);
    radar.style.setProperty('--sweep', SWEEP_SECONDS + 's');
    radar.append(el('div', 'radar-rings'), el('div', 'radar-sweep'));
    const blips = list.filter(station => station.km <= RADAR_MAX_KM).slice(0, RADAR_STATIONS);
    if (list.length) {
      const scale = radarScale(blips);
      [1, 2, 3].forEach(step => {
        const label = el('span', 'radar-km', formatKm(scale * step / 3));
        label.style.top = (50 - step * 15.33) + '%';
        radar.append(label);
      });
      placeBlips(blips, scale).forEach(station => {
        const blip = station.url ? el('button', 'radar-blip') : externalLink('radar-blip radar-blip-external', station);
        if (station.url) {
          blip.type = 'button';
          blip.dataset.url = station.url;
          blip.dataset.name = station.name;
        }
        blip.dataset.label = station.url ? station.name : station.name + ' ↗';
        blip.setAttribute('aria-label', `${station.name}, ${station.town}, ${formatKm(station.km)}` + (station.url ? '' : `, ${t.externalLabel}`));
        blip.style.left = station.x + '%';
        blip.style.top = station.y + '%';
        blip.style.setProperty('--passes', (station.angle / 360 * SWEEP_SECONDS).toFixed(2) + 's');
        if (station.x > 58) blip.classList.add('label-left');
        radar.append(blip);
      });
    }
    radar.append(el('span', 'radar-you', origin ? t.you : '?'));
    return radar;
  }

  // ── Station cards ──
  function buildExternalCard(station) {
    const t = copy();
    const card = el('article', 'radio-card');
    card.append(el('h3', '', station.name), externalLink('local-external', station, t.externalListen), el('p', 'local-external-note', t.externalNote));
    return card;
  }

  function buildCard(station) {
    const card = station.url ? createStationCard(station.name, station.url) : buildExternalCard(station);
    const meta = el('p', 'local-meta', station.town + ' · ' + formatKm(station.km));
    card.querySelector('h3').after(meta);
    return card;
  }

  function render() {
    if (panel.hidden || !copy()) return;
    const t = copy();
    panel.textContent = '';
    if (!data) {
      panel.append(el('p', 'local-status', failed ? t.error : t.locating));
      return;
    }
    const list = origin ? sorted(origin) : [];
    const top = el('div', 'local-top');
    const side = el('div', 'local-side');
    side.append(el('h2', 'local-title', '📍 ' + t.title));
    side.append(el('p', 'local-intro', t.intro));
    if (origin) side.append(el('p', 'local-zone', t.from.replace('{zone}', origin.label)));
    const actions = el('div', 'local-actions');
    if (origin) {
      const nearest = el('button', 'local-cta local-cta-main', t.nearest);
      nearest.type = 'button';
      nearest.dataset.action = 'nearest';
      nearest.disabled = !playerReady;
      actions.append(nearest);
    }
    if (navigator.geolocation) {
      const here = el('button', 'local-cta' + (origin ? '' : ' local-cta-main'), locating ? t.locating : t.locate);
      here.type = 'button';
      here.dataset.action = 'locate';
      here.disabled = locating;
      actions.append(here);
    }
    side.append(actions);
    const message = el('p', 'local-status', status);
    message.setAttribute('role', 'status');
    side.append(message);
    const zones = el('details', 'local-zones');
    zones.open = !origin;
    zones.append(el('summary', '', origin ? t.change : t.pick));
    const chips = el('div', 'zone-chips');
    data.districts.forEach(district => {
      const chip = el('button', 'zone-chip', district.name);
      chip.type = 'button';
      chip.dataset.zone = district.name;
      if (origin && origin.label === district.name) chip.setAttribute('aria-pressed', 'true');
      chips.append(chip);
    });
    zones.append(chips);
    side.append(zones, el('p', 'local-note', t.privacy));
    top.append(buildRadar(list), side);
    panel.append(top);
    if (origin) {
      const stations = el('div', 'station-list local-stations');
      list.slice(0, shown).forEach(station => stations.append(buildCard(station)));
      panel.append(stations);
      if (shown < list.length) {
        const more = el('button', 'local-cta local-more', t.more);
        more.type = 'button';
        more.dataset.action = 'more';
        panel.append(more);
      }
    }
    markPlaying();
  }

  function markPlaying() {
    panel.querySelectorAll('.radar-blip').forEach(blip => blip.classList.toggle('playing', blip.dataset.url === playingUrl));
    panel.querySelectorAll('.radio-card').forEach(card => {
      const button = card.querySelector('.play-button');
      card.classList.toggle('playing', !!button && button.dataset.url === playingUrl);
    });
    const main = panel.querySelector('.local-cta-main[data-action="nearest"]');
    if (main) main.disabled = !playerReady;
    // Nothing playing: the wing goes back to the radar, offering the station just heard.
    if (!playingUrl) refreshDock();
  }

  panel.addEventListener('click', event => {
    // The stream opens in its own tab: leaving the player running would play two stations at once.
    if (event.target.closest('.external-station')) {
      if (playingUrl) webampInstance.pause();
      return;
    }
    const fav = event.target.closest('.fav-btn');
    if (fav) { toggleFavorite(fav.dataset.favUrl); return; }
    const station = event.target.closest('button[data-url]');
    if (station) {
      playStation(station.dataset.url, station.dataset.name);
      markPlaying();
      return;
    }
    const zone = event.target.closest('[data-zone]');
    if (zone) { setZone(zone.dataset.zone); return; }
    const action = event.target.closest('[data-action]');
    if (!action) return;
    if (action.dataset.action === 'locate') locate();
    if (action.dataset.action === 'more') { shown += PAGE; render(); }
    if (action.dataset.action === 'nearest' && origin) {
      const first = sorted(origin).find(station => station.url);
      playStation(first.url, first.name);
      markPlaying();
    }
  });

  // ── Favorites view: local stars need a group of their own, because they aren't among the 64 ──
  function addFavoritesGroup() {
    const known = new Set(Object.values(radios).flat().map(([, url]) => url));
    if (![...favorites].some(url => !known.has(url))) return;
    load().then(() => {
      if (!copy() || radioGroups.querySelector('[data-genre="local-favs"]')) return;
      const stations = data.stations.filter(station => favorites.has(station.url));
      if (!stations.length) return;
      const group = el('section', 'radio-group');
      group.dataset.genre = 'local-favs';
      const heading = el('div', 'group-heading');
      heading.append(el('h2', '', '📍 ' + copy().title));
      const list = el('div', 'station-list');
      stations.forEach(station => list.append(createStationCard(station.name, station.url)));
      group.append(heading, list);
      radioGroups.append(group);
      updateFilterState();
      setPlayingCard(playingUrl);
    }).catch(() => {});
  }

  function open() {
    if (!copy()) return;
    load().then(() => {
      if (!origin) {
        const saved = preferenceStorage.getItem(ZONE_KEY);
        const zone = data.districts.find(district => district.name === saved);
        if (zone) origin = { label: zone.name, lat: zone.lat, lon: zone.lon };
      }
      render();
    }).catch(() => render());
    render();
  }

  // The main script calls these; it may have run before this file loaded.
  window.PulsarLocal = { open, refresh: () => { refreshDock(); if (!panel.hidden) render(); }, addFavoritesGroup, markPlaying };
  addFavoritesGroup();
  refreshDock();
  if (activeGenre === 'local') open();
})();
