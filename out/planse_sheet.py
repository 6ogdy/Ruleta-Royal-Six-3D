# Side-by-side crop of the left panels from full 1920x1080 shots, with a label over each.
# py out/planse_sheet.py <out.png> <label>=<shot.png> ...
import sys
from PIL import Image, ImageDraw, ImageFont

BOX = (20, 130, 470, 950)  # left panels in the 1920x1080 frame
out, *jobs = sys.argv[1:]
w, h = BOX[2] - BOX[0], BOX[3] - BOX[1]
sheet = Image.new('RGB', (w * len(jobs) + 10 * (len(jobs) - 1), h + 50), (20, 20, 20))
font = ImageFont.truetype('arial.ttf', 30)
for i, job in enumerate(jobs):
    label, path = job.split('=', 1)
    x = i * (w + 10)
    sheet.paste(Image.open(path).convert('RGB').crop(BOX), (x, 50))
    ImageDraw.Draw(sheet).text((x + 10, 8), label, fill=(255, 255, 255), font=font)
sheet.save(out)
print(out, sheet.size)
