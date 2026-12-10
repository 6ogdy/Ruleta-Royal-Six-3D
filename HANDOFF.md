# Handoff for the next session

## Update 2026-12-10 (night, UI): left panels in black lacquer with 3D drums (B1c), published for the client

- The owner picked **B1c** from the variants in `out/variante-stanga/` (A wood, B black lacquer, C separate pieces rejected; B0-B3, then B1a/B1b/B1c for the drums). It is the last block of `docs/theme/negru-auriu.css` and overrides the earlier variant-C block.
- Look: black lacquer panel with two thin gold lines, tiles with a light gloss, palette measured on the M5c wheel (`--w-cu #b06e41`, `--w-gold #a8834f`, `--w-red #990006`, `--w-black #070302`), radii 12 panel / 8 reels and tiles / 4 result row.
- Drums: the game's reel is a real 3D drum (13 faces, radius 176.486px, perspective 5500px). The theme pushes the drum back by its radius (`.reel{translate:0 0 -176.486px}`, an individual transform property that composes before the game's inline `transform`), so the front face stays 87px; perspective 900px; the game's black 75% gradient (`.reel-overlay`) is removed and the ends dissolve with `mask-image`; light from above and dark left/right edges in `.reel-viewport::after`.
- **Magnifier on the winner** (same night, last block of the theme, source `out/variante-stanga/B1d.css`): the game marks the stopped winner with class `result` on its face (`.reel-face.result`; `result_true` is a different, unused state). Winner: 40px font (42px made `×1055` 120px wide in a 124px cell), glow, 12px corners. The other cells, once a winner exists (`.reel:has(.reel-face.result)`): scale .9, opacity .62, no blur (the owner asked for no blur). Result frame = glass lens: 12px corners, gold rim, top sheen, diagonal glint, gold glow.
- Not seen: a red winner under the glass (both test rounds had a black winner); phone widths 390 and 320 for any of the new panel work.
- **To continue on another PC:** `git pull`, then `cd docs && python -m http.server 8766`. To try a CSS idea over the real game without editing the theme: put `X.css` in `out/variante-stanga/` and run `CSSDIR=out/variante-stanga SEC=14-22 node out/shoot.mjs out/<dir> "X@name=http://127.0.0.1:8766/joc.html#v=M5c&t=s4"` (needs Chrome and Node; set `CHROME` if Chrome is not at the default path). Tiles are filled from about second 9 of the minute; take shots between seconds 14 and 22, never after 30 (the pop-up covers the panels). Then `py out/planse_sheet.py <out.png> "label=shot.png" ...` for side-by-side crops. The project memory (`royal-six-redesign.md`) lives only on the first PC and is not in git; everything needed is in this file.
- Known: with perspective the text of the faces away from the centre is slightly soft (rasterisation of the 3D layer). B1a (perspective 1400) is sharper but flatter, B1b (650) rounder but blurrier; both are in `out/variante-stanga/`.
- Not done: phone widths (390 and 320) for the new look; `design-taste-frontend` and `ui-ux-pro-max` are not installed on this machine, so rule 9 was judged with `variante` and `emil-design-eng` only. The winning tile (`is-result-match`) with the new look was not seen. Crown on the divider line (B2) was drawn but not chosen.
- Tools: `out/shoot.mjs` now appends `<name>.css` from `CSSDIR` (or the output folder) to the page after load, so a CSS variant can be shot over the real game without touching the theme; name `X@tag=url` uses `X.css`. `out/planse_sheet.py` makes the side-by-side sheets.
- Next UI parts, not started: players table (right), results bar, idle pop-up sheets, header.


## State at the end of 2026-12-10: the client chose M5c; delivered in 3D and 2D; next is the UI

- **M5c** (`docs/img/variante/M5c.glb`) is the demo's default. M5, M5b, M4 stay as buttons.
- **3D delivery** (private archive `6ogdy/Ruleta-Royal-Six-3D-arhiva`, `livrari/2026-12-10-m5c/`): zip with
  `roata/roulette.glb` (byte-identical to M5c.glb), previews, README in Romanian (swap the GLB only, no code change).
  Ball checked on M5c in the local game: 0 NaN frames of 5398 (`out/ball_probe.mjs`, `out/nan_count.py`); a filmed round (`out/film_fast.mjs`) rested in 9 and the game
  announced 9. Archive commit 789c19e.
- **2D delivery** (`livrari/2026-12-10-m5c-2d/`): the five 760x760 layers of the 2D game in the M5c look, same radii
  as live and as v2. Generator `ruleta-2d/make_layers_m5c.py` in the archive (imports the v2 `make_layers.py` and
  overrides the wood: both cone and bowl from M5c's inside bake `ruleta-2d/m5ctex/inside.png`, cone centre
  (910.7, 912.7), veneer disc 417 px; pockets to a thin copper line at 214.5-219.5 px, number ring one colour).
