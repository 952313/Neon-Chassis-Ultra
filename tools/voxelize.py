"""Convert real glTF/GLB meshes into small coloured voxel grids for Minecraft."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
import time
from typing import Callable

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh_render import _load_parts


Recolor = Callable[[np.ndarray], np.ndarray]


@dataclass
class VoxelModel:
    colors: np.ndarray  # uint8 (nx, ny, nz, 3)
    occupied: np.ndarray  # bool (nx, ny, nz)
    source: str
    resolution: int
    extents_m: tuple[float, float, float] = (0.0, 0.0, 0.0)

    @property
    def shape(self) -> tuple[int, int, int]:
        return self.occupied.shape


def voxelize(
    path: Path,
    resolution: int = 28,
    surface_radius: float = 0.72,
    recolor: Recolor | None = None,
    rotate_y_degrees: float = 0.0,
) -> VoxelModel:
    """Conservatively rasterise triangle surfaces into a voxel shell.

    Every voxel centre within `surface_radius` of a triangle is eligible. This
    seals thin chair legs, lamp poles and fan blades that point-sampling misses;
    the closest triangle supplies the colour. Radii below ~0.5*dt would produce
    holes, 0.72 voxels also seals the diagonal joins at this voxel size.
    """
    started = time.monotonic()
    parts = _load_parts(path)
    if not parts:
        raise ValueError(f"No geometry in {path}")
    if rotate_y_degrees:
        angle = np.radians(rotate_y_degrees)
        c, s = np.cos(angle), np.sin(angle)
        rot = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])
        for part in parts:
            part.vertices = part.vertices @ rot.T
    vertices = np.concatenate([p.vertices for p in parts], axis=0)
    lo = vertices.min(axis=0)
    hi = vertices.max(axis=0)
    extents = np.maximum(hi - lo, 1e-8)
    dims_f = extents / extents.max() * resolution
    dims = np.maximum(1, np.rint(dims_f).astype(int))
    nx, ny, nz = (int(v) for v in dims)
    flat_size = nx * ny * nz
    best = np.full(flat_size, np.inf, dtype=np.float32)
    colors = np.zeros((flat_size, 3), dtype=np.float32)
    total_candidates = 0
    total_tris = 0

    for part in parts:
        pvox = (part.vertices - lo) / extents * dims
        faces = part.faces
        texture = part.texture
        uv = part.uv
        factor = part.factor[:3]
        for tri in faces:
            p0, p1, p2 = pvox[tri[0]], pvox[tri[1]], pvox[tri[2]]
            area2 = np.linalg.norm(np.cross(p1 - p0, p2 - p0))
            if not np.isfinite(area2) or area2 < 1e-14:
                continue
            total_tris += 1
            tri_lo, tri_hi = np.minimum(np.minimum(p0, p1), p2), np.maximum(np.maximum(p0, p1), p2)
            box_lo = np.maximum(0, np.floor(tri_lo - surface_radius).astype(np.int32))
            box_hi = np.minimum(np.array([nx, ny, nz]) - 1, np.ceil(tri_hi + surface_radius).astype(np.int32))
            if np.any(box_lo > box_hi):
                continue
            ranges = [np.arange(box_lo[a], box_hi[a] + 1, dtype=np.float32) + 0.5 for a in range(3)]
            grid_x, grid_y, grid_z = np.meshgrid(*ranges, indexing="ij")
            points = np.stack([grid_x.ravel(), grid_y.ravel(), grid_z.ravel()], axis=1).astype(np.float64)
            # Exact point/triangle closest point (Ericson, Real-Time Collision Detection).
            ab, ac = p1 - p0, p2 - p0
            d1 = (points - p0) @ ab
            d2 = (points - p0) @ ac
            d3 = (points - p1) @ ab
            d4 = (points - p1) @ ac
            d5 = (points - p2) @ ab
            d6 = (points - p2) @ ac
            vc = d1 * d4 - d3 * d2
            vb = d5 * d2 - d1 * d6
            va = d3 * d6 - d5 * d4
            v = np.zeros(len(points), dtype=np.float64)
            w = np.zeros(len(points), dtype=np.float64)
            assigned = (d1 <= 0.0) & (d2 <= 0.0)  # vertex A; v=w=0 already
            mask = ~assigned & (d3 >= 0.0) & (d4 <= d3)  # vertex B
            v[mask], w[mask] = 1.0, 0.0
            assigned |= mask
            mask = ~assigned & (vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0)  # edge AB
            denom_edge = d1 - d3
            vv = np.divide(d1, denom_edge, out=np.zeros_like(d1), where=np.abs(denom_edge) > 1e-20)
            v[mask], w[mask] = vv[mask], 0.0
            assigned |= mask
            mask = ~assigned & (d6 >= 0.0) & (d5 <= d6)  # vertex C
            v[mask], w[mask] = 0.0, 1.0
            assigned |= mask
            mask = ~assigned & (vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0)  # edge AC
            denom_edge = d2 - d6
            ww = np.divide(d2, denom_edge, out=np.zeros_like(d2), where=np.abs(denom_edge) > 1e-20)
            v[mask], w[mask] = 0.0, ww[mask]
            assigned |= mask
            mask = ~assigned & (va <= 0.0) & ((d4 - d3) >= 0.0) & ((d5 - d6) >= 0.0)  # edge BC
            denom_edge = (d4 - d3) + (d5 - d6)
            ww = np.divide(d4 - d3, denom_edge, out=np.zeros_like(d3), where=np.abs(denom_edge) > 1e-20)
            v[mask], w[mask] = 1.0 - ww[mask], ww[mask]
            assigned |= mask
            mask = ~assigned
            denom_all = va + vb + vc
            interior_ok = np.abs(denom_all) > 1e-20
            vv = np.divide(vb, denom_all, out=np.zeros_like(vb), where=interior_ok)
            ww = np.divide(vc, denom_all, out=np.zeros_like(vc), where=interior_ok)
            v[mask], w[mask] = vv[mask], ww[mask]
            cp = points - (p0 + v[:, None] * ab + w[:, None] * ac)
            dist2 = np.einsum("ij,ij->i", cp, cp).astype(np.float32)
            close = dist2 <= surface_radius * surface_radius
            if not close.any():
                continue
            points = points[close]
            v = v[close]
            w = w[close]
            dist2 = dist2[close]
            wa = (1.0 - v - w).astype(np.float32)
            wb, wc = v.astype(np.float32), w.astype(np.float32)
            idx = np.floor(points).astype(np.int32)
            np.clip(idx[:, 0], 0, nx - 1, out=idx[:, 0])
            np.clip(idx[:, 1], 0, ny - 1, out=idx[:, 1])
            np.clip(idx[:, 2], 0, nz - 1, out=idx[:, 2])
            flat = (idx[:, 0] * ny + idx[:, 1]) * nz + idx[:, 2]
            if texture is not None and uv is not None:
                t0, t1, t2 = uv[tri[0]], uv[tri[1]], uv[tri[2]]
                u = wa * t0[0] + wb * t1[0] + wc * t2[0]
                v = wa * t0[1] + wb * t1[1] + wc * t2[1]
                th, tw = texture.shape[:2]
                tx = np.floor(np.mod(u, 1.0) * tw).astype(np.int32)
                ty = np.floor(np.mod(1.0 - v, 1.0) * th).astype(np.int32)
                np.clip(tx, 0, tw - 1, out=tx)
                np.clip(ty, 0, th - 1, out=ty)
                rgba_all = texture[ty, tx].astype(np.float32)
                valid = rgba_all[:, 3] >= 110.0
                if not valid.any():
                    continue
                flat = flat[valid]
                dist2 = dist2[valid]
                rgb = rgba_all[valid, :3] * factor
            else:
                rgb = np.broadcast_to(factor * 255.0, (len(flat), 3)).astype(np.float32).copy()
            if recolor is not None:
                rgb = recolor(np.clip(rgb / 255.0, 0.0, 1.0)) * 255.0
            np.clip(rgb, 0.0, 255.0, out=rgb)
            total_candidates += len(flat)
            # np.minimum.at does not carry the associated colour, so process the
            # candidates for each touched voxel in sorted order.
            order = np.lexsort((dist2, flat))
            sorted_flat = flat[order]
            first = np.r_[True, sorted_flat[1:] != sorted_flat[:-1]]
            pick = order[first]
            target = flat[pick]
            replace = dist2[pick] < best[target]
            if replace.any():
                target = target[replace]
                pick = pick[replace]
                best[target] = dist2[pick]
                colors[target] = rgb[pick]

    occupied = np.isfinite(best).reshape(nx, ny, nz)
    out_colors = np.clip(colors.reshape(nx, ny, nz, 3), 0, 255).astype(np.uint8)
    print(
        f"VOXEL {path.name}: grid={nx}x{ny}x{nz} occupied={int(occupied.sum())} "
        f"tris={total_tris} candidates={total_candidates} time={time.monotonic()-started:.2f}s",
        flush=True,
    )
    return VoxelModel(out_colors, occupied, path.name, resolution, tuple(float(v) for v in extents))


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--resolution", type=int, default=28)
    parser.add_argument("--debug-npz", type=Path)
    args = parser.parse_args()
    vox = voxelize(args.source, args.resolution)
    if args.debug_npz:
        np.savez_compressed(args.debug_npz, colors=vox.colors, occupied=vox.occupied, source=vox.source, resolution=vox.resolution)


if __name__ == "__main__":
    main()
