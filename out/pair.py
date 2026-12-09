# Reference and current M1 side by side at the same height: py out/pair.py <m1 screenshot> <out.jpg>
import sys
from PIL import Image, ImageDraw, ImageFont
H = 900
def fit(im): return im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
a = fit(Image.open('out/ref/client_wheel.png').convert('RGB'))
b = fit(Image.open(sys.argv[1]).convert('RGB').crop((450, 70, 1450, 980)))
s = Image.new('RGB', (a.width + b.width + 60, H + 70), (14, 8, 6)); d = ImageDraw.Draw(s)
f = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 34)
s.paste(a, (20, 60)); s.paste(b, (40 + a.width, 60))
d.text((20, 10), 'Referinta client', fill=(235, 220, 205), font=f); d.text((40 + a.width, 10), 'M1 acum, in joc', fill=(235, 220, 205), font=f)
s.save(sys.argv[2], quality=90); print(s.size)
