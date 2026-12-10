// Builds docs/img/variante/M1.glb from the live wheel and the Blender bake (out/blender/mahon3.py):
// node out/mahon3.mjs docs/img/roulette.glb out/mahon3 docs/img/variante/M1.glb [exposure]
// - inside and outside keep the live game's meshes (ball replay, pockets and number text sit on them);
// - the turret is the new copper lathe from out/mahon3/turret.glb;
// - every part shows its baked lighting as an emissive texture (the game has no environment map), with
//   base colour black and no specular, so the game's own lights do not wash it out.
//   exposure scales the emissive (the game applies ACES tone mapping and divides exposure by 0.6).
import { readFileSync } from 'node:fs';
import { NodeIO, VertexLayout } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRMaterialsClearcoat, KHRMaterialsEmissiveStrength, KHRMaterialsSpecular } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';

const [,, inPath, dir, outPath, expArg] = process.argv;
const EXPOSURE = Number(expArg ?? 0.6);
const TURRET_GAIN = 1.4;                          // 2.4 read (212,170,75) in the game, reference 5_turela body (140,66,27)
const TURRET_TINT = [1, 1, 1];                   // gold now comes from the bake itself (was [0.8, 1, 1] to take the red out of copper)
const RING = 0.73;                                // inside ends at 0.73 of the rim, as on the reference (same rule as out/blender/mahon3.py)
const CLEARCOAT = 1.0;                            // live lacquer on the inside (the game's lights make the highlights)
const SMAX = 4.0;                                   // the bake PNGs hold radiance / SMAX (out/blender/mahon3.py)
// SEPARATE vertex layout: the game builds its Rapier trimesh colliders from geometry.attributes.position.array, which
// for an interleaved attribute (gltf-transform's default) is the whole buffer, normals and UVs included. The colliders
// came out as garbage and the ball's position went NaN (75-100% of frames, invisible ball), 2026-12-10.
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE);
const doc = await io.read(inPath);
const root = doc.getRoot();
const node = (n) => root.listNodes().find((x) => x.getName() === n);
const es = doc.createExtension(KHRMaterialsEmissiveStrength);
const sp = doc.createExtension(KHRMaterialsSpecular);
const cc = doc.createExtension(KHRMaterialsClearcoat);

function baked(name, file, gain = 1, tint = [1, 1, 1]) {
  const t = doc.createTexture(name).setImage(readFileSync(`${dir}/${file}`)).setMimeType('image/png');
  return doc.createMaterial(name).setBaseColorFactor([0, 0, 0, 1]).setMetallicFactor(0).setRoughnessFactor(1)
    .setEmissiveTexture(t).setEmissiveFactor(tint).setDoubleSided(true)
    .setExtension('KHR_materials_emissive_strength', es.createEmissiveStrength().setEmissiveStrength(SMAX * EXPOSURE * gain))
    .setExtension('KHR_materials_specular', sp.createSpecular().setSpecularFactor(0));
}
// the inside spins, so its bake has no reflections: a live clear coat gives the shine, fixed to the camera
const insideMat = baked('inside', 'bake_inside.png')
  .setExtension('KHR_materials_clearcoat', cc.createClearcoat().setClearcoatFactor(CLEARCOAT).setClearcoatRoughnessFactor(0.08));
for (const p of node('geo1_inside_0').getMesh().listPrimitives()) p.setMaterial(insideMat);

// grow the inside in x and z (file units, Y up) to RING of the live rim; the outside from Blender is squeezed to meet it
const rOf = (n) => { let m = 0; for (const p of node(n).getMesh().listPrimitives()) { const a = p.getAttribute('POSITION').getArray();
  for (let i = 0; i < a.length; i += 3) m = Math.max(m, Math.hypot(a[i], a[i + 2])); } return m; };
// DIMS=orig (IT, 2026-12-10): keep the live boxes, no growth (same switch as out/blender/mahon3.py; the radii below
// were tuned on the grown inside, RS brings them back to the live inside)
const DIMS = process.env.DIMS ?? 'ref';
const F_REF = RING * rOf('geo1_outside_0') / rOf('geo1_inside_0');
const F = DIMS === 'orig' ? 1 : F_REF, RS = F / F_REF;
const boxOf = (n) => { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (const p of node(n).getMesh().listPrimitives()) { const a = p.getAttribute('POSITION').getArray();
    for (let i = 0; i < a.length; i++) { lo[i % 3] = Math.min(lo[i % 3], a[i]); hi[i % 3] = Math.max(hi[i % 3], a[i]); } }
  return [lo, hi]; };
