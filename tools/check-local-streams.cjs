/* Do the "Perto de ti" stations still play? Run monthly, or before touching data/local-stations.json:
 *   node tools/check-local-streams.cjs <playwright node_modules dir>
 * Loads each stream as Webamp does (HTTPS page, crossOrigin) and waits for the audio to advance. Streams rot constantly.
 * Stations with an externalUrl open outside the player: their stream is only asked to answer with audio, and their
 * HTTPS address is tried too, because the day it plays they become full stations.
 */
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require(path.join(process.argv[2], 'playwright'));
const root = path.resolve(__dirname, '..');

const answersWithAudio = url => new Promise(resolve => {
  const request = http.get(url, { headers: { 'User-Agent': 'Mozilla/5.0' }, timeout: 15000 }, response => {
    const audio = response.statusCode === 200 && /^audio\//.test(response.headers['content-type'] || '');
    response.destroy();
    resolve(audio ? '' : 'status-' + response.statusCode);
  });
  request.on('timeout', () => request.destroy(new Error('timeout')));
  request.on('error', error => resolve(error.message));
});

(async () => {
  const { stations: all } = JSON.parse(fs.readFileSync(path.join(root, 'data/local-stations.json'), 'utf8'));
  const stations = all.filter(station => station.url);
  const external = all.filter(station => station.externalUrl);
  const httpsVersion = station => station.externalUrl.replace(/^http:/, 'https:');
  const browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
  const context = await browser.newContext();
  await context.route(/googletagmanager\.com|google-analytics\.com|api\.country\.is/, route => route.abort());
  const page = await context.newPage();
  await page.goto('https://pulsarfm.eu/privacidade.html', { waitUntil: 'domcontentloaded' });
  const results = await page.evaluate(async list => {
    const test = url => new Promise(resolve => {
      const audio = new Audio();
      audio.crossOrigin = 'anonymous';
      audio.muted = true;
      let done = false;
      const finish = why => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        audio.removeAttribute('src');
        audio.load();
        resolve({ url, why });
      };
      const timer = setTimeout(() => finish('timeout'), 15000);
      audio.addEventListener('timeupdate', () => { if (audio.currentTime > 0.3) finish(''); });
      audio.addEventListener('error', () => finish('error-' + (audio.error ? audio.error.code : '?')));
      audio.src = url;
      audio.play().catch(() => {});
    });
    const out = [];
    let index = 0;
    // Few at a time: Chrome allows six connections per host and many stations share one.
    await Promise.all(Array.from({ length: 5 }, async () => {
      while (index < list.length) out.push(await test(list[index++]));
    }));
    return out;
  }, [...stations.map(station => station.url), ...external.map(httpsVersion)]);
  await browser.close();
  const upgrades = external.filter(station => results.some(result => result.url === httpsVersion(station) && !result.why));
  const failed = results.filter(result => result.why && stations.some(station => station.url === result.url));
  for (const result of failed) {
    const station = stations.find(item => item.url === result.url);
    console.log(`FAIL ${result.why}  ${station.name} (${station.town})  ${station.url}`);
  }
  console.log(`${stations.length - failed.length} of ${stations.length} stations playing`);
  let externalFailed = 0;
  for (const station of external) {
    const why = await answersWithAudio(station.externalUrl);
    if (why) externalFailed++;
    console.log(`${why ? 'FAIL ' + why : 'OK'}  ${station.name} (${station.town}, opens outside the player)  ${station.externalUrl}`);
  }
  for (const station of upgrades) console.log(`NOW ON HTTPS: ${station.name} plays at ${httpsVersion(station)}. Make it a full station.`);
  // One silent station is normal on any given day: a retry tomorrow tells a blip from a dead stream.
  process.exitCode = failed.length || externalFailed ? 1 : 0;
})().catch(error => { console.error(error); process.exit(1); });
