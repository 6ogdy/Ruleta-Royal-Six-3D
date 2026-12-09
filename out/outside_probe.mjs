// Probe: where the outside mesh's triangles sit in UV (radius from texture centre) and in space.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).read(process.argv[2]);
for (const name of ['geo1_outside_0', 'geo1_inside_0', 'geo1_turret_0']) {
  const node = doc.getRoot().listNodes().find((n) => n.getName() === name);
  const p = node.getMesh().listPrimitives()[0];
  const pos = p.getAttribute('POSITION').getArray(), uv = p.getAttribute('TEXCOORD_0')?.getArray();
  let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (let i = 0; i < pos.length; i += 3) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], pos[i + k]); mx[k] = Math.max(mx[k], pos[i + k]); }
  console.log(name, 'min', mn.map((v) => v.toFixed(4)), 'max', mx.map((v) => v.toFixed(4)), 'matrix', node.getMatrix().map((v) => +v.toFixed(3)).join(','));
  if (name !== 'geo1_outside_0' || !uv) continue;
  // histogram of vertex UV radius (texture centre 0.5) vs horizontal radius and height
  const bins = {};
  for (let i = 0, v = 0; i < pos.length; i += 3, v += 2) {
    const ru = Math.hypot(uv[v] - 0.5, uv[v + 1] - 0.5) / 0.5;
    const rx = Math.hypot(pos[i], pos[i + 2]);
    const key = (Math.floor(ru * 20) / 20).toFixed(2);
    (bins[key] ??= []).push([rx, pos[i + 1]]);
  }
  for (const k of Object.keys(bins).sort()) {
    const a = bins[k]; const r = a.map((x) => x[0]), y = a.map((x) => x[1]);
    console.log('uv r', k, 'n', a.length, 'rx', Math.min(...r).toFixed(4), Math.max(...r).toFixed(4), 'y', Math.min(...y).toFixed(4), Math.max(...y).toFixed(4));
  }
}
