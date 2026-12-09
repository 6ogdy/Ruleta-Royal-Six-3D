# Handoff for the next session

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
