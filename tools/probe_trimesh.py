from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import numpy as np
import trimesh


for filename in sys.argv[1:]:
    path = Path(filename)
    print("\n===", path.name, "===")
    try:
        scene = trimesh.load(path, process=False)
        print("loaded", type(scene).__name__, "geometries", len(getattr(scene, "geometry", {})))
        if isinstance(scene, trimesh.Trimesh):
            scene = trimesh.Scene(scene)
        bounds = scene.bounds
        print("bounds", np.round(bounds, 4).tolist(), "extents", np.round(np.diff(bounds, axis=0)[0], 4).tolist())
        for name, geom in list(scene.geometry.items())[:8]:
            print(
                " geom", name[:40], "V", len(geom.vertices), "F", len(geom.faces),
                "bounds", np.round(geom.bounds, 3).tolist(),
            )
            vis = geom.visual
            print("  visual", type(vis).__name__, "kind", getattr(vis, "kind", None))
            mat = getattr(vis, "material", None)
            if mat is not None:
                for attr in ("name", "baseColorFactor", "baseColorTexture", "alphaMode", "doubleSided"):
                    value = getattr(mat, attr, None)
                    if attr == "baseColorTexture" and value is not None:
                        print("   ", attr, type(value).__name__, getattr(value, "size", None), getattr(value, "mode", None))
                    else:
                        print("   ", attr, repr(value)[:180])
            uv = getattr(vis, "uv", None)
            if uv is not None:
                print("  uv", len(uv), "min", uv.min(axis=0), "max", uv.max(axis=0))
        for node in list(scene.graph.nodes_geometry)[:12]:
            print(" node", node)
    except Exception as exc:
        print("FAILED", type(exc).__name__, exc)
