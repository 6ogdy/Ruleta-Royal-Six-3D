// Usage: node out/crown3d.mjs <in.glb> <out.glb>   (needs: npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions)
// Only for the L1 wheel (its turret_0 mesh has a Lacquer base primitive). Replace the AI-generated turret crown in a roulette GLB with a clean procedural crown that
// matches the UI crown: polished gold, three tapered prongs, a faceted ruby in a gold bezel on every tip,
// a stepped band at the base. Gold is the wheel's own PolishedGold material, so the colours agree.
// Units: the file is in metres * 0.01 (parent node scales x100), so every number below is "displayed units" / 100.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';

const [,, inPath, outPath] = process.argv;
const K = 0.01;
const Y0 = 0.116;          // crown base (same as the old crown)
const R_BOT = 0.090;
const R_FLARE = 0.034;
const WALL = 0.015;
const H_BAND = 0.030;
const H_TIP = 0.074;       // wall height at a prong
const N_PTS = 3;
const SEG = 180, ROWS = 8;
const BEZEL_R = 0.0165, BEZEL_TUBE = 0.0052, RUBY_R = 0.0128;

const rOut = (h) => R_BOT + R_FLARE * (h / H_TIP);
const rIn = (h) => rOut(h) - WALL;
// prong profile: smooth, rounded valleys, tapered prongs
const peak = (t) => Math.pow(0.5 + 0.5 * Math.cos(N_PTS * t), 1.25);
const H = (t) => H_BAND + (H_TIP - H_BAND) * peak(t);

const prim = () => ({ pos: [], nor: [], idx: [] });
const norm = (v) => { const l = Math.hypot(...v) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
const addV = (p, x, y, z, n) => { p.pos.push(x * K, y * K, z * K); p.nor.push(...norm(n)); return p.pos.length / 3 - 1; };
function pushTri(p, a, b, c) {
  const P = (i) => p.pos.slice(i * 3, i * 3 + 3), N = (i) => p.nor.slice(i * 3, i * 3 + 3);
  const pa = P(a), pb = P(b), pc = P(c);
  const e1 = [pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]], e2 = [pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]];
  const g = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
  const na = N(a), nb = N(b), nc = N(c);
  const dot = g[0] * (na[0] + nb[0] + nc[0]) + g[1] * (na[1] + nb[1] + nc[1]) + g[2] * (na[2] + nb[2] + nc[2]);
  if (dot >= 0) p.idx.push(a, b, c); else p.idx.push(a, c, b);
}
const gold = prim(), ruby = prim();

// ---- wall ----
function wallStrip(radius, sign) {
  const base = gold.pos.length / 3, slope = R_FLARE / H_TIP;
  for (let i = 0; i <= SEG; i++) {
    const t = (i / SEG) * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), h = H(t);
    for (let j = 0; j <= ROWS; j++) {
      const hh = h * (j / ROWS), r = radius(hh);
      addV(gold, r * c, Y0 + hh, r * s, [sign * c, -sign * slope, sign * s]);
    }
  }
  for (let i = 0; i < SEG; i++) for (let j = 0; j < ROWS; j++) {
    const a = base + i * (ROWS + 1) + j, b = base + (i + 1) * (ROWS + 1) + j;
    pushTri(gold, a, b, b + 1); pushTri(gold, a, b + 1, a + 1);
  }
}
wallStrip(rOut, 1); wallStrip(rIn, -1);
{ // rim following the prong profile
  const base = gold.pos.length / 3, eps = 1e-3;
  for (let i = 0; i <= SEG; i++) {
    const t = (i / SEG) * Math.PI * 2, h = H(t), hp = (H(t + eps) - H(t - eps)) / (2 * eps);
    for (const r of [rOut(h), rIn(h)]) addV(gold, r * Math.cos(t), Y0 + h, r * Math.sin(t), [hp * Math.sin(t), r, -hp * Math.cos(t)]);
  }
  for (let i = 0; i < SEG; i++) { const a = base + i * 2, b = base + (i + 1) * 2; pushTri(gold, a, b, a + 1); pushTri(gold, b, b + 1, a + 1); }
}
{ // underside
  const base = gold.pos.length / 3;
  for (let i = 0; i <= SEG; i++) { const t = (i / SEG) * Math.PI * 2; for (const r of [rOut(0), rIn(0)]) addV(gold, r * Math.cos(t), Y0, r * Math.sin(t), [0, -1, 0]); }
  for (let i = 0; i < SEG; i++) { const a = base + i * 2, b = base + (i + 1) * 2; pushTri(gold, a, b, a + 1); pushTri(gold, b, b + 1, a + 1); }
}

// ---- generic shapes in a local frame: local Y -> axis n, local X -> u, local Z -> v ----
function frame(n) {
  const up = Math.abs(n[1]) > 0.95 ? [1, 0, 0] : [0, 1, 0];
  const u = norm([up[1] * n[2] - up[2] * n[1], up[2] * n[0] - up[0] * n[2], up[0] * n[1] - up[1] * n[0]]);
  const v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]];
  return { u, v, n };
}
const toW = (f, o, x, y, z) => [o[0] + x * f.u[0] + y * f.n[0] + z * f.v[0], o[1] + x * f.u[1] + y * f.n[1] + z * f.v[1], o[2] + x * f.u[2] + y * f.n[2] + z * f.v[2]];
const dirW = (f, x, y, z) => [x * f.u[0] + y * f.n[0] + z * f.v[0], x * f.u[1] + y * f.n[1] + z * f.v[1], x * f.u[2] + y * f.n[2] + z * f.v[2]];

