// Usage: python3 out/mahogany.py <dir with roulette.glb images 0.png 2.png> <tex_dir>, then
// node out/mahogany.mjs docs/img/roulette.glb <tex_dir> docs/img/variante/M1.glb (same npm packages as crown3d.mjs)
// Builds the mahogany and copper wheel from the live game's own wheel (docs/img/roulette.glb):
// recoloured textures from mahogany.py, glossy lacquer (clearcoat) on the wood, and a classic
// tiered copper turret (lathe) in place of the plain knob, inside the old turret's bounds.
import * as THREE from 'three';
import { readFileSync } from 'node:fs';
import { NodeIO, VertexLayout } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRMaterialsClearcoat } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';

const [,, inPath, texDir, outPath] = process.argv;
// SEPARATE vertex layout: the game builds its Rapier trimesh colliders from geometry.attributes.position.array, which
// for an interleaved attribute (gltf-transform's default) is the whole buffer, normals and UVs included. The colliders
// came out as garbage and the ball's position went NaN (75-100% of frames, invisible ball), 2026-12-10.
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).setVertexLayout(VertexLayout.SEPARATE);
const doc = await io.read(inPath);
const root = doc.getRoot();
const mat = (n) => root.listMaterials().find((m) => m.getName() === n);
const setImg = (tex, file, mime) => tex.setImage(readFileSync(`${texDir}/${file}`)).setMimeType(mime);

const inside = mat('Material.001'), outside = mat('outside'), turretMat = mat('Gold Texture');
setImg(inside.getBaseColorTexture(), 'inside.jpg', 'image/jpeg');
setImg(outside.getBaseColorTexture(), 'outside.jpg', 'image/jpeg');
setImg(outside.getMetallicRoughnessTexture(), 'outside_mr.png', 'image/png');
inside.setRoughnessFactor(0.32).setMetallicFactor(0.0);

const cc = doc.createExtension(KHRMaterialsClearcoat);
for (const m of [inside, outside]) m.setExtension('KHR_materials_clearcoat', cc.createClearcoat().setClearcoatFactor(1).setClearcoatRoughnessFactor(0.06));

// ---- turret: tiered copper spindle, profile in displayed units (file units x100) ----
// old knob: radius 0.050, y 0.121 .. 0.3369; the new one keeps both limits
const P = [[0, 0.121], [0.058, 0.121], [0.058, 0.127], [0.055, 0.133], [0.048, 0.141], [0.042, 0.145], [0.042, 0.150],
  [0.036, 0.153], [0.033, 0.160], [0.035, 0.168], [0.032, 0.178], [0.024, 0.186], [0.018, 0.191], [0.027, 0.195], [0.027, 0.201],
  [0.016, 0.205], [0.013, 0.214], [0.012, 0.238], [0.014, 0.243], [0.022, 0.247], [0.022, 0.253], [0.014, 0.257],
  [0.013, 0.262], [0.018, 0.270], [0.026, 0.281], [0.024, 0.292], [0.015, 0.299], [0.011, 0.304], [0.015, 0.310],
  [0.016, 0.318], [0.013, 0.326], [0.008, 0.333], [0, 0.3369]];
const geo = new THREE.LatheGeometry(P.map(([r, y]) => new THREE.Vector2(r / 100, y / 100)), 96);
geo.computeVertexNormals();
const mesh = root.listNodes().find((n) => n.getName() === 'geo1_turret_0').getMesh();
for (const p of mesh.listPrimitives()) { mesh.removePrimitive(p); p.dispose(); }
const buf = root.listBuffers()[0];
const acc = (type, arr) => doc.createAccessor().setType(type).setArray(arr).setBuffer(buf);
const copperTex = doc.createTexture('turret_copper').setImage(readFileSync(`${texDir}/turret.jpg`)).setMimeType('image/jpeg');
const copper = doc.createMaterial('Copper').setBaseColorTexture(copperTex).setMetallicFactor(0.35).setRoughnessFactor(0.28)
  .setEmissiveTexture(copperTex).setEmissiveFactor([0.18, 0.18, 0.18]);
mesh.addPrimitive(doc.createPrimitive().setAttribute('POSITION', acc('VEC3', new Float32Array(geo.attributes.position.array)))
  .setAttribute('TEXCOORD_0', acc('VEC2', new Float32Array(geo.attributes.uv.array)))
  .setAttribute('NORMAL', acc('VEC3', new Float32Array(geo.attributes.normal.array)))
  .setIndices(acc('SCALAR', new Uint32Array(geo.index.array))).setMaterial(copper));
turretMat.dispose();
await doc.transform(prune());
await io.write(outPath, doc);
console.log('written', outPath);