- **Next session: the UI** (owner's step after the wheel). Start from the demo (`docs/joc.html`, `docs/theme/`).

## Update 2026-12-10 (night): M5b and M5c next to M5 in the demo

Owner: bowl wood "fix ca cea din centru, la culoare si textura", lines "in aceeasi culoare cupru ca si rama"; then
"pastram ambele ... si a 3-a varianta": demo buttons M5, M5b, M5c (M5 stays the default). Geometry byte-identical
in all three. Measured in the game (median; grain = mean pixel-to-pixel change, `out/wood_match.py`):
| | bowl left | bowl right | bowl grain | lines |
|---|---|---|---|---|
| cone (target) | (79,30,15) | | 6.8-7.6 | rim lit (200,131,80) |
| M5 | (63,21,13) | (45,18,11) | 2.5-2.7 | gold (165,102,38) |
| M5b | (75,28,14) | (68,26,13) | 4.2-4.4 | copper (164,125,76) |
| M5c | (86,30,15) | (61,24,13) | 3.7-4.0 | copper, as M5b |
- M5b: `WOOD_REP=3` (veneer repeated 3x around the bowl), `WOOD_TINT=0.67,0.40,0.16`, `LINE_COL=1.0,0.70,0.36`,
  `LINE_GLOW=0.5` (now the defaults in `out/blender/mahon3.py`); inside and outside baked together (`PARTS=inside,outside`
  with `WOOD_TEX=cone POCKET_3D=1`) into `out/m5b`.
- M5c: M5b's inside image, outside baked with `WOOD_REP=1` (M5's wide wedges) and M5b's tint, into `out/m5c`.
- Tried and dropped: `WOOD_GAMMA=1.35` (bowl went to (50,18,10)); the switch stays, default 1.0.

## Update 2026-12-10 (night, last): M5 = the live wheel, pockets and number boxes as one cell, two gold lines

