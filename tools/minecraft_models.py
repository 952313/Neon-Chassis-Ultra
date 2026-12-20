"""Turn coloured voxel grids into vanilla Minecraft 1.20.1 JSON models."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from voxelize import VoxelModel


PALETTE_GRID = 16
PALETTE_CELL = 16
PALETTE_SIZE = PALETTE_GRID * PALETTE_CELL  # 256 x 256 RGBA


@dataclass
class GeneratedModel:
    model_json: dict
    palette_image: Image.Image
    palette_count: int
    element_count: int
    face_count: int


def _quantize(colors: np.ndarray, occupied: np.ndarray, max_colors: int) -> tuple[np.ndarray, np.ndarray]:
    pixels = np.ascontiguousarray(colors[occupied].astype(np.uint8))
    unique = np.unique(pixels, axis=0)
    if len(unique) <= max_colors:
        palette, inverse = np.unique(pixels, axis=0, return_inverse=True)
        indices = np.zeros(occupied.shape, dtype=np.uint16)
        indices[occupied] = inverse.astype(np.uint16)
        return indices, palette.astype(np.uint8)
    # Pillow's median cut is deterministic and keeps rare accent colours fairly
    # well by allocating leaves to populated colour-space boxes.
    strip = Image.fromarray(pixels.reshape(1, len(pixels), 3), "RGB")
    quant = strip.quantize(
        colors=max_colors,
        method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE,
    )
    raw = np.asarray(quant, dtype=np.uint8).reshape(-1)
    raw_palette = np.asarray(quant.getpalette(), dtype=np.uint8).reshape(-1, 3)
    used = np.unique(raw)
    palette = raw_palette[used]
    remap = np.zeros(len(raw_palette), dtype=np.uint16)
    remap[used] = np.arange(len(used), dtype=np.uint16)
    indices = np.zeros(occupied.shape, dtype=np.uint16)
    indices[occupied] = remap[raw]
    return indices, palette


def _palette_image(palette: np.ndarray) -> Image.Image:
    if len(palette) > 256:
        raise ValueError("Vanilla model palette exceeds 256 slots")
    rgba = np.zeros((PALETTE_SIZE, PALETTE_SIZE, 4), dtype=np.uint8)
    for index, rgb in enumerate(palette):
        sx = (index % PALETTE_GRID) * PALETTE_CELL
        sy = (index // PALETTE_GRID) * PALETTE_CELL
        rgba[sy : sy + PALETTE_CELL, sx : sx + PALETTE_CELL, :3] = rgb
        rgba[sy : sy + PALETTE_CELL, sx : sx + PALETTE_CELL, 3] = 255
    return Image.fromarray(rgba, "RGBA")


def _greedy(mask: np.ndarray, ids: np.ndarray):
    height, width = mask.shape
    used = np.zeros((height, width), dtype=bool)
    for row in range(height):
        for col in range(width):
            if not mask[row, col] or used[row, col]:
                continue
            colour = ids[row, col]
            end_col = col + 1
            while (
                end_col < width
                and mask[row, end_col]
                and not used[row, end_col]
                and ids[row, end_col] == colour
            ):
                end_col += 1
            end_row = row + 1
            while end_row < height:
                if not (
                    mask[end_row, col:end_col].all()
                    and not used[end_row, col:end_col].any()
                    and (ids[end_row, col:end_col] == colour).all()
                ):
                    break
                end_row += 1
            used[row:end_row, col:end_col] = True
            yield row, col, end_row, end_col, int(colour)


def build_model(
    voxels: VoxelModel,
    texture_id: str,
    *,
    max_colors: int = 160,
    footprint: float = 15.0,
    origin_y: float = 0.0,
    cell_override: float | None = None,
    offset_x_override: float | None = None,
    offset_z_override: float | None = None,
    extra_display: dict | None = None,
    pre_quantized: tuple[np.ndarray, np.ndarray] | None = None,
) -> GeneratedModel:
    """Build a face-only greedy mesh.

    `footprint` is the total side of the largest voxel axis in model units.
    The cell/offset overrides let the two-block desk share one voxel grid while
    each half model uses local coordinates inside its own 0..16 block.
    """

    occupied = voxels.occupied
    nx, ny, nz = occupied.shape
    cell = cell_override if cell_override is not None else float(footprint) / max(nx, ny, nz)
    offset_x = offset_x_override if offset_x_override is not None else (16.0 - nx * cell) / 2.0
    offset_z = offset_z_override if offset_z_override is not None else (16.0 - nz * cell) / 2.0
    if pre_quantized is None:
        indices, palette = _quantize(voxels.colors, occupied, max_colors)
    else:
        indices, palette = pre_quantized
        if indices.shape != occupied.shape or not occupied.dtype == bool:
            raise ValueError("Pre-quantised indices do not match the voxel grid")
    image = _palette_image(palette)
    eps = 0.004
    elements: list[dict] = []
    total_faces = 0

    def uv_for(colour: int) -> list[float]:
        sx = (colour % PALETTE_GRID) * PALETTE_CELL
        sy = (colour // PALETTE_GRID) * PALETTE_CELL
        # Sample an inner 8x8 patch of a solid 16x16 block so all normal
        # mip levels stay inside one colour and cannot bleed into a neighbour.
        return [
            round((sx + 4) / PALETTE_SIZE * 16.0, 5),
            round((sy + 4) / PALETTE_SIZE * 16.0, 5),
            round((sx + 12) / PALETTE_SIZE * 16.0, 5),
            round((sy + 12) / PALETTE_SIZE * 16.0, 5),
        ]

    def coord(axis: int, index: int) -> float:
        if axis == 0:
            return offset_x + index * cell
        if axis == 1:
            return origin_y + index * cell
        return offset_z + index * cell

    def emit(box_from: list[float], box_to: list[float], face: str, colour: int) -> None:
        nonlocal total_faces
        elements.append(
            {
                "from": [round(v, 5) for v in box_from],
                "to": [round(v, 5) for v in box_to],
                "faces": {face: {"uv": uv_for(colour), "texture": "#all"}},
            }
        )
        total_faces += 1

    for axis in range(3):
        for positive in (False, True):
            neighbour = np.zeros_like(occupied)
            if axis == 0:
                if positive:
                    neighbour[:-1, :, :] = occupied[1:, :, :]
                else:
                    neighbour[1:, :, :] = occupied[:-1, :, :]
            elif axis == 1:
                if positive:
                    neighbour[:, :-1, :] = occupied[:, 1:, :]
                else:
                    neighbour[:, 1:, :] = occupied[:, :-1, :]
            else:
                if positive:
                    neighbour[:, :, :-1] = occupied[:, :, 1:]
                else:
                    neighbour[:, :, 1:] = occupied[:, :, :-1]
            surface = occupied & ~neighbour
            for k in range((nx, ny, nz)[axis]):
                if axis == 0:
                    mask, ids = surface[k, :, :], indices[k, :, :]
                elif axis == 1:
                    mask, ids = surface[:, k, :], indices[:, k, :]
                else:
                    mask, ids = surface[:, :, k], indices[:, :, k]
                if not mask.any():
                    continue
                for r0, c0, r1, c1, colour in _greedy(mask, ids):
                    if axis == 0:
                        y0, z0, y1, z1 = coord(1, r0), coord(2, c0), coord(1, r1), coord(2, c1)
                        plane = coord(0, k + (1 if positive else 0))
                        if positive:
                            emit([plane - eps, y0, z0], [plane, y1, z1], "east", colour)
                        else:
                            emit([plane, y0, z0], [plane + eps, y1, z1], "west", colour)
                    elif axis == 1:
                        x0, z0, x1, z1 = coord(0, r0), coord(2, c0), coord(0, r1), coord(2, c1)
                        plane = coord(1, k + (1 if positive else 0))
                        if positive:
                            emit([x0, plane - eps, z0], [x1, plane, z1], "up", colour)
                        else:
                            emit([x0, plane, z0], [x1, plane + eps, z1], "down", colour)
                    else:
                        x0, y0, x1, y1 = coord(0, r0), coord(1, c0), coord(0, r1), coord(1, c1)
                        plane = coord(2, k + (1 if positive else 0))
                        if positive:
                            emit([x0, y0, plane - eps], [x1, y1, plane], "south", colour)
                        else:
                            emit([x0, y0, plane], [x1, y1, plane + eps], "north", colour)

    model = {
        "parent": "minecraft:block/block",
        "textures": {"all": texture_id, "particle": texture_id},
        "elements": elements,
    }
    if extra_display:
        model["display"] = extra_display
    return GeneratedModel(model, image, len(palette), len(elements), total_faces)


def write_model(generated: GeneratedModel, json_path: Path, texture_path: Path) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    texture_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(generated.model_json, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )
    generated.palette_image.save(texture_path, optimize=True)


def subset(voxels: VoxelModel, x0: int, x1: int) -> VoxelModel:
    return VoxelModel(
        colors=voxels.colors[x0:x1].copy(),
        occupied=voxels.occupied[x0:x1].copy(),
        source=voxels.source,
        resolution=voxels.resolution,
        extents_m=voxels.extents_m,
    )
