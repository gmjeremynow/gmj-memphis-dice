"""Approximate preview of the Rad d4: the pattern texture on each face and the
numbers near the corners, the way Dice So Nice! places them on a d4."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
m = json.load(open(os.path.join(HERE, "dsn-meshes.json")))["d4"]
pos = np.array(m["pos"]).reshape(-1, 3)
tex = np.array(Image.open(os.path.join(HERE, "..", "textures", "d4-pattern.png")).convert("RGB")) / 255
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf"
EDGE = np.array([0xe8, 0xe6, 0xe0]) / 255
# tetrahedron corners: the 4 most spread-out vertex directions
dirs = pos / np.linalg.norm(pos, axis=1, keepdims=True)
corners = [dirs[np.argmax(dirs @ np.array(v))] for v in [(1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1)]]
corners = [pos[np.argmax(dirs @ c)] for c in corners]
faces = [[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]]
def rot(ax, ay):
    cx, sx, cy, sy = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay)
    return np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
def render(ax, ay, size=300):
    Rm = rot(ax, ay); C = np.array(corners) @ Rm.T; C /= np.abs(C).max(); C *= size * 0.42
    img = Image.new("RGB", (size, size), (30, 30, 30)); d = ImageDraw.Draw(img)
    L = np.array([0.3, -0.5, 0.8]); L /= np.linalg.norm(L)
    order = sorted(faces, key=lambda f: C[f, 2].mean())
    for f in order:
        a, b, c = C[f]; n = np.cross(b - a, c - a)
        if n[2] < 0: n = -n; f = [f[0], f[2], f[1]]; a, b, c = C[f]
        n /= np.linalg.norm(n)
        if n[2] <= 0.05: continue
        shade = 0.5 + 0.5 * max(n @ L, 0)
        pts = [(p[0] + size / 2, -p[1] + size / 2) for p in (a, b, c)]
        # texture fill
        mask = Image.new("L", (size, size), 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
        t = Image.fromarray((tex * shade * 255).astype(np.uint8)).resize((size, size))
        img.paste(t, (0, 0), mask)
        d.line(pts + [pts[0]], fill=tuple(int(x * 255) for x in EDGE), width=3)
        cen = np.mean(pts, 0)
        for vi, p in zip(f, pts):
            q = np.array(p) * 0.62 + cen * 0.38
            ang = math.degrees(math.atan2(-(p[1] - cen[1]), p[0] - cen[0])) - 90
            lab = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
            ImageDraw.Draw(lab).text((30, 30), str(vi + 1), font=ImageFont.truetype(FONT, 34), fill="#111111", anchor="mm", stroke_width=4, stroke_fill="#f4f2ec")
            lab = lab.rotate(ang, resample=Image.BICUBIC)
            img.paste(lab, (int(q[0] - 30), int(q[1] - 30)), lab)
    return img
out = Image.new("RGB", (600, 300), (30, 30, 30))
out.paste(render(-0.5, 0.7), (0, 0)); out.paste(render(0.9, 2.1), (300, 0))
out.save(sys.argv[1])
