"""sample rendered pixels: python3 sample.py dir 'img:x:y:label' ...  (11x11 median box, hex)"""
import sys, os
import numpy as np
from PIL import Image
d = sys.argv[1]; cache = {}
for spec in sys.argv[2:]:
    img, x, y, lab = spec.split(':', 3); x, y = int(x), int(y)
    a = cache.setdefault(img, np.asarray(Image.open(os.path.join(d, img)).convert('RGB')))
    b = a[max(0, y - 5):y + 6, max(0, x - 5):x + 6].reshape(-1, 3)
    m = np.median(b, axis=0).astype(int)
    print('%-28s %-24s (%4d,%3d)  #%02x%02x%02x' % (lab, img, x, y, *m))