const PARTS = ['geo1_inside_0', 'geo1_outside_0', 'geo1_turret_0'];
const LIVE = Object.fromEntries(PARTS.map((n) => [n, boxOf(n)]));
const LIVE_NODES = root.listNodes().map((x) => [x.getName(), x.getTranslation(), x.getRotation(), x.getScale()]);
for (const p of node('geo1_inside_0').getMesh().listPrimitives()) {
  const a = p.getAttribute('POSITION'); const arr = a.getArray().slice();
  for (let i = 0; i < arr.length; i += 3) { arr[i] *= F; arr[i + 2] *= F; }
  a.setArray(arr);
}
console.log('inside scaled x' + F.toFixed(4));

// inside shape after the reference: flatter cone, thin low frets. Same rule and numbers as inside_shape() in
// out/blender/mahon3.py (the bake was made on that shape): keep both in step.
const CONE_R = 0.445 * RS, CONE_FLAT = DIMS === 'orig' ? 1 : 0.35, FRET_W = 0.5, FRET_H = 0.6;
{
  const R_out = rOf('geo1_outside_0');
  for (const p of node('geo1_inside_0').getMesh().listPrimitives()) {
    const pa = p.getAttribute('POSITION'), a = pa.getArray().slice(), uv = p.getAttribute('TEXCOORD_0').getArray();
    const n = a.length / 3, fret = new Uint8Array(n);
    for (let i = 0; i < n; i++) fret[i] = Math.hypot(uv[2 * i] - 0.5, uv[2 * i + 1] - 0.5) > 0.437 && Math.hypot(a[3 * i], a[3 * i + 2]) / R_out < 0.70 * RS ? 1 : 0;   // pocket band only: the number ring (0.74) has some out-of-disc UVs too
    const rn = (i) => Math.hypot(a[3 * i], a[3 * i + 2]) / R_out;
    let zr = Infinity;
    for (let i = 0; i < n; i++) if (!fret[i] && rn(i) < CONE_R && rn(i) > 0.40 * RS) zr = Math.min(zr, a[3 * i + 1]);
    for (let i = 0; i < n; i++) if (!fret[i] && rn(i) < CONE_R) a[3 * i + 1] = zr + (a[3 * i + 1] - zr) * CONE_FLAT;
    const step = 2 * Math.PI / 37; let sx = 0, sy = 0, zf = Infinity;
    for (let i = 0; i < n; i++) if (fret[i]) { const t = Math.atan2(a[3 * i + 2], a[3 * i]); sx += Math.cos(t / step * 2 * Math.PI); sy += Math.sin(t / step * 2 * Math.PI); zf = Math.min(zf, a[3 * i + 1]); }
    const t0 = Math.atan2(sy, sx) / (2 * Math.PI) * step;
    for (let i = 0; i < n; i++) if (fret[i]) {
      const x = a[3 * i], z = a[3 * i + 2], r = Math.hypot(x, z); let t = Math.atan2(z, x);
      const tc = t0 + Math.round((t - t0) / step) * step; t = tc + (t - tc) * FRET_W;
      a[3 * i] = r * Math.cos(t); a[3 * i + 2] = r * Math.sin(t); a[3 * i + 1] = zf + (a[3 * i + 1] - zf) * FRET_H;
    }
    pa.setArray(a);
    let top = -Infinity; for (let i = 0; i < n; i++) if (!fret[i] && rn(i) < CONE_R) top = Math.max(top, a[3 * i + 1]);
    console.log('inside shape: cone edge', zr.toFixed(6), 'top now', top.toFixed(6), 'theta0', t0.toFixed(4));
  }
}

// pockets: cut the live pocket band out of the inside (every triangle with all corners in 0.45-0.5735 R, frets included;
// same rule as cut_band() in out/blender/mahon3.py); the rebuilt pockets from pockets.glb are added below.
const BAND = [0.45 * RS, 0.5735 * RS];
{
  const R_out = rOf('geo1_outside_0');
  for (const p of node('geo1_inside_0').getMesh().listPrimitives()) {
    const a = p.getAttribute('POSITION').getArray(), idx = p.getIndices().getArray(), keep = [];
    const inBand = (i) => { const r = Math.hypot(a[3 * i], a[3 * i + 2]) / R_out; return r >= BAND[0] && r <= BAND[1]; };
    for (let t = 0; t < idx.length; t += 3) if (!(inBand(idx[t]) && inBand(idx[t + 1]) && inBand(idx[t + 2]))) keep.push(idx[t], idx[t + 1], idx[t + 2]);
    console.log('pocket band cut:', (idx.length - keep.length) / 3, 'triangles');
    p.getIndices().setArray(new Uint32Array(keep));
  }
}

