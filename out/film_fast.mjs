// Fast film of the ball phase of a round (Chrome screencast, every frame the page paints):
// node out/film_fast.mjs <out_dir> <from_s> <to_s> <url>   (seconds after the minute starts; a round starts at second 0)
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
const [outDir, from, to, url] = process.argv.slice(2);
mkdirSync(outDir, { recursive: true });
const PORT = 9300 + Math.floor(Math.random() * 500);
const CHROME = process.env.CHROME ?? (process.platform === 'darwin' ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'C:/Program Files/Google/Chrome/Application/chrome.exe');
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORT}`,
  '--remote-allow-origins=*', '--window-size=1920,1080', '--hide-scrollbars', `--user-data-dir=${resolve('out', `chrome-profile-fast-${Date.now()}`)}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  let tabs;
  for (let i = 0; i < 150 && !tabs; i++) { await sleep(200); try { tabs = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); } catch {} }
  const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r, { once: true }));
  let id = 0; const waits = new Map(); let n = 0, t0 = 0, rec = false;
  ws.addEventListener('message', (e) => {
    const m = JSON.parse(e.data);
    if (waits.has(m.id)) { waits.get(m.id)(m); waits.delete(m.id); }
    if (m.method === 'Page.screencastFrame') {
      ws.send(JSON.stringify({ id: ++id, method: 'Page.screencastFrameAck', params: { sessionId: m.params.sessionId } }));
      if (rec) writeFileSync(join(outDir, `f${String(n++).padStart(4, '0')}_${((Date.now() - t0) / 1000 + +from).toFixed(2)}.jpg`), Buffer.from(m.params.data, 'base64'));
    }
  });
  const send = (method, params = {}) => new Promise((r) => { const i = ++id; waits.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  await sleep(15000);
  while (new Date().getSeconds() !== 0) await sleep(100);
  await sleep(from * 1000);
  await send('Page.startScreencast', { format: 'jpeg', quality: 80, everyNthFrame: 1 });
  t0 = Date.now(); rec = true;
  await sleep((to - from) * 1000);
  rec = false; await send('Page.stopScreencast');
  console.log('frames', n, 'fps', (n / (to - from)).toFixed(1));
  ws.close();
} finally { chrome.kill(); }
