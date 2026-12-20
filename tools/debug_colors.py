from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import numpy as np
import trimesh

scene = trimesh.load(sys.argv[1], process=False)
for node in list(scene.graph.nodes_geometry)[:14]:
    transform, name = scene.graph[node]
    g = scene.geometry[name]
    mat = g.visual.material
    tex = getattr(mat, "baseColorTexture", None)
    f = getattr(mat, "baseColorFactor", None)
    uv = getattr(g.visual, "uv", None)
    print(node, name, getattr(mat, "name", ""), "factor", None if f is None else (np.asarray(f), np.asarray(f).dtype), "tex", None if tex is None else (tex.mode, tex.size, np.asarray(tex).mean(axis=(0, 1)), np.asarray(tex).min(), np.asarray(tex).max()), "uv", None if uv is None else (len(uv), uv.min(axis=0), uv.max(axis=0)))
    try:
        vc = g.visual.to_color().vertex_colors
        print("  vertexcolor avg/min/max", vc.mean(axis=0), vc.min(axis=0), vc.max(axis=0))
    except Exception as e:
        print("  color conversion failed", type(e).__name__, e)
