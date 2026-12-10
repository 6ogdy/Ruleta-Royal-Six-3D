# Colour samples from the M5c wheel in the round capture (median of a 7x7 patch), for the left-panel variants.
import sys
from PIL import Image
from statistics import median
r = Image.open(sys.argv[1]).convert('RGB')
def at(x, y):
    px = [r.getpixel((x + dx, y + dy)) for dx in range(-3, 4) for dy in range(-3, 4)]
    return '#%02x%02x%02x' % tuple(int(median(c[i] for c in px)) for i in range(3))
pts = {
    'rim highlight (outer ring, top)': (940, 92),
    'rim mid (outer ring, left)': (470, 520),
    'rim dark (outer ring, bottom)': (940, 940),
    'bowl wood (left of track)': (560, 470),
    'bowl wood (top)': (900, 170),
    'cone wood (centre)': (850, 470),
    'red pocket': (920, 700),
    'black pocket': (990, 310),
    'number ring red cell': (940, 268),
    'gold line between rings': (1222, 455),
    'turret copper': (940, 440),
}
for k, (x, y) in pts.items():
    print(f'{k:34s} {at(x, y)}')
