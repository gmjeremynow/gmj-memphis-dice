"""Paint per-face images for GM Jeremy's Memphis Dice (80s Memphis design).

Uses the standard Dice So Nice! meshes (tools/dsn-meshes.json, extracted with
extract_dsn_meshes.py) to map each face pixel to a 3D point. Colour corner
blocks and the squiggle-confetti patches are placed in 3D so they flow across
edges; circles, triangles, zigzags and bars are drawn per face.
"""
import json, math, os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
MESHES = json.load(open(os.path.join(HERE, "dsn-meshes.json")))
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
T, SS = 256, 3
W = T * SS
WHITE, BLACK = (244, 242, 236), (17, 17, 17)
PINK, TEAL, YELLOW = (255, 51, 153), (24, 178, 178), (255, 216, 26)

LABELS = {
    "d6":   [str(i) for i in range(1, 7)],
    "d8":   [str(i) for i in range(1, 9)],
    "d10":  [str(i) for i in range(1, 10)] + ["0"],
    "d12":  [str(i) for i in range(1, 13)],
    "d20":  [str(i) for i in range(1, 21)],
    "d100": ["10", "20", "30", "40", "50", "60", "70", "80", "90", "00"],
}
MESH_OF = {"d100": "d10"}
DOTTED = {"d8", "d10", "d12", "d20"}

def rand_dir(rng):
    z = rng.uniform(-1, 1); a = rng.uniform(0, 2 * math.pi); r = math.sqrt(1 - z * z)
    return np.array([r * math.cos(a), r * math.sin(a), z])

def design(seed):
    rng = random.Random(seed)
    caps = [(rand_dir(rng), rng.uniform(0.80, 0.86), c) for c in (YELLOW, YELLOW, YELLOW, TEAL, PINK)]
    waves = [(rand_dir(rng) * rng.uniform(2.5, 5), rng.uniform(0, 6.3)) for _ in range(6)]
    return caps, waves

def paint_3d(P, d):
    caps, waves = d
    U = P / np.linalg.norm(P, axis=-1, keepdims=True)
    rgb = np.empty(U.shape[:-1] + (3,)); rgb[:] = WHITE
    for n, t, c in caps:                       # colour blocks over corners/edges
        rgb[(U @ n) > t] = c
    conf = sum(np.sin(U @ k + ph) for k, ph in waves) / len(waves)
    return rgb, conf > 0.25                    # confetti mask

def squiggles(mask, rng):
    """Black squiggle confetti, kept only inside the 3D mask."""
    layer = Image.new("L", (W, W), 0); d = ImageDraw.Draw(layer)
    for _ in range(650):
        x, y = rng.uniform(0, W), rng.uniform(0, W); a = rng.uniform(0, math.pi); L = rng.uniform(16, 34)
        pts = [(x + math.cos(a) * L * t + math.sin(t * 6) * 3 * math.sin(a), y + math.sin(a) * L * t - math.sin(t * 6) * 3 * math.cos(a)) for t in np.linspace(0, 1, 6)]
        d.line(pts, fill=255, width=7, joint="curve")
    return np.array(layer) > 0

def zigzag(dr, cx, cy, w, h):
    pts = [(cx - w / 2 + i * w / 8, cy + (h if i % 2 else -h)) for i in range(9)]
    dr.line([(x + h * 0.5, y + h * 0.6) for x, y in pts], fill=BLACK, width=int(h * 0.9), joint="curve")
    dr.line(pts, fill=YELLOW, width=int(h * 0.9), joint="curve")

def shapes(dr, cx, cy, r, rng):
    kinds = rng.sample(["circle", "striped", "triangle", "zigzag", "bar", "none"], 2)
    for kind in kinds:
        ox, oy = rng.uniform(-0.35, 0.35) * r, rng.uniform(0.25, 0.55) * r
        x, y = cx + ox, cy + oy
        if kind == "circle":
            s = r * rng.uniform(0.32, 0.42); dr.ellipse([x - s, y - s, x + s, y + s], fill=PINK)
        elif kind == "striped":
            s = r * rng.uniform(0.32, 0.42); dr.ellipse([x - s, y - s, x + s, y + s], fill=PINK)
            for i in range(5):
                yy = y + s * (0.1 + i * 0.18); dr.line([(x - s, yy), (x + s, yy)], fill=BLACK, width=max(2, int(s * 0.07)))
            dr.ellipse([x - s - 6, y - s - 6, x + s + 6, y + s + 6], outline=WHITE, width=0) if False else None
        elif kind == "triangle":
            s = r * rng.uniform(0.45, 0.6); a = rng.uniform(0, 2 * math.pi)
            dr.polygon([(x + s * math.cos(a + i * 2.1), y + s * 0.8 * math.sin(a + i * 2.1)) for i in range(3)], fill=TEAL)
        elif kind == "zigzag":
            zigzag(dr, x, y, r * 0.9, r * 0.08)
        elif kind == "bar":
            a = rng.uniform(-0.5, 0.5); L = r * 0.55; t = r * 0.09
            c, s_ = math.cos(a), math.sin(a)
            dr.polygon([(x - L * c - t * s_, y - L * s_ + t * c), (x + L * c - t * s_, y + L * s_ + t * c),
                        (x + L * c + t * s_, y + L * s_ - t * c), (x - L * c + t * s_, y - L * s_ - t * c)], fill=PINK)

