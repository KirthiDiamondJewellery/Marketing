import sys, os
from PIL import Image
D, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
CROPS = {   # name: (view, box) -> saved at 2x
 '1_spines_b':      ('b_oblique',    (360, 120, 940, 560)),
 '1_spines_d':      ('d_library_up', (500, 540, 720, 800)),
 '2_bagru_c':       ('c_linen_ajar', (780, 400, 960, 540)),
 '3_saffron_c':     ('c_linen_ajar', (690, 370, 880, 560)),
 '4_petrol_b':      ('b_oblique',    (360, 540, 700, 760)),
 '4_petrol_d':      ('d_library_up', (560, 230, 720, 470)),
}
for n, (v, b) in CROPS.items():
    im = Image.open(os.path.join(D, v + '.jpg')).crop(b); im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(os.path.join(OUT, n + '.jpg'), quality=90)
print('ok')
