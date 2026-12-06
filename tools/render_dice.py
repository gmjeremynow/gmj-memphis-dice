"""Software-render the VHS dice from the Dice So Nice! meshes and face PNGs."""
import json, math, os, sys
import numpy as np
from PIL import Image
OUT = sys.argv[1]
MESHES = json.load(open(os.path.join(os.path.dirname(__file__), "dsn-meshes.json")))
CREAM = np.array([0xe8, 0xe6, 0xe0]) / 255  # edge colour
LAB = {"d6": [str(i) for i in range(1, 7)], "d8": [str(i) for i in range(1, 9)],
       "d10": [str(i) for i in range(1, 10)] + ["0"], "d12": [str(i) for i in range(1, 13)],
       "d20": [str(i) for i in range(1, 21)], "d100": ["10","20","30","40","50","60","70","80","90","00"]}
def atlas(die, mesh):
    n = len(LAB[die]); edge = 1 if mesh == "d10" else 2; total = n + edge
    per = math.ceil(math.sqrt(total)); ts = 2 ** math.ceil(math.log2(math.sqrt(total) * 256))
    A = np.ones((ts, ts, 3)) * CREAM
    for j, l in enumerate(LAB[die]):
        k = j + edge; col, row = k % per, k // per
        im = Image.open(f"{OUT}/faces/{die}/{l}.png").convert("RGBA")
        bg = Image.new("RGBA", im.size, tuple(int(c * 255) for c in CREAM) + (255,)); bg.alpha_composite(im)
        A[row*256:(row+1)*256, col*256:(col+1)*256] = np.array(bg.convert("RGB")) / 255
    return A, ts
def rot(ax, ay):
    cx, sx, cy, sy = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay)
    return np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]]) @ np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
def render(die, ax, ay, size=300):
    mesh = {"d100": "d10"}.get(die, die); m = MESHES[mesh]
    pos = np.array(m["pos"]).reshape(-1, 3); uv = np.array(m["uv"]).reshape(-1, 2)
    A, ts = atlas(die, mesh)
    P = pos @ rot(ax, ay).T; P /= np.abs(P).max(); P *= size * 0.45
    img = np.zeros((size, size, 3)) + 0.12; zbuf = np.full((size, size), -1e9)
    L = np.array([0.3, -0.5, 0.8]); L /= np.linalg.norm(L)
    for tri in m["tris"]:
        a, b, c = P[tri]; nrm = np.cross(b - a, c - a)
        if nrm[2] <= 0: continue
        nrm /= np.linalg.norm(nrm); shade = 0.45 + 0.55 * max(nrm @ L, 0)
        xs = [a[0], b[0], c[0]]; ys = [a[1], b[1], c[1]]
        x0, x1 = int(max(min(xs) + size/2, 0)), int(min(max(xs) + size/2, size - 1))
        y0, y1 = int(max(-max(ys) + size/2, 0)), int(min(-min(ys) + size/2, size - 1))
        if x1 < x0 or y1 < y0: continue
        gy, gx = np.mgrid[y0:y1+1, x0:x1+1]; X = gx - size/2 + .5; Y = -(gy - size/2 + .5)
        d = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
        if abs(d) < 1e-9: continue
        w0 = ((b[1]-c[1])*(X-c[0]) + (c[0]-b[0])*(Y-c[1])) / d
        w1 = ((c[1]-a[1])*(X-c[0]) + (a[0]-c[0])*(Y-c[1])) / d
        w2 = 1 - w0 - w1; inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        Z = w0*a[2] + w1*b[2] + w2*c[2]; upd = inside & (Z > zbuf[gy, gx])
        tuv = w0[..., None]*uv[tri[0]] + w1[..., None]*uv[tri[1]] + w2[..., None]*uv[tri[2]]
        tx = np.clip((tuv[..., 0] * ts).astype(int), 0, ts-1); ty = np.clip((tuv[..., 1] * ts).astype(int), 0, ts-1)
        col = A[ty, tx] * shade
        img[gy[upd], gx[upd]] = col[upd]; zbuf[gy[upd], gx[upd]] = Z[upd]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
dice = ["d6", "d8", "d10", "d100", "d12", "d20"]
sheet = Image.new("RGB", (300 * 6, 600), (30, 30, 30))
for i, die in enumerate(dice):
    sheet.paste(render(die, 0.5, 0.6), (i * 300, 0)); sheet.paste(render(die, -0.7, 2.4), (i * 300, 300))
sheet.save(sys.argv[2] if len(sys.argv) > 2 else "/tmp/vhs_render.png")
