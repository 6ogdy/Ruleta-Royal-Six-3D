// Full-size 1920x1080 screenshots of the local game copy at the start of a live round,
// when the 3D wheel is on screen and no pop-up covers it.
// node out/shoot.mjs <out_dir> <name>=<url> [<name>=<url> ...]
// Each page is kept open at least 15 s (model load), then captured at second 1-6 of a minute
// (the live round begins at second 0; measured on the live game).
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const [outDir, ...jobs] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const PORT = 9300 + Math.floor(Math.random() * 500);
const profile = resolve('out', `chrome-profile-shoot-${Date.now()}`);  // fresh each run (a reused profile hands off to a running Chrome), always under out/ (gitignored)
const CHROME = process.env.CHROME ?? (process.platform === 'darwin' ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'C:/Program Files/Google/Chrome/Application/chrome.exe');
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORT}`,
  '--remote-allow-origins=*', '--window-size=1920,1080', '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required',
  `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const [W, H] = (process.env.SIZE || '1920x1080').split('x').map(Number);  // viewport, e.g. SIZE=390x844
const [SLO, SHI] = (process.env.SEC || '1-6').split('-').map(Number);  // capture window in seconds of the minute (default: round start)
const sleep = ms => new Promise(r => setTimeout(r, ms));
try {
  let tabs;
  for (let i = 0; i < 150 && !tabs; i++) { await sleep(200); try { tabs = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); } catch {} }
  if (!tabs) throw new Error('Chrome DevTools did not answer');
  const ws = new WebSocket(tabs.find(t => t.type === 'page').webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r, { once: true }));
  let id = 0; const waits = new Map();
  ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (waits.has(m.id)) { waits.get(m.id)(m); waits.delete(m.id); } });
  const send = (method, params = {}) => new Promise(r => { const i = ++id; waits.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: Number(process.env.DPR || 1), mobile: W < 768 });
  for (const job of jobs) {
    const [name, url] = job.split(/=(.+)/);
    await send('Page.navigate', { url: 'about:blank' });
    await send('Page.navigate', { url });
    const t0 = Date.now();
    // name.css next to the output (if present) is appended to the page after load: CSS variants over the real game
    const cssFile = join(process.env.CSSDIR || outDir, `${name.split('@')[0]}.css`);
    let css = null; try { css = readFileSync(cssFile, 'utf8'); } catch {}
    let injected = !css;
    while (true) {
      await sleep(500);
      if (!injected && Date.now() - t0 > 3000) {
        await send('Runtime.evaluate', { expression: `document.head.appendChild(Object.assign(document.createElement('style'),{textContent:${JSON.stringify(css)}}))` });
        injected = true;
      }
      const s = new Date().getSeconds();
      if (Date.now() - t0 > 15000 && s >= SLO && s <= SHI) break;
    }
    const shot = await send('Page.captureScreenshot', { format: 'png' });
    writeFileSync(join(outDir, `${name}.png`), Buffer.from(shot.result.data, 'base64'));
    console.log(name, 'captured at second', new Date().getSeconds());
  }
  ws.close();
} finally { chrome.kill(); }