function torus(p, f, o, R, r, nu = 64, nv = 12) {
  const base = p.pos.length / 3;
  for (let i = 0; i <= nu; i++) {
    const u = (i / nu) * Math.PI * 2, cx = Math.cos(u), sz = Math.sin(u);
    for (let j = 0; j <= nv; j++) {
      const v = (j / nv) * Math.PI * 2;
      const w = toW(f, o, (R + r * Math.cos(v)) * cx, r * Math.sin(v), (R + r * Math.cos(v)) * sz);
      addV(p, ...w, dirW(f, Math.cos(v) * cx, Math.sin(v), Math.cos(v) * sz));
    }
  }
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
    const a = base + i * (nv + 1) + j, b = base + (i + 1) * (nv + 1) + j;
    pushTri(p, a, b, b + 1); pushTri(p, a, b + 1, a + 1);
  }
}
// faceted gem: a flattened dome with a few facets (cut by quantising the polar angle), as a cabochon-ish ruby
function gem(p, f, o, R, thick, nu = 16, nv = 6) {
  const base = p.pos.length / 3;
  for (let j = 0; j <= nv; j++) {
    const v = (j / nv) * (Math.PI / 2); // dome: pole (v=0) to rim (v=pi/2)
    for (let i = 0; i <= nu; i++) {
      const u = (i / nu) * Math.PI * 2;
      const rr = R * Math.sin(v), y = thick * Math.cos(v);
      const w = toW(f, o, rr * Math.cos(u), y, rr * Math.sin(u));
      // facet-like normals: tilt toward the rim by the quantised ring, so light breaks across the surface
      const nx = Math.sin(v) * Math.cos(u) * (R / thick), nz = Math.sin(v) * Math.sin(u) * (R / thick), ny = Math.cos(v);
      addV(p, ...w, dirW(f, nx, ny * (1), nz));
    }
  }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
    const a = base + j * (nu + 1) + i, b = a + nu + 1;
    pushTri(p, a, b, b + 1); pushTri(p, a, b + 1, a + 1);
  }
}

// ---- stepped band at the base (two rings) ----
const up = frame([0, 1, 0]);
torus(gold, up, [0, Y0 + 0.004, 0], rOut(0.004) + 0.0008, 0.0048, 120, 12);
torus(gold, up, [0, Y0 + 0.0125, 0], rOut(0.0125) + 0.0004, 0.0036, 120, 12);

// ---- ruby in a gold bezel on every prong tip, facing outward and up ----
for (let k = 0; k < N_PTS; k++) {
  const t = (k * Math.PI * 2) / N_PTS, c = Math.cos(t), s = Math.sin(t);
  const rTip = (rOut(H_TIP) + rIn(H_TIP)) / 2;
  const o = [rTip * c + 0.004 * c, Y0 + H_TIP + 0.0035, rTip * s + 0.004 * s];
  const n = norm([0.70 * c, 0.71, 0.70 * s]);
  const f = frame(n);
  torus(gold, f, o, BEZEL_R - BEZEL_TUBE * 0.4, BEZEL_TUBE, 56, 12);
  // gold collar behind the stone so no gap shows
  gem(gold, f, [o[0] - n[0] * 0.0035, o[1] - n[1] * 0.0035, o[2] - n[2] * 0.0035], BEZEL_R, 0.0046, 40, 4);
  gem(ruby, f, [o[0] + n[0] * 0.0012, o[1] + n[1] * 0.0012, o[2] + n[2] * 0.0012], RUBY_R, 0.0055, 24, 8);
}

// ---- write ----
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(inPath);
const root = doc.getRoot();
const node = root.listNodes().find((n) => n.getName() === 'geo1_turret_0');
const mesh = node.getMesh();
// keep only the lacquer base; drop the old crown (and any crown built by an earlier run), so the script can run again
for (const p of mesh.listPrimitives()) {
  const m = p.getMaterial();
  if (!m || m.getName() !== 'Lacquer') { mesh.removePrimitive(p); p.dispose(); }
}
const buf = root.listBuffers()[0];
const matGold = root.listMaterials().find((m) => m.getName() === 'PolishedGold');
if (!matGold) throw new Error('PolishedGold material not found');
const matRuby = doc.createMaterial('CrownRuby').setBaseColorFactor([0.42, 0.0, 0.035, 1]).setMetallicFactor(0.0).setRoughnessFactor(0.14).setEmissiveFactor([0.06, 0.0, 0.004]).setDoubleSided(true);
for (const [d, mat] of [[gold, matGold], [ruby, matRuby]]) {
  const P = doc.createAccessor().setType('VEC3').setArray(new Float32Array(d.pos)).setBuffer(buf);
  const N = doc.createAccessor().setType('VEC3').setArray(new Float32Array(d.nor)).setBuffer(buf);
  const I = doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(d.idx)).setBuffer(buf);
  mesh.addPrimitive(doc.createPrimitive().setAttribute('POSITION', P).setAttribute('NORMAL', N).setIndices(I).setMaterial(mat));
}
await doc.transform(prune());
await io.write(outPath, doc);
const ymax = Math.max(...[gold, ruby].flatMap((d) => d.pos.filter((_, i) => i % 3 === 1))) / K;
console.log('gold tris', gold.idx.length / 3, '| ruby tris', ruby.idx.length / 3, '| top y (displayed units)', ymax.toFixed(4), '(limit 0.211)');
