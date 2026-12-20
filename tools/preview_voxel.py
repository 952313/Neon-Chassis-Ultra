"""Paint an isometric preview of a coloured voxel grid (for asset QA)."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh_render import _basis
from voxelize import voxelize


def preview(voxels, output: Path, size: int = 384, az: float = 30.0, el: float = 24.0) -> None:
    occ = voxels.occupied
    nx, ny, nz = occ.shape
    cam_dir, right, up = _basis(az, el)
    forward = -cam_dir
    # Six faces, represented by unit offsets. Only faces looking towards the
    # camera are painted.
    face_defs = [
        ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], 0.82),
        ((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], 0.62),
        ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], 1.0),
        ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], 0.46),
        ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], 0.73),
        ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], 0.54),
    ]
    visible_faces = []
    for normal, corners, shade in face_defs:
        if np.dot(normal, cam_dir) > 0.001:
            visible_faces.append((normal, np.asarray(corners, dtype=float), shade))
    # Project all cell corners to find a common fit.
    grid_corners = np.array([[x, y, z] for x in (0, nx) for y in (0, ny) for z in (0, nz)], dtype=float)
    sx = grid_corners @ right
    sy = grid_corners @ up
    margin = 20
    scale = min((size - 2 * margin) / np.ptp(sx), (size - 2 * margin) / np.ptp(sy))
    cx = size / 2 - (sx.min() + sx.max()) / 2 * scale
    cy = size / 2 + (sy.min() + sy.max()) / 2 * scale
    img = Image.new("RGBA", (size, size), "#2b2e35")
    draw = ImageDraw.Draw(img)
    coords = np.argwhere(occ)
    depths = coords @ forward
    order = np.argsort(-depths)
    for flat in order:
        x, y, z = (int(v) for v in coords[flat])
        rgb = voxels.colors[x, y, z].astype(float)
        for normal, corners, shade in visible_faces:
            dx, dy, dz = normal
            if occ[x + dx, y + dy, z + dz] if (0 <= x + dx < nx and 0 <= y + dy < ny and 0 <= z + dz < nz) else False:
                continue
            points = np.asarray(corners) + np.array([x, y, z])
            screen_x = cx + (points @ right) * scale
            screen_y = cy - (points @ up) * scale
            polygon = [(float(a), float(b)) for a, b in zip(screen_x, screen_y)]
            color = tuple(int(v) for v in np.clip(rgb * shade, 0, 255))
            draw.polygon(polygon, fill=color + (255,))
    output.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--resolution", type=int, default=28)
    parser.add_argument("--size", type=int, default=384)
    parser.add_argument("--azimuth", type=float, default=30.0)
    parser.add_argument("--elevation", type=float, default=24.0)
    args = parser.parse_args()
    voxels = voxelize(args.source, args.resolution)
    preview(voxels, args.output, args.size, args.azimuth, args.elevation)


if __name__ == "__main__":
    main()
