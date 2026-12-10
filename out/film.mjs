// Films a live round of the local game copy: node out/film.mjs <out_dir> <seconds> <url>
// Waits for the page (15 s) and for the next minute (a round starts at second 0), then saves a JPEG of the
// wheel area every 250 ms. Chrome profile in out/ (gitignored), like out/shoot.mjs.
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
const [outDir, secs, url] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const PORT = 9300 + Math.floor(Math.random() * 500);
const CHROME = process.env.CHROME ?? (process.platform === 'darwin' ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'C:/Program Files/Google/Chrome/Application/chrome.exe');
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORT}`,
  '--remote-allow-origins=*', '--window-size=1920,1080', '--hide-scrollbars', `--user-data-dir=${resolve('out', `chrome-profile-film-${Date.now()}`)}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  let tabs;
  for (let i = 0; i < 150 && !tabs; i++) { await sleep(200); try { tabs = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); } catch {} }
  const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r, { once: true }));
  let id = 0; const waits = new Map();
  ws.addEventListener('message', (e) => { const m = JSON.parse(e.data); if (waits.has(m.id)) { waits.get(m.id)(m); waits.delete(m.id); } });
  const send = (method, params = {}) => new Promise((r) => { const i = ++id; waits.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  await sleep(15000);
  while (new Date().getSeconds() !== 0) await sleep(200);
  const t0 = Date.now(); let n = 0;
  while (Date.now() - t0 < secs * 1000) {
    const shot = await send('Page.captureScreenshot', { format: 'jpeg', quality: 70, clip: { x: 450, y: 70, width: 1000, height: 910, scale: 0.6 } });
    writeFileSync(join(outDir, `f${String(n++).padStart(3, '0')}_${((Date.now() - t0) / 1000).toFixed(1)}s.jpg`), Buffer.from(shot.result.data, 'base64'));
    await sleep(250);
  }
  // the results bar at the end: the newest result is the first number
  const bar = await send('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 990, width: 1920, height: 90, scale: 1 } });
  writeFileSync(join(outDir, 'results_bar.png'), Buffer.from(bar.result.data, 'base64'));
  console.log('frames', n);
  ws.close();
} finally { chrome.kill(); }
