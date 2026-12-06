# Usage: python3 extract_dsn_meshes.py <dice-so-nice engine DiceModels.js> tools/dsn-meshes.json
# Reads the mesh data as text; nothing from Dice So Nice! is executed.
"""Read the standard Dice So Nice! mesh data (text only, no code executed) and
save, per die: triangle 3D positions and UVs, and the atlas layout."""
import json, re, sys, math
t = open(sys.argv[1]).read()
def arr(block, key):
    k = block.index(f'"{key}"'); a = block.index('"array"', k); s = block.index('[', a); e = block.index(']', s)
    return json.loads(t_block[s:e+1]) if False else json.loads(block[s:e+1])
out = {}
for n in ["d4", "d6", "d8", "d10", "d12", "d20"]:
    i = t.index(f'"{n}": {{\n    "metadata"')
    j = t.find('"metadata"', i + 20); block = t[i: j if j > 0 else len(t)]
    pos = arr(block, "position"); uv = arr(block, "uv")
    idx = arr(block, "index") if '"index"' in block[:block.index('"attributes"')+200000] and '"index": {' in block else None
    nv = len(pos)//3
    tris = [list(range(k, k+3)) for k in range(0, nv, 3)] if idx is None else [idx[k:k+3] for k in range(0, len(idx), 3)]
    out[n] = {"pos": pos, "uv": uv, "tris": tris}
    us = sorted(set(round(x, 3) for x in uv[0::2])); vs = sorted(set(round(x, 3) for x in uv[1::2]))
    print(n, "verts", nv, "tris", len(tris), "indexed", idx is not None, "u range", us[0], us[-1], "v range", vs[0], vs[-1])
json.dump(out, open(sys.argv[2], "w"))
