// Builds docs/img/variante/M1.glb from the live wheel and the Blender bake (out/blender/mahon3.py):
// node out/mahon3.mjs docs/img/roulette.glb out/mahon3 docs/img/variante/M1.glb [exposure]
// - inside and outside keep the live game's meshes (ball replay, pockets and number text sit on them);
// - the turret is the new copper lathe from out/mahon3/turret.glb;
// - every part shows its baked lighting as an emissive texture (the game has no environment map), with
//   base colour black and no specular, so the game's own lights do not wash it out.
//   exposure scales the emissive (the game applies ACES tone mapping and divides exposure by 0.6).
import { readFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRMaterialsClearcoat, KHRMaterialsEmissiveStrength, KHRMaterialsSpecular } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';

const [,, inPath, dir, outPath, expArg] = process.argv;
const EXPOSURE = Number(expArg ?? 0.6);
const TURRET_GAIN = 1.4;                          // 2.4 read (212,170,75) in the game, reference 5_turela body (140,66,27)
const TURRET_TINT = [1, 1, 1];                   // gold now comes from the bake itself (was [0.8, 1, 1] to take the red out of copper)
const RING = 0.73;                                // inside ends at 0.73 of the rim, as on the reference (same rule as out/blender/mahon3.py)
const CLEARCOAT = 1.0;                            // live lacquer on the inside (the game's lights make the highlights)
const SMAX = 4.0;                                   // the bake PNGs hold radiance / SMAX (out/blender/mahon3.py)
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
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
const F = RING * rOf('geo1_outside_0') / rOf('geo1_inside_0');
for (const p of node('geo1_inside_0').getMesh().listPrimitives()) {
  const a = p.getAttribute('POSITION'); const arr = a.getArray().slice();
  for (let i = 0; i < arr.length; i += 3) { arr[i] *= F; arr[i + 2] *= F; }
  a.setArray(arr);
}
console.log('inside scaled x' + F.toFixed(4));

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

await doc.transform(prune());
await io.write(outPath, doc);
console.log('written', outPath, 'exposure', EXPOSURE);
