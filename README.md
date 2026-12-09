# Ruleta Royal Six 3D

Redesign demo for the Royal Six Roulette game screen: black and gold palette, new 3D roulette wheel variants, new backgrounds.

**Live demo:** https://6ogdy.github.io/Ruleta-Royal-Six-3D/

The buttons at the bottom switch the wheel (1 crown, 2 octagon, current) and the background (black and gold, three black-dominant generated backgrounds with limited gold, current). The 3D wheel is on screen during a round; a round starts at second 0 of every minute.

Direct links: `#v=M1` picks the mahogany wheel, `#t=s1` to `#t=s4` pick one of the casino hall backgrounds, `#b=<px>` sets the background blur (default 6, `#b=0` sharp). The crown and octagon wheels and the black and gold backgrounds are archived in the private repo (`versiuni/2026-12-09-coroana-octogon`).

## Folders

| Folder | What it holds |
|---|---|
| `docs/` | the demo served by GitHub Pages (`docs/index.html`, game page `docs/joc.html`, theme in `docs/theme/`, wheels in `docs/img/variante/`) |
| `demo/` | three.js demo with the game's camera and lights; keys 1/2/3 switch variants, 0 shows the current wheel |
| `mockups/` | first static layout mockups (A/B/C) |
| `concepte/` | luxury concepts generated with Higgsfield (1 crown, 2 octagon, 3 jewel) and the simple crown reference |
| `assets/` | 2D game assets, the original roulette model, the simple crown model, the luxury UI art |
| `out/` | the scripts that build the art and the models (Python, Node, Blender) |

## Run it locally

```
cd docs
python3 -m http.server 8766
```

Open http://127.0.0.1:8766/index.html.

## Notes

- The Blender sources, the scraping script and the client presentation are not in this repository.
- The game front-end files in `docs/` (script bundles, audio, fonts, logos, original models) belong to their owners and are included only so the demo runs.
