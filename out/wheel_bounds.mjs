// World bounds of every mesh in the live three.js scene (caught through the __THREE_DEVTOOLS__ hook)
// plus ball positions for <secs>: node out/wheel_bounds.mjs <url> <secs> <out.json>
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
const [url, secs, out] = process.argv.slice(2);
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
  const expr = `new Promise(r => {
    const scenes = [...window.__obs].filter(o => o && o.isScene); const meshes = []; let ball = null;
    for (const s of scenes) s.traverse(o => { if (!o.isMesh) return; if (o.geometry.type === 'SphereGeometry') ball = o;
      o.geometry.computeBoundingBox(); const b = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld);
      const sc = new o.position.constructor(); o.getWorldScale(sc);
      meshes.push({ name: o.name, type: o.geometry.type, min: b.min.toArray().map(v => +v.toFixed(4)), max: b.max.toArray().map(v => +v.toFixed(4)), scale: sc.toArray().map(v => +v.toFixed(4)), r: o.geometry.parameters && o.geometry.parameters.radius }); });
    const rows = []; const t0 = performance.now(); const v = new ball.position.constructor();
    function f() { ball.getWorldPosition(v); rows.push([+(performance.now() - t0).toFixed(0), +v.x.toFixed(4), +v.y.toFixed(4), +v.z.toFixed(4)]);
      if (performance.now() - t0 < ${secs * 1000}) requestAnimationFrame(f); else r(JSON.stringify({ meshes, rows })); }
    requestAnimationFrame(f); })`;
  const res = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (res.result.exceptionDetails) console.log('error', JSON.stringify(res.result.exceptionDetails).slice(0, 400));
  else { writeFileSync(out, res.result.result.value); const j = JSON.parse(res.result.result.value); for (const m of j.meshes) console.log(JSON.stringify(m)); console.log('frames', j.rows.length); }
  ws.close();
} finally { chrome.kill(); }
