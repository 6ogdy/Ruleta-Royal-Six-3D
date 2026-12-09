# Centre of the wheel (cone and pockets) from chosen frames of a filmed round, side by side:
# py out/cone_frames.py <film dir> <out.jpg> f000_ f016_ ...
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
d, out, keys = sys.argv[1], sys.argv[2], sys.argv[3:]
fs = sorted(glob.glob(f'{d}/f*.jpg'))
pick = [next(f for f in fs if os.path.basename(f).startswith(k)) for k in keys]
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 20)
c = Image.new('RGB', (len(pick) * 420, 450), (10, 8, 6)); dr = ImageDraw.Draw(c)
for i, p in enumerate(pick):
    im = Image.open(p); w, h = im.size
    c.paste(im.crop((int(w * .27), int(h * .22), int(w * .73), int(h * .72))).resize((410, 410)), (i * 420, 40))
    dr.text((i * 420 + 4, 8), os.path.basename(p)[:-4], fill=(230, 220, 200), font=font)
c.save(out); print([os.path.basename(p) for p in pick])
