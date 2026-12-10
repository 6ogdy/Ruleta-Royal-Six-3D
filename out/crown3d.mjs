// Usage: node out/crown3d.mjs <in.glb> <out.glb>
// Needs: npm i three@0.160.0 @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions
// Only for the L1 wheel (its turret_0 mesh has a Lacquer base primitive). Replaces the crown on the turret with a royal crown
// modelled after real crown references: five big pointed prongs alternating with five small ones, a thick rounded edge
// along the whole outline, a tulip flare, a solid band with rolled lips, and cut rubies (flat table, bevelled crown facets)
// in raised gold settings: an oval or round stone on the band, a rhombus on every big prong, a round stone on every big tip.
// The crown is built at unit size with three.js geometry, then scaled uniformly so its top stays below the turret limit.
// Gold is the wheel's own PolishedGold material, so the colours agree.
// Units: the file is in metres * 0.01 (parent node scales x100); every "displayed" number below is file units * 100.
import * as THREE from 'three';
import { NodeIO, VertexLayout } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';

const [,, inPath, outPath] = process.argv;
const Y0 = 0.116;          // crown base, displayed units (same as the earlier crowns)
const Y_LIMIT = 0.205;     // keep the top under 0.211: a taller turret shifts the whole wheel down (bounding-box centring)

// ---- crown parameters, unit size (base radius 1) ----
const o = { N: 5, TOP: 1.3, BAND: 0.42, pBig: 1.7, small: 0.9, pSmall: 1.5, FLARE: 0.36, T: 0.08, tipR: 0.125,
  studs: 20, studBig: 0.055, studSmall: 0.038, bandGemY: 0.265 };
const SEG = 240, VR = 10;

const gold = [], ruby = [], velvet = [];   // lists of BufferGeometry, already in crown space
const add = (list, geo, m) => { if (m) geo.applyMatrix4(m); list.push(geo); };
const at = (pos, rotX = 0) => new THREE.Matrix4().makeRotationX(rotX).setPosition(pos);

const tri = (t, phase) => { const x = ((t * o.N / (2 * Math.PI) + phase) % 1 + 1) % 1; return Math.max(0, 1 - Math.abs(x - 0.5) * 2); };
const H = (t) => Math.max(o.BAND + (o.TOP - o.BAND) * Math.pow(tri(t, 0.5), o.pBig),
  o.BAND + (o.small - o.BAND) * Math.pow(Math.max(0, (tri(t, 0) - 0.45) / 0.55), o.pSmall));
const rr = (y) => 1 + o.FLARE * Math.pow(y / o.TOP, 2.0);
const drr = (y) => o.FLARE * 2 * y / (o.TOP * o.TOP);
const T = o.T;

// ---- wall (outer and inner skin) ----
for (const off of [0, -T]) {
  const pos = [], idx = [];
  for (let i = 0; i <= SEG; i++) { const t = i / SEG * Math.PI * 2, h = H(t);
    for (let j = 0; j <= VR; j++) { const y = h * j / VR, rad = rr(y) + off; pos.push(rad * Math.cos(t), y, rad * Math.sin(t)); } }
  for (let i = 0; i < SEG; i++) for (let j = 0; j < VR; j++) { const a = i * (VR + 1) + j, b = a + VR + 1;
    if (off === 0) idx.push(a, a + 1, b, b, a + 1, b + 1); else idx.push(a, b, a + 1, b, b + 1, a + 1); }   // inner skin faces inward
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setIndex(idx); geo.computeVertexNormals();
  add(gold, geo);
}
// ---- rounded edge along the whole outline ----
{ const pts = []; for (let i = 0; i < SEG; i++) { const t = i / SEG * Math.PI * 2, h = H(t), rad = rr(h) - T / 2; pts.push(new THREE.Vector3(rad * Math.cos(t), h, rad * Math.sin(t))); }
  add(gold, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), SEG, T * 0.62, 8, true)); }
// ---- band lips ----
const ring = (y, tube, out) => add(gold, new THREE.TorusGeometry(rr(y) - T / 2 + out, tube, 10, 96), at(new THREE.Vector3(0, y, 0), Math.PI / 2));
ring(0.04, 0.11, 0.02); ring(o.BAND, 0.06, 0.01);

