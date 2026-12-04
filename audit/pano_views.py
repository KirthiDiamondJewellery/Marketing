"""equirect pano -> rectilinear views. usage: python3 pano_views.py pano.jpg outprefix [fov=90] [size=1024]
views: yaw 0,45,...,315 at pitch 0 (yaw measured CCW from world +X, matching pano convention: image x = 0.5 - yaw/2pi),
plus floor (pitch -60) and ceiling (+60) at yaw 0/90/180/270. Filenames carry yaw/pitch."""
import sys, numpy as np
from PIL import Image
src, pre = sys.argv[1], sys.argv[2]; fov = float(sys.argv[3]) if len(sys.argv) > 3 else 90; N = int(sys.argv[4]) if len(sys.argv) > 4 else 1024
im = np.asarray(Image.open(src).convert('RGB')); H, W = im.shape[:2]
f = 0.5 * N / np.tan(np.radians(fov) / 2); u, v = np.meshgrid(np.arange(N) - N / 2 + .5, np.arange(N) - N / 2 + .5)
def view(yaw, pitch):
    d = np.stack([np.full_like(u, f), -u, -v], -1)  # x fwd, y left, z up
    p = np.radians(pitch); R1 = np.array([[np.cos(p), 0, -np.sin(p)], [0, 1, 0], [np.sin(p), 0, np.cos(p)]])
    y = np.radians(yaw); R2 = np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1]])
    d = d @ R1.T @ R2.T; lon = np.arctan2(d[..., 1], d[..., 0]); lat = np.arctan2(d[..., 2], np.hypot(d[..., 0], d[..., 1]))
    x = ((0.5 - lon / (2 * np.pi)) % 1) * W; yy = (0.5 - lat / np.pi) * H
    return Image.fromarray(im[np.clip(yy.astype(int), 0, H - 1), np.clip(x.astype(int), 0, W - 1)])
for yaw in range(0, 360, 45): view(yaw, 0).save(f'{pre}_y{yaw:03d}_p0.jpg', quality=88)
for yaw in (0, 90, 180, 270):
    view(yaw, -55).save(f'{pre}_y{yaw:03d}_floor.jpg', quality=85); view(yaw, 55).save(f'{pre}_y{yaw:03d}_ceil.jpg', quality=85)
