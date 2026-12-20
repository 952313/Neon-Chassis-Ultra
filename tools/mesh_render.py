"""Software-render textured glTF/GLB assets into transparent isometric PNGs.

Uses trimesh only for glTF import. Rasterisation, z-buffering, sampling and
lighting are local so the model-source pixels can also be recoloured per item.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import numpy as np
from PIL import Image
import trimesh


Recolor = Callable[[np.ndarray], np.ndarray]


@dataclass
class RenderSettings:
    size: int = 128
    supersample: int = 3
    azimuth: float = 28.0
    elevation: float = 24.0
    ambient: float = 0.76
    diffuse: float = 0.24
    gamma: float = 0.9
    margin: float = 0.055


@dataclass
class _Part:
    vertices: np.ndarray
    faces: np.ndarray
    uv: np.ndarray | None
    texture: np.ndarray | None
    factor: np.ndarray


def _basis(azimuth: float, elevation: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    az = np.radians(azimuth)
    el = np.radians(elevation)
    cam_dir = np.array([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)])
    forward = -cam_dir
    world_up = np.array([0.0, 1.0, 0.0])
    right = np.cross(forward, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    return cam_dir, right, up


def _load_parts(path: Path) -> list[_Part]:
    scene = trimesh.load(path, process=False)
    if isinstance(scene, trimesh.Trimesh):
        scene = trimesh.Scene(scene)
    parts: list[_Part] = []
    for node in scene.graph.nodes_geometry:
        transform, name = scene.graph[node]
        geom = scene.geometry[name]
        local = np.asarray(geom.vertices, dtype=np.float64)
        world = local @ transform[:3, :3].T + transform[:3, 3]
        if not np.isfinite(world).all():
            continue
        visual = geom.visual
        material = getattr(visual, "material", None)
        factor = getattr(material, "baseColorFactor", None)
        if factor is None:
            factor = np.array([1.0, 1.0, 1.0, 1.0], dtype=np.float64)
        else:
            factor = np.asarray(factor, dtype=np.float64).ravel()
            if factor.max() > 1.0001:
                factor = factor / 255.0
            if len(factor) == 3:
                factor = np.r_[factor, 1.0]
        # Translucent glass is omitted from the inventory render, letting the
        # opaque interior of cases remain visible instead of becoming a blob.
        if factor[3] < 0.5:
            continue
        texture = None
        uv = getattr(visual, "uv", None)
        base_texture = getattr(material, "baseColorTexture", None)
        if base_texture is not None and uv is not None:
            texture = np.asarray(base_texture.convert("RGBA"), dtype=np.uint8)
            uv = np.asarray(uv, dtype=np.float64)
            if len(uv) != len(local):
                texture = None
        parts.append(
            _Part(
                vertices=world,
                faces=np.asarray(geom.faces, dtype=np.int32),
                uv=uv if texture is not None else None,
                texture=texture,
                factor=factor[:4],
            )
        )
    return parts


def render_icon(
    path: Path,
    settings: RenderSettings,
    recolor: Recolor | None = None,
) -> Image.Image:
    parts = _load_parts(path)
    if not parts:
        raise ValueError(f"No renderable geometry in {path}")
    cam_dir, right, up = _basis(settings.azimuth, settings.elevation)
    forward = -cam_dir
    all_vertices = np.concatenate([p.vertices for p in parts], axis=0)
    sx = all_vertices @ right
    sy = all_vertices @ up
    width = height = settings.size * settings.supersample
    usable = width * (1.0 - 2.0 * settings.margin)
    scale = min(usable / max(float(np.ptp(sx)), 1e-9), usable / max(float(np.ptp(sy)), 1e-9))
    cx = width * 0.5 - (sx.min() + sx.max()) * 0.5 * scale
    cy = height * 0.5 + (sy.min() + sy.max()) * 0.5 * scale
    light = cam_dir + up * 0.55 - right * 0.35
    light /= np.linalg.norm(light)
    colors = np.zeros((height, width, 3), dtype=np.float32)
    zbuffer = np.full((height, width), np.inf, dtype=np.float32)

    for part in parts:
        vertices = part.vertices
        px_all = cx + (vertices @ right) * scale
        py_all = cy - (vertices @ up) * scale
        pz_all = vertices @ forward
        tri_idx = part.faces
        v0, v1, v2 = vertices[tri_idx[:, 0]], vertices[tri_idx[:, 1]], vertices[tri_idx[:, 2]]
        face_normals = np.cross(v1 - v0, v2 - v0)
        lengths = np.linalg.norm(face_normals, axis=1)
        valid = lengths > 1e-16
        face_normals[valid] /= lengths[valid, None]
        facing = face_normals @ cam_dir
        face_normals[facing < 0] *= -1
        lambert = np.clip(face_normals @ light, 0.0, 1.0)
        shading = np.clip(settings.ambient + settings.diffuse * lambert, 0.0, 1.2)
        sx_tri = px_all[tri_idx]
        sy_tri = py_all[tri_idx]
        pz_tri = pz_all[tri_idx]
        texture = part.texture
        uv_tri = part.uv[tri_idx] if part.uv is not None else None
        factor = part.factor[:3]
        factor_alpha = part.factor[3]
        for i in np.nonzero(valid)[0]:
            x = sx_tri[i]
            y = sy_tri[i]
            ix0 = max(0, int(np.floor(x.min())))
            ix1 = min(width - 1, int(np.ceil(x.max())))
            iy0 = max(0, int(np.floor(y.min())))
            iy1 = min(height - 1, int(np.ceil(y.max())))
            if ix0 > ix1 or iy0 > iy1:
                continue
            denom = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(denom) < 1e-10:
                continue
            xx = np.arange(ix0, ix1 + 1, dtype=np.float32) + 0.5
            yy = np.arange(iy0, iy1 + 1, dtype=np.float32) + 0.5
            gx, gy = np.meshgrid(xx, yy)
            w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / denom
            w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / denom
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
            if not inside.any():
                continue
            depth = w0 * pz_tri[i, 0] + w1 * pz_tri[i, 1] + w2 * pz_tri[i, 2]
            region_z = zbuffer[iy0 : iy1 + 1, ix0 : ix1 + 1]
            front = inside & (depth < region_z)
            if not front.any():
                continue
            shade = float(shading[i])
            if texture is not None and uv_tri is not None:
                uv = uv_tri[i]
                u = w0 * uv[0, 0] + w1 * uv[1, 0] + w2 * uv[2, 0]
                v = w0 * uv[0, 1] + w1 * uv[1, 1] + w2 * uv[2, 1]
                th, tw = texture.shape[:2]
                tx = np.floor(np.mod(u, 1.0) * tw).astype(np.int32)
                # trimesh keeps glTF UVs in its bottom-left convention.
                ty = np.floor(np.mod(1.0 - v, 1.0) * th).astype(np.int32)
                np.clip(tx, 0, tw - 1, out=tx)
                np.clip(ty, 0, th - 1, out=ty)
                rgba = texture[ty, tx].astype(np.float32)
                alpha_ok = (rgba[..., 3] >= 96.0) & (factor_alpha >= 0.5)
                front &= alpha_ok
                if not front.any():
                    continue
                sampled = rgba[..., :3]
            else:
                if factor_alpha < 0.5:
                    continue
                sampled = np.full((gx.shape[0], gx.shape[1], 3), 255.0, dtype=np.float32)
            base_rgb = sampled * factor
            if recolor is not None:
                base_rgb = recolor(np.clip(base_rgb / 255.0, 0.0, 1.0)) * 255.0
            rgb = base_rgb * shade
            if settings.gamma != 1.0:
                rgb = 255.0 * np.power(np.clip(rgb / 255.0, 0.0, 1.0), settings.gamma)
            region_c = colors[iy0 : iy1 + 1, ix0 : ix1 + 1]
            region_c[front] = np.clip(rgb[front], 0.0, 255.0)
            region_z[front] = depth[front]

    mask = np.isfinite(zbuffer)
    rgba_out = np.zeros((height, width, 4), dtype=np.uint8)
    rgba_out[..., :3] = np.clip(colors, 0.0, 255.0).astype(np.uint8)
    rgba_out[..., 3] = np.where(mask, 255, 0).astype(np.uint8)
    image = Image.fromarray(rgba_out, "RGBA")
    if settings.supersample > 1:
        # Pillow resamples RGBA in premultiplied-alpha space.
        image = image.resize((settings.size, settings.size), Image.Resampling.LANCZOS)
    return image


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", type=int, default=128)
    parser.add_argument("--azimuth", type=float, default=28.0)
    parser.add_argument("--elevation", type=float, default=24.0)
    parser.add_argument("--ambient", type=float, default=0.76)
    parser.add_argument("--diffuse", type=float, default=0.24)
    parser.add_argument("--gamma", type=float, default=0.9)
    args = parser.parse_args()
    icon = render_icon(
        args.source,
        RenderSettings(
            size=args.size,
            azimuth=args.azimuth,
            elevation=args.elevation,
            ambient=args.ambient,
            diffuse=args.diffuse,
            gamma=args.gamma,
        ),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    icon.save(args.output)
    print(f"{args.output}: {icon.size} bbox={icon.getbbox()}")


if __name__ == "__main__":
    main()