// ---- cut stones ----
const outline = {
  circle: (r, n) => Array.from({ length: n }, (_, i) => { const a = i / n * Math.PI * 2; return [r * Math.cos(a), r * Math.sin(a)]; }),
  oval: (rx, ry, n) => Array.from({ length: n }, (_, i) => { const a = i / n * Math.PI * 2; return [rx * Math.cos(a), ry * Math.sin(a)]; }),
  rhombus: (w, h, per) => { const c = [[0, h], [-w, 0], [0, -h], [w, 0]], out = [];
    for (let k = 0; k < 4; k++) { const a = c[k], b = c[(k + 1) % 4]; for (let i = 0; i < per; i++) out.push([a[0] + (b[0] - a[0]) * i / per, a[1] + (b[1] - a[1]) * i / per]); } return out; },
};
// flat table (slightly domed so no facet mirrors a light whole), bevelled crown facets, girdle sunk into the setting
function cutGem(ol, h, table = 0.55) {
  const pos = [], tr = (a, b, c) => pos.push(...a, ...b, ...c), n = ol.length;
  const P = (i, z, s = 1) => [ol[i % n][0] * s, ol[i % n][1] * s, z];
  for (let i = 0; i < n; i++) {
    tr(P(i, 0), P(i + 1, 0), P(i + 1, h, table)); tr(P(i, 0), P(i + 1, h, table), P(i, h, table));
    tr(P(i, -h * 0.6), P(i + 1, -h * 0.6), P(i + 1, 0)); tr(P(i, -h * 0.6), P(i + 1, 0), P(i, 0));
    tr([0, 0, h * 1.12], P(i, h, table), P(i + 1, h, table));
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.computeVertexNormals(); return g;   // non-indexed: flat facets
}
// gold setting: a bevelled back plate and a raised rounded frame round the girdle
function setting(ol, h, rim, m) {
  const size = Math.max(...ol.map(([x, y]) => Math.hypot(x, y))), k = 1.12 + rim * 1.6 / size;
  const sh = new THREE.Shape(ol.map(([x, y]) => new THREE.Vector2(x * k, y * k)));
  add(gold, new THREE.ExtrudeGeometry(sh, { depth: h * 0.3, bevelEnabled: true, bevelThickness: rim * 0.4, bevelSize: rim * 0.4, bevelSegments: 1, curveSegments: 12 }),
    m.clone().multiply(new THREE.Matrix4().makeTranslation(0, 0, -h * 0.55)));
  const dense = [], n = ol.length, sub = n > 24 ? 1 : 6;
  for (let i = 0; i < n; i++) { const a = ol[i], b = ol[(i + 1) % n]; for (let j = 0; j < sub; j++) { const f = j / sub; dense.push(new THREE.Vector3((a[0] + (b[0] - a[0]) * f) * 1.07, (a[1] + (b[1] - a[1]) * f) * 1.07, h * 0.1)); } }
  add(gold, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(dense, true, 'centripetal'), dense.length, rim, 6, true), m);
}
// place a stone at p, face along n, its own up as close to world up as the surface allows
function setStone(ol, h, rim, p, n, olSet = ol) {
  const N = n.clone().normalize(), up = new THREE.Vector3(0, 1, 0);
  const V = up.clone().sub(N.clone().multiplyScalar(up.dot(N))); if (V.lengthSq() < 1e-6) V.set(0, 0, -1); V.normalize();
  const X = new THREE.Vector3().crossVectors(V, N), m = new THREE.Matrix4().makeBasis(X, V, N).setPosition(p);
  setting(olSet, h, rim, m); add(ruby, cutGem(ol, h), m);
}
const wallAt = (t, y, lift) => { const rad = rr(y) + lift; return [new THREE.Vector3(rad * Math.cos(t), y, rad * Math.sin(t)), new THREE.Vector3(Math.cos(t), -drr(y), Math.sin(t)).normalize()]; };

