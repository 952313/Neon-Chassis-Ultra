from __future__ import annotations

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import numpy as np
import trimesh


for filename in sys.argv[1:]:
    path = Path(filename)
    scene = trimesh.load(path, process=False)
    if isinstance(scene, trimesh.Trimesh):
        scene = trimesh.Scene(scene)
    print("\n===", path.name, "===")
    totals = Counter()
    for node in scene.graph.nodes_geometry:
        transform, geom_name = scene.graph[node]
        geom = scene.geometry[geom_name]
        totals["geometries"] += 1
        totals["vertices"] += len(geom.vertices)
        totals["faces"] += len(geom.faces)
        mat = getattr(geom.visual, "material", None)
        factor = getattr(mat, "baseColorFactor", None)
        tex = getattr(mat, "baseColorTexture", None)
        f = None if factor is None else tuple(int(x) for x in np.asarray(factor).ravel()[:4])
        t = None if tex is None else f"{tex.mode} {tex.size} bytes={len(tex.tobytes())}"
        if factor is not None and len(np.asarray(factor).ravel()) >= 4 and np.asarray(factor).ravel()[3] < 200:
            totals["semi_or_transparent_factor"] += 1
        if tex is not None and tex.mode in ("RGBA", "LA", "PA"):
            arr = np.asarray(tex.convert("RGBA"))
            totals["textures_with_alpha"] += 1
            totals["alpha_min"] = min(totals.get("alpha_min", 255), int(arr[..., 3].min())) if "alpha_min" in totals else int(arr[..., 3].min())
        print(f"{node[:42]:42} {geom_name[:26]:26} F={len(geom.faces):5} name={getattr(mat, 'name', '')!r:22} factor={f} tex={t}")
    print("TOTALS", dict(totals))
