# Contact sheet of a filmed round: py out/film_sheet.py <dir> <first> <last> <step> <out.jpg>
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
d, a, b, st, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
fs = sorted(glob.glob(f'{d}/f*.jpg'))[a:b:st]
W = 300; ims = [Image.open(f).resize((W, round(W * 910 / 1000))) for f in fs]
cols = 6; rows = (len(ims) + cols - 1) // cols; h = ims[0].height + 24
s = Image.new('RGB', (cols * W, rows * h), (10, 8, 6)); dr = ImageDraw.Draw(s); f = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 18)
for i, (im, p) in enumerate(zip(ims, fs)):
    x, y = (i % cols) * W, (i // cols) * h; s.paste(im, (x, y + 24)); dr.text((x + 4, y + 2), os.path.basename(p)[:-4], fill=(230, 220, 200), font=f)
s.save(out, quality=85); print(len(ims), s.size)