for (let k = 0; k < o.studs; k++) {          // band: ovals under the big prongs' axis, rounds between
  const t = k / o.studs * Math.PI * 2, big = k % 2 === 0, s = big ? o.studBig : o.studSmall;
  const ol = big ? outline.oval(s * 0.8, s, 16) : outline.circle(s, 14), olS = big ? outline.oval(s * 0.8, s, 28) : outline.circle(s, 28);
  const [p, n] = wallAt(t, o.bandGemY, 0.006 + s * 0.1); setStone(ol, s * 0.45, s * 0.16, p, n, olS);
}
for (let k = 0; k < o.N; k++) {              // rhombus on every big prong
  const t = k / o.N * Math.PI * 2, [p, n] = wallAt(t, o.BAND + (o.TOP - o.BAND) * 0.3, 0.004);
  setStone(outline.rhombus(0.085, 0.13, 3), 0.032, 0.014, p, n);
}
for (let k = 0; k < o.N; k++) {              // tips: round stone facing out and up on a gold knob; gold balls on the small prongs
  const t = k / o.N * Math.PI * 2, R = o.tipR, rad = rr(o.TOP) - T / 2;
  const n = new THREE.Vector3(Math.cos(t) * 0.75, 0.66, Math.sin(t) * 0.75).normalize();
  const base = new THREE.Vector3(rad * Math.cos(t), o.TOP + R * 0.35, rad * Math.sin(t));
  add(gold, new THREE.SphereGeometry(R * 0.75, 16, 10), at(base));
  setStone(outline.circle(R * 0.8, 16), R * 0.42, R * 0.14, base.clone().add(n.clone().multiplyScalar(R * 0.55)), n, outline.circle(R * 0.8, 32));
  const tt = (k + 0.5) / o.N * Math.PI * 2, r2 = rr(o.small) - T / 2;
  add(gold, new THREE.SphereGeometry(R * 0.5, 12, 8), at(new THREE.Vector3(r2 * Math.cos(tt), o.small + R * 0.4, r2 * Math.sin(tt))));
}

// ---- closed top: black velvet cushion, five low gold arches over it, a round ruby on a gold knob where they meet ----
// The game camera looks down on the wheel, so an open crown reads as a ring with prongs; a closed royal crown reads as a crown from above.
{
  const A = rr(o.BAND) - T - 0.01, C = 0.78;                       // cushion: half-ellipsoid inside the band, top at BAND + C
  const cush = new THREE.SphereGeometry(1, 48, 16, 0, Math.PI * 2, 0, Math.PI / 2); cush.scale(A, C, A); cush.translate(0, o.BAND, 0);
  add(velvet, cush);
  const AR = 0.045, A2 = A + AR * 0.9, C2 = C + AR * 0.9;            // arches ride just above the cushion surface
  for (let k = 0; k < o.N; k++) {
    const t = k / o.N * Math.PI * 2, pts = [];
    for (let i = 0; i <= 40; i++) { const ph = (i / 40) * (Math.PI / 2 - 0.02); pts.push(new THREE.Vector3(A2 * Math.sin(Math.PI / 2 - ph) * Math.cos(t), o.BAND + C2 * Math.cos(Math.PI / 2 - ph), A2 * Math.sin(Math.PI / 2 - ph) * Math.sin(t))); }
    add(gold, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 40, AR, 8, false));
    for (let i = 1; i <= 5; i++) {                                  // small gold beads along each arch
      const ph = (i / 6) * (Math.PI / 2) * 0.92, r = A2 * Math.cos(ph) + AR * 0.2, y = o.BAND + C2 * Math.sin(ph) + AR * 0.9;
      add(gold, new THREE.SphereGeometry(AR * 0.75, 10, 6), at(new THREE.Vector3(r * Math.cos(t), y, r * Math.sin(t))));
    }
  }
  const topY = o.BAND + C2, KR = 0.11;                              // knob and top stone
  add(gold, new THREE.SphereGeometry(KR, 20, 12), at(new THREE.Vector3(0, topY + KR * 0.6, 0)));
  setStone(outline.circle(KR * 0.85, 16), KR * 0.45, KR * 0.15, new THREE.Vector3(0, topY + KR * 1.35, 0), new THREE.Vector3(0, 1, 0), outline.circle(KR * 0.85, 32));
}