// turret and outside: geometry from the Blender export (file units, Y up): the new copper turret, and the
// outside with its 8 deflector diamonds made identical and radial
const buf = root.listBuffers()[0];
const acc = (a) => doc.createAccessor().setType(a.getType()).setArray(a.getArray().slice()).setBuffer(buf);
async function replace(nodeName, file, material) {
  const tp = (await io.read(`${dir}/${file}`)).getRoot().listMeshes()[0].listPrimitives()[0];
  const mesh = node(nodeName).getMesh();
  for (const p of mesh.listPrimitives()) { mesh.removePrimitive(p); p.dispose(); }
  const prim = doc.createPrimitive().setIndices(acc(tp.getIndices())).setMaterial(material);
  for (const s of ['POSITION', 'NORMAL', 'TEXCOORD_0']) prim.setAttribute(s, acc(tp.getAttribute(s)));
  mesh.addPrimitive(prim);
  return tp;
}
await replace('geo1_outside_0', 'outside.glb', baked('outside', 'bake_outside.png'));
const tp = await replace('geo1_turret_0', 'turret.glb', baked('turret', 'bake_turret.png', TURRET_GAIN, TURRET_TINT));
const pos = tp.getAttribute('POSITION').getArray(); let ymax = -1e9, rmax = 0;
for (let i = 0; i < pos.length; i += 3) { ymax = Math.max(ymax, pos[i + 1]); rmax = Math.max(rmax, Math.hypot(pos[i], pos[i + 2])); }
console.log('turret top', (ymax * 100).toFixed(4), 'radius', (rmax * 100).toFixed(4), '(x100 units; old top 0.3369)');

// the rebuilt pockets spin with the inside: a second primitive of its mesh, baked like it (no reflections in the bake,
// live clear coat for the shine)
{
  const pp = (await io.read(`${dir}/pockets.glb`)).getRoot().listMeshes()[0].listPrimitives()[0];
  const mat = baked('pockets', 'bake_pockets.png')
    .setExtension('KHR_materials_clearcoat', cc.createClearcoat().setClearcoatFactor(CLEARCOAT).setClearcoatRoughnessFactor(0.08));
  const prim = doc.createPrimitive().setIndices(acc(pp.getIndices())).setMaterial(mat);
  for (const s of ['POSITION', 'NORMAL', 'TEXCOORD_0']) prim.setAttribute(s, acc(pp.getAttribute(s)));
  node('geo1_inside_0').getMesh().addPrimitive(prim);
  console.log('pockets added:', pp.getIndices().getCount() / 3, 'triangles');
}

await doc.transform(prune());

// DIMS=orig: every part's box and every node transform must equal the live file's, or nothing is written
if (DIMS === 'orig') {
  const bad = [];
  for (const n of PARTS) {
    const [lo, hi] = boxOf(n), [llo, lhi] = LIVE[n];
    for (let i = 0; i < 3; i++) for (const [x, y, w] of [[lo[i], llo[i], 'min'], [hi[i], lhi[i], 'max']])
      if (Math.abs(x - y) > 1e-6) bad.push(`${n} ${w}[${'xyz'[i]}] ${x.toFixed(7)} live ${y.toFixed(7)}`);
    console.log('box', n, lo.map((v) => v.toFixed(7)).join(','), '..', hi.map((v) => v.toFixed(7)).join(','));
  }
  const nodes = root.listNodes().map((x) => [x.getName(), x.getTranslation(), x.getRotation(), x.getScale()]);
  if (JSON.stringify(nodes) !== JSON.stringify(LIVE_NODES)) bad.push('node names or transforms differ from the live file');
  if (bad.length) { console.error('DIMS=orig check FAILED:\n  ' + bad.join('\n  ')); process.exit(1); }
  console.log('DIMS=orig check passed: boxes within 1e-6 of the live file, nodes identical');
}
await io.write(outPath, doc);
console.log('written', outPath, 'exposure', EXPOSURE);
