# Side by side: left rim of our game screenshot and of the client's reference, same wheel-relative scale.
# py out/rim_pair.py <game.png> <ref.png> <out.png>
import sys
from PIL import Image
g = Image.open(sys.argv[1]).convert('RGB').crop((450, 330, 640, 680))          # game wheel: x 455..1435 (R ~490)
r = Image.open(sys.argv[2]).convert('RGB').crop((0, 90, 66, 210))             # reference wheel: x 2..370 (R ~184)
k = 490 / 184; r = r.resize((int(r.width * k), int(r.height * k)), Image.LANCZOS)
H = 700; g = g.resize((int(g.width * H / g.height), H)); r = r.resize((int(r.width * H / r.height), H))
o = Image.new('RGB', (g.width + r.width + 20, H), (0, 0, 0)); o.paste(g, (0, 0)); o.paste(r, (g.width + 20, 0)); o.save(sys.argv[3])