// ---- fit: uniform scale so the top lands at Y_LIMIT, base at Y0; to file units ----
let ymin = Infinity, ymax = -Infinity;
for (const g of [...gold, ...ruby, ...velvet]) { g.computeBoundingBox(); ymin = Math.min(ymin, g.boundingBox.min.y); ymax = Math.max(ymax, g.boundingBox.max.y); }
const S = (Y_LIMIT - Y0) / (ymax - ymin);
const toFile = new THREE.Matrix4().makeScale(S / 100, S / 100, S / 100).premultiply(new THREE.Matrix4().makeTranslation(0, (Y0 - ymin * S) / 100, 0));
function pack(list) {
  const pos = [], nor = [], idx = []; let base = 0;
  for (let g of list) {
    g = g.clone().applyMatrix4(toFile); if (!g.index) { const n = g.attributes.position.count; g.setIndex([...Array(n).keys()]); }
    pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array);
    for (const i of g.index.array) idx.push(i + base); base += g.attributes.position.count;
  }
  return { pos: new Float32Array(pos), nor: new Float32Array(nor), idx: new Uint32Array(idx) };
}
const G = pack(gold), Rb = pack(ruby), Vv = pack(velvet);

// ---- write ----
// SEPARATE vertex layout: the game builds its Rapier trimesh colliders from geometry.attributes.position.array, which
// for an interleaved attribute (gltf-transform's default) is the whole buffer, normals and UVs included. The colliders
// came out as garbage and the ball's position went NaN (75-100% of frames, invisible ball), 2026-12-10.
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE);
const doc = await io.read(inPath);
const root = doc.getRoot();
const mesh = root.listNodes().find((n) => n.getName() === 'geo1_turret_0').getMesh();
for (const p of mesh.listPrimitives()) { const m = p.getMaterial(); if (!m || m.getName() !== 'Lacquer') { mesh.removePrimitive(p); p.dispose(); } }   // idempotent
const buf = root.listBuffers()[0];
const matGold = root.listMaterials().find((m) => m.getName() === 'PolishedGold');
if (!matGold) throw new Error('PolishedGold material not found');
// ruby: sRGB #9c0012 in linear, low gloss so no facet burns white
const matRuby = doc.createMaterial('CrownRuby').setBaseColorFactor([0.332, 0.0, 0.006, 1]).setMetallicFactor(0.0).setRoughnessFactor(0.12).setEmissiveFactor([0.016, 0.0, 0.001]).setDoubleSided(true);
// velvet: near-black, matte, faintly warm so it is not a flat hole
const matVelvet = doc.createMaterial('CrownVelvet').setBaseColorFactor([0.012, 0.009, 0.008, 1]).setMetallicFactor(0.0).setRoughnessFactor(0.9).setDoubleSided(true);
for (const [d, mat] of [[G, matGold], [Rb, matRuby], [Vv, matVelvet]]) {
  const P = doc.createAccessor().setType('VEC3').setArray(d.pos).setBuffer(buf);
  const N = doc.createAccessor().setType('VEC3').setArray(d.nor).setBuffer(buf);
  const I = doc.createAccessor().setType('SCALAR').setArray(d.idx).setBuffer(buf);
  mesh.addPrimitive(doc.createPrimitive().setAttribute('POSITION', P).setAttribute('NORMAL', N).setIndices(I).setMaterial(mat));
}
await doc.transform(prune());
await io.write(outPath, doc);
let top = -Infinity, rmax = 0; for (let i = 0; i < G.pos.length; i += 3) { top = Math.max(top, G.pos[i + 1]); rmax = Math.max(rmax, Math.hypot(G.pos[i], G.pos[i + 2])); }
for (const d of [Rb, Vv]) for (let i = 0; i < d.pos.length; i += 3) top = Math.max(top, d.pos[i + 1]);
console.log('scale', S.toFixed(4), '| gold tris', G.idx.length / 3, '| ruby tris', Rb.idx.length / 3, '| velvet tris', Vv.idx.length / 3,
  '| base radius', (S).toFixed(4), '| max radius', (rmax * 100).toFixed(4), '| top y', (top * 100).toFixed(4), '(limit 0.211) (displayed units)');
