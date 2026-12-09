# Prints mean colour of boxes: py out/sample.py img x0,y0,x1,y1:name ...
import sys, numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(float)
print('size', a.shape)
for s in sys.argv[2:]:
    box, name = s.split(':'); x0, y0, x1, y1 = map(int, box.split(','))
    r = a[y0:y1, x0:x1].reshape(-1, 3)
    print(name, r.mean(0).round(), 'p10', np.percentile(r, 10, 0).round(), 'p90', np.percentile(r, 90, 0).round())
