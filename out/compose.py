"""Put each wheel render into the live 1920x1080 screen, in the empty centre, nothing else moved.

py -I out/compose.py <live.png> <out_dir> <render1.png> [render2.png ...]
Centre area measured on the live screen: cylinders end at x~410, players table starts at x=1466.
"""
import sys, os
from PIL import Image, ImageDraw, ImageFilter

live, out_dir, renders = sys.argv[1], sys.argv[2], sys.argv[3:]
CX, BOTTOM, WIDTH = 938, 950, 880  # wheel centre x, wheel bottom y, wheel width (px)

base = Image.open(live).convert("RGBA")
assert base.size == (1920, 1080), base.size
for r in renders:
    w = Image.open(r).convert("RGBA")
    w = w.crop(w.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())
    k = WIDTH / w.width
    w = w.resize((WIDTH, round(w.height * k)), Image.LANCZOS)
    x, y = CX - WIDTH // 2, BOTTOM - w.height
    # soft contact shadow so it sits on the floor line
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((x + 40, BOTTOM - 70, x + WIDTH - 40, BOTTOM + 30), fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(28))
    img = Image.alpha_composite(base, sh)
    img.alpha_composite(w, (x, y))
    name = os.path.splitext(os.path.basename(r))[0].replace("roulette_A_", "compozitie_")
    img.convert("RGB").save(os.path.join(out_dir, name + ".png"))
    print(name, "wheel box", (x, y, x + WIDTH, BOTTOM))
