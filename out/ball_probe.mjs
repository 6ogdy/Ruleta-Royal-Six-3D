// Ball position each frame, from the live three.js scene (caught through the __THREE_DEVTOOLS__ hook):
// node out/ball_probe.mjs <url> <from_s> <to_s> <out.json>
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
const [url, from, to, out] = process.argv.slice(2);
const PORT = 9300 + Math.floor(Math.random() * 500);
const CHROME = process.env.CHROME ?? (process.platform === 'darwin' ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'C:/Program Files/Google/Chrome/Application/chrome.exe');
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORT}`,
  '--remote-allow-origins=*', '--window-size=1920,1080', `--user-data-dir=${resolve('out', `chrome-profile-ball-${Date.now()}`)}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  let tabs; for (let i = 0; i < 150 && !tabs; i++) { await sleep(200); try { tabs = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); } catch {} }
  const ws = new WebSocket(tabs.find((t) => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r, { once: true }));
  let id = 0; const waits = new Map();
  ws.addEventListener('message', (e) => { const m = JSON.parse(e.data); if (waits.has(m.id)) { waits.get(m.id)(m); waits.delete(m.id); } });
  const send = (method, params = {}) => new Promise((r) => { const i = ++id; waits.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  await send('Page.enable'); await send('Runtime.enable');
  await send('Page.addScriptToEvaluateOnNewDocument', { source: `window.__THREE_DEVTOOLS__ = new EventTarget(); window.__obs = new Set();
    window.__THREE_DEVTOOLS__.addEventListener('observe', e => window.__obs.add(e.detail));` });
  await send('Page.navigate', { url });
  await sleep(15000);
  while (new Date().getSeconds() !== 0) await sleep(100);
  await sleep(from * 1000);
  const expr = `new Promise(r => {
    const scenes = [...window.__obs].filter(o => o && o.isScene);
    let ball = null, cam = null;
    for (const s of scenes) s.traverse(o => { if (o.isMesh && o.geometry && o.geometry.type === 'SphereGeometry') ball = o; });
    const rows = []; const t0 = performance.now(); const v = new ball.position.constructor();
    function f() { ball.getWorldPosition(v); rows.push([+(performance.now() - t0).toFixed(1), +v.x.toFixed(4), +v.y.toFixed(4), +v.z.toFixed(4), ball.visible ? 1 : 0, +(ball.material.opacity).toFixed(2)]);
      if (performance.now() - t0 < ${(to - from) * 1000}) requestAnimationFrame(f); else r(JSON.stringify({ scenes: scenes.length, rows })); }
    requestAnimationFrame(f); })`;
  const res = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (res.result.exceptionDetails) console.log('error', JSON.stringify(res.result.exceptionDetails).slice(0, 400));
  else { writeFileSync(out, res.result.result.value); const j = JSON.parse(res.result.result.value); console.log(out, 'scenes', j.scenes, 'frames', j.rows.length); }
  ws.close();
} finally { chrome.kill(); }
