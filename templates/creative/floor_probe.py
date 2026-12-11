"""Measure how bright a floor of a given color renders under a theme (Blender Workbench), for art_direction calibration.
usage: python3 floor_probe.py theme.json #RRGGBB exposure -> prints mean sRGB of the floor patch (0-255) as JSON"""
import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studio3d"))
import s3d as S
import numpy as np
from PIL import Image
th = json.load(open(sys.argv[1])); th = json.loads(json.dumps(th))
th["palette"]["floor"] = sys.argv[2]; th["lighting"]["exposure"] = float(sys.argv[3]); th["lighting"]["dof"] = False
S.apply_theme(th); s = S.reset(); s.render.resolution_x, s.render.resolution_y = 96, 160
S.ground(r=40)
out = []
for el in (18, 30, 45):
    S.camera(40, S.orbit_point((0, 0, 0), 12, 20, el), (0, 0, 0))
    S.render_still("/tmp/fp.png", 1)
    a = np.asarray(Image.open("/tmp/fp.png").convert("RGB"), np.float32)
    out.append(a[70:110, 30:66].reshape(-1, 3).mean(0))
print(json.dumps([round(float(x), 1) for x in np.mean(out, 0)]))
