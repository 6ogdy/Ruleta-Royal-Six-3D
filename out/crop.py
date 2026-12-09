# Crop and enlarge: py out/crop.py <img> x0 y0 x1 y1 scale <out>
import sys
from PIL import Image
f, x0, y0, x1, y1, s, o = sys.argv[1], *map(int, sys.argv[2:7]), sys.argv[7]
im = Image.open(f).crop((x0, y0, x1, y1)); im.resize((im.width * s, im.height * s), Image.LANCZOS).save(o)