def layout(n, mesh):
    edge = 1 if mesh == "d10" else 2
    total = n + edge; per = math.ceil(math.sqrt(total))
    ts = 2 ** math.ceil(math.log2(math.sqrt(total) * 256))
    return edge, per, 256 / ts

def build(die, seed):
    mesh = MESH_OF.get(die, die); m = MESHES[mesh]
    pos = np.array(m["pos"]).reshape(-1, 3); uv = np.array(m["uv"]).reshape(-1, 2)
    R = np.linalg.norm(pos, axis=1).max()
    labels = LABELS[die]; edge, per, tuv = layout(len(labels), mesh)
    d = design(seed); rng = random.Random(seed + 1)
    faces = {}
    for tri in m["tris"]:
        c = uv[tri].mean(0); col, row = int(c[0] // tuv), int(c[1] // tuv); k = row * per + col
        if k >= edge: faces.setdefault(k, set()).update(tri)
    os.makedirs(f"{OUT}/faces/{die}", exist_ok=True)
    for k, vids in sorted(faces.items()):
        vids = sorted(vids); col, row = k % per, k // per
        px = (uv[vids, 0] - col * tuv) / tuv * W; py = (uv[vids, 1] - row * tuv) / tuv * W
        M, *_ = np.linalg.lstsq(np.c_[px, py, np.ones(len(vids))], pos[vids], rcond=None)
        ys, xs = np.mgrid[0:W, 0:W] + 0.5
        P = (np.stack([xs, ys, np.ones_like(xs)], -1) @ M) / R
        rgb, conf = paint_3d(P, d)
        rgb[conf & squiggles(conf, rng)] = BLACK
        img = Image.fromarray(rgb.astype(np.uint8), "RGB"); dr = ImageDraw.Draw(img)
        cx, cy = float(px.mean()), float(py.mean())
        r = float(np.min(np.linalg.norm(np.c_[px, py] - [cx, cy], axis=1)))
        shapes(dr, cx, cy, r, rng)
        j = k - edge; label = labels[j]
        text = label + ("." if die in DOTTED and label in ("6", "9") else "")
        size = r * (0.9 if len(label) == 1 else 0.7) * (1.25 if mesh == "d10" else 1.0)
        ty = cy - r * 0.18
        # white halo keeps the numbers readable over shapes and confetti
        dr.text((cx, ty), text, font=ImageFont.truetype(FONT, int(size)), fill=BLACK, anchor="mm", stroke_width=max(3, int(size * 0.07)), stroke_fill=WHITE)
        img.resize((T, T), Image.LANCZOS).save(f"{OUT}/faces/{die}/{label}.png")
    return len(faces)

def d4_texture():
    g = np.linspace(-0.6, 0.6, W); X, Y = np.meshgrid(g, g)
    P = np.stack([X, Y, np.full_like(X, 0.8)], -1)
    rgb, conf = paint_3d(P, design(4040)); rgb[conf & squiggles(conf, random.Random(4))] = BLACK
    img = Image.fromarray(rgb.astype(np.uint8)); dr = ImageDraw.Draw(img)
    dr.ellipse([W * 0.55, W * 0.58, W * 0.8, W * 0.83], fill=PINK)
    dr.polygon([(W * 0.2, W * 0.75), (W * 0.45, W * 0.55), (W * 0.42, W * 0.85)], fill=TEAL)
    img.resize((512, 512), Image.LANCZOS).save(f"{OUT}/textures/d4-pattern.png")

for i, die in enumerate(LABELS):
    print(die, build(die, 1988 + i * 11), "faces")
d4_texture()