M5 (`docs/img/variante/M5.glb`, demo button "M5 (nou)", the demo's default; M4 stays M4g for IT) keeps the live
geometry byte-identical (reskin_live check passed), so the ball is the live wheel's. Inside baked with
`SHAPE=live METAL=copper POCKET_3D=1 PARTS=inside blender ... -- <roulette.glb> <out/mahon3> <out/m5> bake 128`, outside
and turret images copied from the M4e/M4j bakes (bowl in the cone's veneer, `WOOD_TEX=cone`).
Per point, by object-space radius r/R_out (all in the POCKET_3D block of `out/blender/mahon3.py`):
- 0.40-0.5155: pocket colour by angle sector, emission `POCKET_GLOW` 0.6 plus `POCKET_WALL_GLOW` 2.0 x (1-|normal z|)
  (the back walls read (0,33,3) without it; now green tile (0,121,26), wall (0,107,25), floor (0,124,26)).
- 0.5155-0.653: the number ring is ONE sloped surface (`out/ring_verts.py`: vertices only at r 0.510-0.515 and
  0.650-0.655), so the whole slope takes the tile colour, no glow. The "two parts" the owner saw were colouring.
- Gold lines (0.80, 0.52, 0.10): `GOLD_LINE` 0.010 wide from 0.5155 (box/pocket edge), `GOLD_OUT` 0.641 to the edge.
- No copper lines on the ring (they read as an extra divider); the frets are diffuse copper (0.75, 0.30, 0.12).
- Shots like the GPT sheet's 6_sectiune: `py out/mk_shot.py` makes a temporary `docs/_shot.html` (three.js devtools
  hook, UI hidden); in the page set `scene.onBeforeRender` to place the camera and call `cam.updateMatrixWorld(true)`
  after `lookAt` (the game re-aims the camera each frame). Delete `_shot.html` after. The GPT views of the wheel
  (Higgsfield `gpt_image_2_6`, 2 credits each) are in `out/ref/gpt26_m4h/` (local only).
- Still unlike GPT (geometry, IT): wide fret blocks, flat pocket floors. Not checked on M5: a filmed round (meshes
  byte-identical to M4, which gave 0/1801 NaN frames).

## Update 2026-12-10 (after midnight): M4 = M4g, pockets coloured per point by angle (replaces POCKET_FILL)

The M4f pockets below were wrong (owner: "nu e bine"): seen from a top camera (`#sc={"cam":[0,3.2,0.001],"fov":30}`)
the colours ran across the frets, because the pocket floors are large faces running under the frets and the live UVs
are not laid out by angle. `POCKET_3D=1` in `out/blender/mahon3.py` (with SHAPE=live) colours the pocket band
(faces 0.40-0.515 R_out, frets excluded) in the shader from the object-space angle: sector k from the fret at T0
(4.85 deg), red when even, black when odd, green at 35, black at 36; asserted against the number ring's colours
(`RBRB...RGB`, read through the mesh UVs). Fret faces get a brighter diffuse copper (0.75, 0.30, 0.12).
`out/blender/probe_sectors.py` ray-casts the mesh: number tiles start/end at the fret angles (5.0/14.6 vs 4.85/14.55).
- Rebuild the inside: `SHAPE=live METAL=copper POCKET_3D=1 PARTS=inside blender ... -- <roulette.glb> <out/mahon3>
  <out/m4w_g> bake 128` (plain `out/mahon3` textures, not `mahon3_pf`); outside and turret images as for M4f.
- Still unlike the reference (owner to say what next): the frets read as thick light blades from the game camera,
  black pockets are flat black.
- Blender pitfall met here: after `me.attributes.new` a second time, fetch both attributes again by name; writing
  through the first handle hit freed memory (Windows heap corruption 0xc0000374, Blender died with no traceback).

## Update 2026-12-10 (late night): M4 = M4f, bowl in the cone's wood, pockets coloured to the numbers (pockets superseded above)

Owner, on M4: "acolo unde e rosu [bowl] sa fie aceeasi textura de lemn ca acolo unde e verde [cone]", then "negrul din
buzunare". Geometry still byte-identical (reskin_live check passed). Demo bar: v1 and v2 buttons hidden, M4 by default
(`#v=M1` / `#v=M2` links still work); "Ascunde planșa" hides only the idle pop-up (`.HowToPlayMesages`).
- Bowl: `WOOD_TEX=cone` in `out/blender/mahon3.py`: the live outside's UVs are polar around (0.5, 0.5); each bowl point
  reads the cone's veneer disc in `inside_albedo.png` (`out/cone_disc.py`: centre (0.4447, 0.5543), radius 0.2036) at
  the same angle, bowl band 0.335-0.56 spread over 0.25-0.97 of the disc radius. `WOOD_TINT` (default 0.41,0.18,0.12)
  darkens it: untinted, the bowl read (109,54,34) against the cone's (73,25,13); tinted, bowl (63,21,13), cone (72,25,12).
- Pockets: `POCKET_FILL=1` in `out/mahon3_tex.py`: the lacquer band 1292-1500 (4096-px units) between the pocket tiles
  and the number ring lies on the pockets' back half in the game (red pockets read half black). It now takes the tile's
  colour at the same angle; the copper line at 1276-1292 is gone, the frets run to 1500. A thin dark line still crosses
  each red pocket in the game (probably the baked crease between floor and wall; not checked).
- Rebuild (Windows, Blender 4.2): `POCKET_FILL=1 py out/mahon3_tex.py out/tex_orig out/mahon3_pf`;
  `SHAPE=live METAL=copper WOOD_TEX=cone PARTS=outside blender ... -- <roulette.glb> <out/mahon3> <out/m4w_e> bake 128`;
  `SHAPE=live METAL=copper PARTS=inside blender ... -- <roulette.glb> <out/mahon3_pf> <out/m4w_f> bake 128`; turret image
  copied from the earlier M4 (image 4); then `python out/reskin_live.py docs/img/roulette.glb out/mahon3_pf
  docs/img/variante/M4.glb bake=out/m4w_f` (with bake_outside.png from m4w_e in m4w_f).
- Not checked: a filmed round for NaN frames (meshes byte-identical). Delivery archive for IT still holds the older M4.

## Update 2026-12-10 (night): M4 with calm bowl wood, closer to v2

Owner: "cat mai aproape de [v2], dar sa nu stricam pozitia, dimensiunea, geometria, camera"; the 8 pins stay. Only the
outside's bake changed: the bowl read as dense wavy stripes from the game's top camera (neighbour-pixel difference
14.12 on the bowl in the game); now 4.67, mean colour (66,19,12) (was (80,21,13); M2 (79,17,5), so a little darker).
- Bake (Windows, Blender 4.2, outside only, ~2 min): `SHAPE=live METAL=copper WOOD_DIST=4 WOOD="42,10,3;54,14,4;68,18,6"
  PARTS=outside blender -b --factory-startup --python out/blender/mahon3.py -- <abs roulette.glb> <abs out/mahon3>
  <abs out/m4w_d> bake 128`. `bake_inside.png` and `bake_turret.png` in that folder are images 0 and 4 copied byte for
  byte from the previous M4.glb (`out/glb_images.py`), so inside and turret are unchanged.
- Build: `python out/reskin_live.py docs/img/roulette.glb out/mahon3 docs/img/variante/M4.glb bake=out/m4w_d`
  ("check passed: ... every mesh accessor byte-identical").
- Tried and dropped: lower distortion alone (`WOOD_DIST=1.5`: straight stripes, as dense); `WOOD_SCALE=3` (new switch,
  ring density, default 9) with the old or the low contrast: read as a vinyl record.
- Not checked: a filmed round for NaN frames (meshes are byte-identical, so the colliders are the same). The private
  delivery archive `livrari/2026-12-10-v2-geometrie-originala/` still holds the previous M4.

## Update 2026-12-10 (evening): M4, the live wheel with the v2 look, for IT

IT then said the ball is replayed from a simulation made on the live wheel: dimensions, the 8 deflector pins and every
collision surface must stay (the game takes the three meshes by name, scales them together to diameter 2 and builds
Rapier colliders from them). M3 below kept the boxes only (no pins, other surfaces), so it is withdrawn from the demo.
Owner: "cat mai asemanatoare cu V2, dar sa nu stricam codul celor de la IT".
- M4 (`docs/img/variante/M4.glb`, demo button "v2, geometria originală") = `docs/img/roulette.glb` with the v2 look
  baked onto the live meshes and UVs. Geometry, nodes, meshes, accessors: byte-identical (checked by the build).
- Bake: `SHAPE=live METAL=copper WOOD_DIST=4 WOOD="20,4,1;54,14,4;100,30,10" blender -b --factory-startup --python
  out/blender/mahon3.py -- <abs roulette.glb> <abs out/mahon3> <abs out/v2l> bake 128` (~7 min). `SHAPE=live` keeps every
  live mesh (no diamond edit, no growth, no pocket rebuild, no lathes); the outside's copper comes from its UV-radius
  bands (measured on the mesh: 0.56-0.76 rim faces and top, <0.335 and >1.0 the 8 pins). The wood values make the bowl
  read like M2 in the game (M4 (83,21,14), M2 (79,17,5)).
- Build: `python3 out/reskin_live.py docs/img/roulette.glb out/mahon3 docs/img/variante/M4.glb bake=out/v2l`: swaps the
  image bytes and rewrites the three materials (same names and order) as on M2: black base, the bake as emissive
  (`KHR_materials_emissive_strength` 2, turret 2.8), no specular, clear coat on the spinning inside. The game never reads
  materials (no material name or property in `RouletteApp-*.js`). Without `bake=` it makes a texture-only variant
  (first M4 try; flat, did not read as v2).
- The live UVs have no real overlap (measured per texel: 0 texels map two places of a part; an earlier 10-27% figure
  was triangles touching at their edges), so the bake is clean.
- Checked in the local game, no overrides: 0/1801 NaN frames; filmed rounds rested in 5 (texture-only try) and 26
  (final) and the result list matched.
- Still different from v2: the live shape (pins, flat wide rim, tall cone, small turret) and the original camera.
- Delivery: private archive `livrari/2026-12-10-v2-geometrie-originala/` (the M3 delivery was removed before any push).

## Update 2026-12-10 (late afternoon): v2 in the live wheel's dimensions (M3), for IT (withdrawn, see M4 above)

IT asked for the wheel's original dimensions (their reference file is byte-identical to `docs/img/roulette.glb`).
M3 (not kept in the repo; rebuild with the commands below) is v2's colours and pockets with every part's bounding box equal to the live part's,
so the game needs no code change: original camera `[0, 3, 1.5]`, the ball orbit computed by the game (no `__RR_SCENE`).
- Switch `DIMS=orig` in `out/blender/mahon3.py` and `out/mahon3.mjs` (default `ref` = M1/M2 unchanged): inside not grown
  (`RS` scales the radii tuned on the grown inside back), live cone height (the turret stands on it, the game's orbit
  reads its top), own pocket profile in the live band (floor to 0.50 R under the resting ball at 0.487, wall at 0.513),
  outside squeezed to y 0 below the track and stretched to the live top above it, turret scaled into the live turret's
  box, calmer wood (`WOOD_DIST` 1.5, the bowl read as zebra stripes from the top camera). `out/mahon3.mjs` fails
  unless every box is within 1e-6 of the live file and the nodes are identical.
- Rebuild: `METAL=copper DIMS=orig blender -b --factory-startup --python out/blender/mahon3.py -- <abs roulette.glb>
  <abs out/mahon3> <abs out/v2o> bake 128`, then `DIMS=orig node out/mahon3.mjs docs/img/roulette.glb out/v2o
  docs/img/variante/M3.glb 0.5`. gltf-transform 4.5.1 is installed under `out/node_modules` (gitignored).
- Checked in the local game, no overrides: 0/1801 NaN frames, orbit r 0.843 y 0.183, drop at s 12-14, rest r 0.488;
  a filmed round rested in 4 and the result list showed 4.
- Probe scripts (`ball_probe`, `film`, `film_fast`, `shoot`, `wheel_bounds`) now take `CHROME`, defaulting per platform.
- Delivery: private archive `livrari/2026-12-10-v2-dim-originale/` (zip: `roata/roulette.glb`, textures, previews,
  README in Romanian: swap the GLB only).

## State at the end of 2026-12-10: v2 accepted, delivered to the client

- **The client accepted v2** (M2.glb: v1's shape, copper colours) on **Sala 4**. The owner's next step is the UI.
- Delivery archive `Royal-Six-Ruleta-v2.zip` (20 MB): the wheel GLB (byte-identical to the live `docs/img/variante/M2.glb`),
  its four baked textures, Sala 4 as used in the game, pre-blurred and the sharp 2688x1520 original, `integrare/` (the three
  code changes the wheel needs: GLB, camera `[0, 2.65, 2.0]`, ball orbit 0.8436 / 0.1824, plus the background CSS),
  previews and a README in Romanian. Kept in the private archive repo, `livrari/2026-12-10-v2/`, and locally in
  `out/livrare/`. Not included: the UI, the Blender `.blend` (it holds local paths; clean it before sending if asked).
- Live demo: https://6ogdy.github.io/Ruleta-Royal-Six-3D/ opens v1 on Sala 4; v2 from the bottom bar.
- Open: the UI; a check on a real GPU screen (everything was seen in headless Chrome, WebGL on the CPU).

## Update 2026-12-10 (evening): v1 confirmed, v2 copper, the ball fixed, Sala 4 only

- **v1 confirmed** by the client: git tag `v1-confirmed` (commit d5958c5); it stays `docs/img/variante/M1.glb`. Its bake
  inputs and outputs are kept locally in `out/v1_confirmed/` (gitignored). Rebuilt once more for the ball fix below (same
  textures and geometry, only the file layout differs).
- **v2** = the same shape with the reference sheet's colours: `METAL=copper` in `out/blender/mahon3.py` (default `gold` = v1),
  baked to `out/v2`, built to `docs/img/variante/M2.glb`. Lip measured in the game (162,95,52), reference (157,83,49).
- Selector (`docs/index.html`): "v1 (confirmat)" (M1), "v2" (M2), "Ruleta actuală". Background is **Sala 4 only** (client's
  choice): the hall buttons are gone and `#t=` from older links is ignored.
- **The ball (the NaN note below is solved).** Two causes, both measured with `out/ball_probe.mjs` + `out/nan_count.py`:
  1. gltf-transform writes vertex attributes *interleaved* by default. The game builds its Rapier trimesh colliders from
     `geometry.attributes.position.array`, which for an interleaved attribute is the whole buffer (normals and UVs read as
     positions): garbage colliders, the ball's position NaN in 75-100% of frames. Proof: the live wheel through gltf-transform
     with `prune()` (which drops the unused TEXCOORD_1/2 and so changes the garbage) gave 100% NaN; written with
     `VertexLayout.SEPARATE`, 0%. All three writers (`out/mahon3.mjs`, `out/mahogany.mjs`, `out/crown3d.mjs`) now set
     SEPARATE. Check a file: no bufferView may hold more than one vertex accessor.
  2. The game's waiting orbit is `insideMesh radius x 1.29`; the M inside is 1.1182x wider, so the ball circled at 0.944
     instead of 0.8436, never reached the replay's start point (tolerance 0.02) and never dropped. The bundle now reads
     `window.__RR_SCENE.orbitR/orbitY` (same hook as the camera); `docs/joc.html` sets the live wheel's values (0.8436,
     0.1824) for M1 and M2.
  After both: 0% NaN on M1 and M2, the ball drops at second 13-14 and rests at 0.49-0.50 like the live wheel; a filmed
  round landed in 28 (black pocket), the result list showed 28.
- Probing tip: the probe and film scripts reuse a Chrome profile; delete it after changing the bundle or it runs the cached one.

## Update 2026-12-10 (afternoon): M1 in satin gold again, reference shape, new pockets

Owner: "sa nu fie cupru, sa fie gold satinat, dar forma in sine si alte culori sa fie ca in referinta". The copper of the
morning (`out/cupru.py`, a recolour of the baked textures) is superseded: M1 is baked again in Blender, now on this Mac
(Blender 5.2.5 LTS from Homebrew, `blender` on PATH; the pipeline ran unchanged on 5.2). Changes, all in
`out/blender/mahon3.py` and mirrored in `out/mahon3.mjs` where the GLB keeps the live inside mesh:
- Cone flattened to 0.35 of its rise (reference cone is almost flat); the turret sits on the new cone top (0.0639).
- Pockets rebuilt as their own part (`pockets.glb`, `bake_pockets.png`, a second primitive of the inside mesh, so it spins
  with it): the live pocket band (all faces with every corner in 0.45-0.5735 R, frets included) is cut out; new: a rounded
  gold rim on each side, 37 pockets with a concave floor and curved back wall in the colour of the number above (read from
  `inside_albedo.png` through the number ring's UV: 18 red, 18 black, 1 green), thin gold blades with a rounded top. The floor
  stays at the live height (0.004) where the ball rests (0.487 R). The gold of the spinning parts is diffuse (a metallic gold
  bakes black without the glossy pass). Not checked: a filmed round with the ball.
- Bowl wood colour tuned in the game against the reference (`WOOD` default "22,6,2;60,24,7;112,50,18": bowl p50 (85,23,9),
  reference (76,16,3)).
- Baked lamp glints on lip, bowl and side wall: tried, then removed by the owner ("hai sa stergem punctele luminoase");
  `GLINTS=20` turns them back on.
- Tuning switches: `PARTS=inside,outside,turret,pockets` bakes only those parts (outside alone ~1 min at 32 samples), `WOOD`,
  `GLINTS`; preview mode also renders a pocket close-up (`prev_pockets.png`).
- Rebuild: `python3 out/glb_images.py docs/img/roulette.glb out/tex_orig`, `python3 out/mahon3_tex.py out/tex_orig out/mahon3`,
  `blender -b --factory-startup --python out/blender/mahon3.py -- <abs roulette.glb> <abs out/mahon3> <abs out/mahon3> bake 128`
  (~9 min on CPU), `node out/mahon3.mjs docs/img/roulette.glb out/mahon3 docs/img/variante/M1.glb 0.5`.

## Update 2026-12-10 (morning): M1 back to copper, like the reference sheet

Owner, with the six-view reference sheet: "fa ca in referinta, sa fie cat mai asemanatoare". This reverses the satin gold of the night before.
- No Blender on the Mac used today, so the Blender bake was not rerun. `out/cupru.py` recolours the three baked emissive textures inside `docs/img/variante/M1.glb` and swaps only the image bytes (JSON, meshes and everything else unchanged, no gltf-transform pass): gold hues 26-70 -> copper hue 18 (reference rim and turret measure hue 19-22), bowl wood slightly darker (measured in the game (76,17,9), reference (77,15,2)), 16 lamp glints baked on the lip and softer ones on the outer bowl (the outside never spins and the camera is fixed), pocket frets darkened to 0.25 (the reference has thin dark separators).
- Rebuild from the gold file: `python3 out/cupru.py <gold M1.glb> docs/img/variante/M1.glb cu_hue=18 cu_sat=0.82 cu_gamma=1.0 wood_shift=2 wood_val=0.85 glints=16 g_lipgain=1.2 g_bowlgain=0.5 fret_val=0.25` (Pillow, numpy). The gold file is the M1.glb of commit 7082440.
- Camera: the game's camera was fixed at `[0,3,1.5]`, fov 39 (almost top-down). The bundle now reads `window.__RR_SCENE.cam/.fov`; `docs/joc.html` sets `[0, 2.65, 2.0]` only for `#v=M1` (three-quarter view like the reference). `#sc={"cam":[x,y,z],"fov":n}` overrides it for tuning. The live wheel keeps the old camera.
- Not changed: geometry (turret, frets, number ring sit where the ball replay needs them); the ball NaN flicker below.

## Update 2026-12-10: M1 in satin gold, reference proportions

Owner: same proportions as the reference, and "gold mai satinat, nu cupru si nu rosiatica".
- Proportions (`out/ref_radii.py` on `out/ref/gpt26/1_sus.png`, outer radius = 1): reference number ring ends at 0.73, live wheel at 0.653. The inside now grows x1.1182 in x/y (heights kept) in both `out/blender/mahon3.py` and `out/mahon3.mjs` (`RING = 0.73`); the outside bowl below 0.80 is squeezed to meet it. Track, wall and rim do not move.
- Why only that: the ball is replayed in world units (`out/wheel_bounds.mjs` + `out/ball_phases.py`: track 0.842, pocket rest 0.487 of the rim). Pocket 0.487 stays inside the new pocket band (0.46-0.58). The game places the number text from the inside's size: text radius 0.581 -> 0.650, measured.
- Still different: wood bowl 0.73-0.86 (reference 0.74-0.90, the ball track sets 0.86); side height of the body not changed.
- Gold: base `GOLD = (0.95, 0.71, 0.15)` (warm lights kept: neutral light greyed the mahogany), satin roughness 0.24, frets (0.48, 0.36, 0.08), `TURRET_TINT` back to [1, 1, 1], `TURRET_GAIN` 2.4. Measured in the game: rim (199,169,75), turret (212,171,73), was copper / cream (225,202,155).
- Rebuild: copy `out/mahon3/*_albedo.png *_cu.png` into a work folder, then the same commands as below with that folder (bake ~3.5 min at 128 samples).
- Not checked: the ball landing in the bigger pockets on M1 (the NaN issue above hides it).
- Later the same day (owner: "fa o fix asa ca structura si componenta", "pare foarte adanca"): the outside is no longer the live mesh but a lathe (`PROF` in `out/blender/mahon3.py`) after `4_profil` and `6_sectiune`: one thick gold lip (flat top, rolled outer edge), a thin band under it, convex wood side, plinth at 0.885 R, one shallow bowl from the number ring to the lip (lip top 0.135, ball top 0.107; clearance 0.0145 vs ball radius 0.0128). The body goes below 0 (-0.06) to keep the reference height 0.37 R: the game places the wheel by its node, not its bounds (bottom stays at y -0.0019, scale 195.084). Metal comes from the face attribute `metal`; the wood is procedural (no seams), no clear coat on the bowl (it mirrored the lip as a grey veil, `out/blender/probe_haze.py`). Turret base 0.16 R (top 0.3855), `TURRET_GAIN` 1.4. Measured in the game: bowl (102,16,10), reference (93,20,5); turret (142,89,22), reference (140,66,27).
- Result pop-up: `backdrop-filter: blur(18px) brightness(.6)` on `.HowToPlayMesages .con-message` (theme), seen working at second 40.

## Note for the IT team (2026-12-10): the ball flickers with M1 (SOLVED the same evening, see the update at the top)

With `#v=M1` the ball blinks during the spin. Measured in the running game (three.js scene caught through the `__THREE_DEVTOOLS__` hook, `out/ball_probe.mjs`, then `out/nan_count.py`): the ball's world position is `NaN` in about 75% of frames (406 of 541) with M1, 0 of 541 with the live wheel (`#t=s1`, `docs/img/roulette.glb`), same round. Three.js does not draw a mesh at `NaN`, hence the blinking.
It does not depend on any one part: M1 with the live outside, turret or inside put back, or with plain materials and no extensions, all gave 76-77% `NaN`. What every tested file had in common is that it was written by `gltf-transform` from M1. Not investigated further (the owner leaves the code to IT). Film a round frame by frame: `node out/film_fast.mjs <dir> 8 16 <url>`.

## Update 2026-12-09 (late night): minimal left panels, variant C

The owner found the gold frames of the left panels "too much". Three CSS variants were shown (A thin copper line per block, B no frames, C one shared panel); the owner picked **C**. It is now the theme's look whenever `#t=s1..s4` is on (block at the end of `docs/theme/negru-auriu.css`, `:root.theme-negru` rules):

- One wine panel (`--wine`) with a 1px copper outline (`--cu-line`) behind the whole left column (`.bonus-cylinders:before`); no frame images. The cylinders' `:after` is now the copper outline of the result row; titles are flat copper and straight (the game's per-letter curve is an inline transform, overridden).
- Bonus tiles are flat red / black / green (`--t-red`, `--t-black`, `--t-green`), multiplier in light copper `--cu-hi` (#f6d3b5: contrast 4.6 on green, 6.4 on red; plain copper was 2.17 on green). Empty tiles keep the crown, tinted copper and dimmed.
- The CSS lines pointing at `docs/theme/lux/*.png` were removed; the images are still in the folder, unused by the theme (delete only with the owner's OK).
- Not seen live: the winning tile (`is-result-match`, copper outline instead of the gold `matchBonus*.png`): it only shows when the ball lands on a bonus number, which did not happen in several minutes of watching.
- `out/shoot.mjs` takes `SEC=14-22` (capture window, tiles are filled from about second 9), `SIZE=390x844` and `DPR=3`. `out/planse_sheet.py` puts the left-panel crops side by side; `out/contrast.py` gives WCAG ratios.
- At phone widths the whole 1920x1080 game is scaled down (about 0.2 at 390 wide), so the panel titles are about 3.5 CSS px there. That is the existing scaling, not this change.

## Update 2026-12-09 (night): M1 rebuilt in Blender

The owner rejected the recoloured M1 ("not like the reference"). M1 (`docs/img/variante/M1.glb`) is now rebuilt in Blender 4.2, run from the command line (the Blender MCP add-on was not connected):

- Inside (pockets, number ring) keeps the live game's mesh: the ball is replayed from recorded frames (`setTranslation(uK(d0[1]))` in the game bundle) and the number text sits at `0.445` of the inside's size, so that geometry must not move. The outside keeps the live mesh **without the 8 deflector diamonds** (owner's request); a filmed round landed on the announced number (33). Not seen at 4 fps: whether the ball jumps where the diamonds were.
- New copper turret, a lathe after the GPT Image 2.6 view `5_turela` (the 6 regenerated views of the client's wheel are local only, `out/ref/gpt26/`, not in this repo), same top `0.3369` as before.
- Lighting is baked in Cycles from the game's camera (`bake.view_from = ACTIVE_CAMERA`) and travels as an emissive texture with `KHR_materials_emissive_strength`; base colour black and `KHR_materials_specular` 0, so the game's lights (ambient 0.25, directional 8) and its ACES tone mapping do not wash it out.
- Rebuild: `python3 out/glb_images.py docs/img/roulette.glb out/tex_orig`, `python3 out/mahon3_tex.py out/tex_orig out/mahon3` (albedo and copper masks), then `blender -b --factory-startup --python out/blender/mahon3.py -- <abs roulette.glb> <abs out/mahon3> <abs out/mahon3> bake 128` (absolute paths; `preview` renders two views instead), then `node out/mahon3.mjs docs/img/roulette.glb out/mahon3 docs/img/variante/M1.glb 0.5` (last number: exposure; turret gain and tint at the top of the script).
- Traps found: the live number ring faces point down (flipped only for the bake); the pocket frets' UVs are islands in the texture corners (`rr > 1790`); imported parts stay selected, so a UV unwrap in edit mode hits them too; a rough dielectric base layer turns any bright emitter into a grey haze on the lacquer (the turret's light strips are light-linked to the turret only).
- Compare with the reference: `node out/shoot.mjs out/cmp_m1 m=http://localhost:<port>/joc.html#v=M1&t=s1`, then `python3 out/pair.py out/cmp_m1/m.png out/cmp_m1/pair.jpg` (needs the client's screenshot at `out/ref/client_wheel.png`, private, not in this repo). Film a round: `node out/film.mjs <dir> 75 <url>`.
- Still different from the reference: ring proportions (number ring at 0.62 of the wheel radius, reference 0.73; changing it means new inside geometry and moving the number text), the game's top-down camera, the number font (troika text in the game).

## Update 2026-12-09 (evening): client feedback, mahogany wheel and casino halls

The client asked for the wheel and background of their own reference screen: a glossy mahogany wheel with copper rims and a classic copper turret, and a casino hall behind it. Done and pushed (public 6da84f1, archive 92a865c):

- Wheel `docs/img/variante/M1.glb`, built from the live game's own wheel (`docs/img/roulette.glb`) by `out/mahogany.py` (textures: mahogany wood, sunburst veneer on the cone, copper lips on the rim, baked copper turret texture) and `out/mahogany.mjs` (clearcoat on the wood, a tiered copper turret as a lathe inside the old turret's bounds, top 0.3369).
- Backgrounds `docs/theme/bg/sala1..4.jpg` (1920x1080), generated sharp at 2688x1520 (sharp originals, for Figma or a new blur: private archive `surse/bg-sala/`). Blur and the darkening under the side panels are in `docs/theme/negru-auriu.css` (`--sala-blur`, `--sala-dim`, the `.App::before` and `::after` layers), so they can be tuned without new images. `#b=<px>` in the link sets the blur.
- Rebuild the wheel: `python3 out/glb_images.py docs/img/roulette.glb out/tex_orig`, then `python3 out/mahogany.py out/tex_orig out/tex_new` (needs Pillow and numpy), then `node out/mahogany.mjs docs/img/roulette.glb out/tex_new docs/img/variante/M1.glb` (same npm packages as crown3d.mjs). Material and colour numbers are at the top of each script.
- Screenshots: `node out/shoot.mjs <out_dir> name=http://localhost:<port>/joc.html#v=M1&t=s1` with `docs/` served on any port but 8766. The script has the Windows Chrome path; on a Mac use `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`.
- Not checked yet: the live Pages link in a real browser, phone widths, speed on the owner's screen. Waiting for the client's reaction to M1 and Sala 1 to 4.
- Selector: wheel Mahon or current; background Sala 1 to 4 or current. L1, L2, `background-negru.png` and `bg1..3.jpg` were removed from the public repo and copied to the private archive under `versiuni/2026-12-09-coroana-octogon/`. The open items below about L1 and L2 no longer apply to the public demo.

State at the end of the session of 2026-12-08. Everything below is pushed unless it says otherwise.

## Where things are

| What | Where |
|---|---|
| Public repo, Pages source | `6ogdy/Ruleta-Royal-Six-3D`, branch `main`, Pages from `/docs` |
| Live demo | https://6ogdy.github.io/Ruleta-Royal-Six-3D/ (`#v=L1&t=b1` picks wheel and background) |
| Old demo repo | `6ogdy/Ruleta-Royal-Six-3D-demo`, public, **still exists**; the owner deletes it later (the `gh` token has no `delete_repo`). Its link still works until then. |
| Private archive | `6ogdy/Ruleta-Royal-Six-3D-arhiva`: the full old history, Blender sources, the scraping script, client screenshots. Never copy those into the public repo. |

Clone fresh: `git clone https://github.com/6ogdy/Ruleta-Royal-Six-3D.git`. The folder `Royal Six ` on the owner's Mac is still a clone of the old demo repo; replace it with this clone (ask first).

## Git access (important)

`gh` is active as `design-mkt-1`, which has no write access. Push with the other logged-in account for one command, without switching:

```
GH_TOKEN=$(gh auth token --user 6ogdy) git -c credential.helper= -c credential.helper='!gh auth git-credential' push origin main
```

Pages takes about 30 s after a push; refresh hard (Cmd+Shift+R), the GLB and CSS get cached.

## What was done

- Selector bar on `docs/index.html`: wheel (1 crown, 2 octagon, current) and background (black and gold, three generated backgrounds `docs/theme/bg/bg1..3.jpg`, current). Hash: `#v=L1|L2`, `#t=negru|b1|b2|b3`. Wiring: `docs/joc.html` head script and `docs/theme/negru-auriu.css`.
- Backgrounds: owner wants black as the main colour and gold only as thin accents ("too much gold looks gaudy"). Panels in the theme are black again. A horizon variant was removed.
- 3D crown of the L1 wheel replaced (`out/crown3d.mjs`), 2026-12-09: a closed royal crown modelled after real crown references (the owner rejected an open three-prong ring and two prototypes). Five big prongs alternating with five small ones, a thick rounded edge, a tulip flare, a solid band with rolled lips; cut rubies (flat table, bevelled facets) in raised gold settings on the band, on every big prong (rhombus) and on every big tip; a black velvet cushion with five low gold arches and a ruby on top, so it reads as a crown from the game's top-down camera. Wheel's own `PolishedGold` material; scaled uniformly so the top stays at 0.205.
- UI crowns unified on the header crown (`docs/theme/lux/titleFrame.png`): `docs/theme/crown.png` for the empty bonus tiles is a Higgsfield redraw of it, background removed.

## Open items, in the order the owner cares

1. **Wheel looks pixelated** to the owner. Not reproduced: at devicePixelRatio 2 the canvas (2200x2160) is crisp; at ratio 1 it is 1100x1080 and visibly softer. Forcing ratio 2 for everyone **froze the owner's page** and was reverted (commit `420c120`). Ask which screen they use (laptop or external monitor, resolution) before trying again. Ideas: opt-in `#d=1.5` ratio override (not implemented), a cap of 1.5, texture anisotropy, only the 3D canvas instead of the whole window. The wheel numbers are troika text, not textures.
2. **Wide gold ring around the wheel** is still too much gold (in the `PolishedGold` and `EdgeGold` materials of `docs/img/variante/L1.glb` and `L2.glb`, and `outside_baseColor` textures).
3. The new 3D crown has 49k triangles (the old one 18k) and the turret is the ball's trimesh collider. Its speed on the owner's screen is not measured: the app's built-in browser ran both the old and the new wheel at about 3 fps, so it could not tell them apart. If the page is slow, lower `SEG`, `VR` and the tube segments in `out/crown3d.mjs` first.
4. Not checked: wheel `L2` with the new backgrounds, phone widths (390 and 320), other crowns in the UI (the winning tile and the cylinder frame, `docs/theme/lux/matchBonus*.png`, `cilindru.png`), the new empty-tile crown at full resolution.
5. The owner deletes the old demo repo.

## Technical notes

- The game is a minified React Three Fiber bundle (`docs/assets/RouletteApp-*.js`); the wrapper `docs/index.html` shows `docs/joc.html` in a 1920x1080 iframe scaled to the window.
- The turret mesh (`geo1_turret_0`) is a **trimesh collider** for the ball. The game centres all meshes on the bounding box of inside, outside and turret together, so a turret taller than `y = 0.211` (file units x100) shifts the whole wheel down. Keep the crown below that; `out/crown3d.mjs` prints the top.
- `out/crown3d.mjs <in.glb> <out.glb>` is idempotent (it drops everything but the Lacquer base first) and needs `npm i three@0.160.0 @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions` (three.js builds the geometry). Rubies need a low gloss (roughness 0.12, no clearcoat) or their tables burn white under the game's top light.
- To inspect the wheel at native resolution: serve `docs/`, hide the winners panel (`.HowToPlayMesages{display:none}`; it shows over the wheel for part of every minute, a round starts at second 0), then draw the canvas into a 2D canvas inside a `requestAnimationFrame` pair and `POST` the data URL to a small local server that writes it to a file.
- Port 8766 on the owner's Mac is used by another project; use another port.
- `docs/` contains the game's own front-end, audio and logos, only so the demo runs; it includes the live game's WebSocket address. Do not add the Blender sources, the scraping script or client screenshots to this public repo.
