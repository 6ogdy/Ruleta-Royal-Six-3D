# WCAG contrast ratio of two hex colours: py out/contrast.py c8865a 8f1a22 ...  (pairs)
import sys

def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

a = sys.argv[1:]
for fg, bg in zip(a[::2], a[1::2]):
    l1, l2 = sorted((lum(fg), lum(bg)), reverse=True)
    print(fg, 'on', bg, round((l1 + 0.05) / (l2 + 0.05), 2))
