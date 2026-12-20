"""Generate original Neon Chassis TF/microSD card icons and 3D hand-held models.

All artwork here is original procedural art under the project's MIT license.
Capacities are distinct items with a shared microSD silhouette, tier-colour
label and a readable capacity marking on the 128px inventory texture.

Run `tools/generate_tf_assets.py`, then `tools/normalize_item_models.py` if the
hand models need centring/scaling to the common 16-unit hardware standard.
"""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from minecraft_models import build_model, write_model  # noqa: E402
from voxelize import VoxelModel  # noqa: E402

ASSETS = ROOT / "src/main/resources/assets/neonchassis"
TEXTURES = ASSETS / "textures/item"
MODELS = ASSETS / "models/item"

# capacity GB -> (label colour, label highlight for icon)
CAPACITIES: dict[int, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    8: ((40, 137, 204), (104, 187, 238)),
    16: ((34, 164, 151), (92, 222, 204)),
    32: ((68, 170, 92), (144, 223, 155)),
    64: ((214, 161, 47), (250, 210, 113)),
    128: ((231, 111, 43), (255, 166, 92)),
    256: ((205, 65, 82), (245, 126, 140)),
    512: ((181, 79, 175), (235, 143, 225)),
    1024: ((111, 91, 221), (174, 160, 250)),
    2048: ((44, 58, 78), (76, 226, 218)),
}

BODY_DARK = (27, 30, 40)
BODY_MID = (43, 47, 62)
BODY_EDGE = (67, 73, 91)
GOLD = (243, 190, 72)
GOLD_SHADOW = (180, 128, 40)


def make_icon(capacity: int, color: tuple[int, int, int], highlight: tuple[int, int, int]) -> Image.Image:
    """Original near-frontal microSD illustration filling most of a 128px icon."""
    ss = 4
    size = 128
    canvas = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    def pxy(x: float, y: float) -> tuple[int, int]:
        return (int(round(x * ss)), int(round(y * ss)))

    def poly(points: list[tuple[float, float]], color: tuple[int, int, int], outline: tuple[int, int, int] | None = None) -> None:
        d.polygon([pxy(x, y) for x, y in points], fill=color + (255,))
        if outline is not None:
            d.line([pxy(x, y) for x, y in points + [points[0]]], fill=outline + (255,), width=int(1.3 * ss), joint="curve")

    # Soft dark drop shadow (kept inside the transparent canvas).
    d.rounded_rectangle((20 * ss, 10 * ss, 116 * ss, 125 * ss), radius=13 * ss, fill=(0, 0, 0, 42))

    # microSD body with one clipped/notched corner and a side lock notch.
    outline = [(25, 6), (87, 6), (111, 27), (111, 111), (107, 121), (24, 121), (17, 114), (17, 89),
               (21, 85), (17, 81), (17, 15)]
    poly(outline, BODY_DARK)
    # Inner bevel / coloured edge ring.
    inner = [(27, 10), (85, 10), (107, 29), (107, 110), (104, 117), (27, 117), (21, 111), (21, 87),
             (26, 82), (21, 77), (21, 18)]
    poly(inner, BODY_MID, BODY_EDGE)

    # Capacity colour label occupying the upper ~two thirds.
    label = [(29, 15), (82, 15), (101, 31), (101, 88), (28, 88), (27, 19)]
    poly(label, color)
    # Subtle diagonal highlight stripe so the label reads as glossy plastic.
    d.polygon([pxy(36, 15), pxy(55, 15), pxy(32, 88), pxy(28, 88), pxy(28, 32)], fill=highlight + (110,))
    # Dark printed band behind the capacity lettering improves contrast.
    d.rounded_rectangle((28 * ss, 44 * ss, 100 * ss, 77 * ss), radius=4 * ss, fill=(18, 22, 30, 135))

    text = f"{capacity}GB"
    font = None
    font_path_found = None
    for font_path in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"):
        if Path(font_path).is_file():
            font_path_found = font_path
            break
    if font_path_found is not None:
        for point_size in range(27, 15, -1):
            font = ImageFont.truetype(font_path_found, point_size * ss)
            candidate = d.textbbox((0, 0), text, font=font)
            if candidate[2] - candidate[0] <= 66 * ss:
                break
    else:
        try:
            font = ImageFont.load_default(size=23 * ss)
        except TypeError:
            font = ImageFont.load_default()
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = int(((28 + 100) / 2) * ss - tw / 2 - bbox[0])
    ty = int(60.5 * ss - th / 2 - bbox[1])
    d.text((tx, ty), text, font=font, fill=(250, 252, 255, 255))
    # Tiny family marking and a highlight dot in the label corner.
    d.ellipse(pxy(34, 22) + pxy(42, 28), fill=highlight + (255,))
    d.rounded_rectangle((82 * ss, 22 * ss, 94 * ss, 25 * ss), radius=1 * ss, fill=highlight + (235,))

    # Row of gold contact fingers at the bottom (front-facing microSD edge).
    for x in (29, 40, 51, 62, 73, 84, 93):
        width = 6 if x != 93 else 4
        d.rounded_rectangle((x * ss, 96 * ss, (x + width) * ss, 115 * ss), radius=1 * ss, fill=GOLD + (255,))
        d.line([pxy(x + 1, 99), pxy(x + 1, 112)], fill=(255, 222, 131, 210), width=ss)
        d.line([pxy(x + width - 1, 104), pxy(x + width - 1, 115)], fill=GOLD_SHADOW + (190,), width=ss)
    d.line([pxy(25, 94), pxy(102, 94)], fill=(15, 18, 26, 255), width=2 * ss)
    # Small capacity-class notch accent at the cut corner.
    d.line([pxy(89, 9), pxy(107, 27)], fill=(150, 157, 180, 200), width=ss)
    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def make_voxels(color: tuple[int, int, int]) -> VoxelModel:
    """A small original microSD voxel card (width 12, thickness up to 3, length 16)."""
    nx, ny, nz = 12, 3, 16
    colors = np.zeros((nx, ny, nz, 3), dtype=np.uint8)
    occupied = np.zeros((nx, ny, nz), dtype=bool)
    color = np.array(color, dtype=np.uint8)
    body = np.array(BODY_DARK, dtype=np.uint8)
    for x in range(nx):
        for z in range(nz):
            # Clipped corner at the top-right (x=10..11, z=0..1).
            if x >= nx - 2 and z <= 1:
                continue
            occupied[x, 0, z] = True
            colors[x, 0, z] = body // 2
            occupied[x, 1, z] = True
            colors[x, 1, z] = body
            # Raised coloured label surface (one voxel tall, inset border).
            if 1 <= x <= nx - 2 and 1 <= z <= 9:
                occupied[x, 2, z] = True
                colors[x, 2, z] = color
            # Gold contact fingers on the top face near the bottom edge.
            if z >= 12 and x in (1, 3, 5, 7, 9, 10) and not (x == nx - 2 and z <= 1):
                occupied[x, 2, z] = True
                colors[x, 2, z] = np.array(GOLD, dtype=np.uint8)
            # Grey highlight pixels at the clipped corner.
            if x >= nx - 3 and z in (2, 3):
                occupied[x, 2, z] = True
                colors[x, 2, z] = np.array(BODY_EDGE, dtype=np.uint8)
    return VoxelModel(colors=colors, occupied=occupied, source="original Neon Chassis TF/microSD pixel model", resolution=max(nx, nz))


def main() -> None:
    for capacity, (color, highlight) in CAPACITIES.items():
        name = f"tf_{capacity}g"
        icon = make_icon(capacity, color, highlight)
        icon.save(TEXTURES / f"{name}.png", optimize=True)
        generated = build_model(
            make_voxels(color),
            f"neonchassis:item/{name}_3d",
            max_colors=64,
            footprint=15.0,
            origin_y=0.0,
        )
        write_model(generated, MODELS / f"{name}.json", TEXTURES / f"{name}_3d.png")
        print(f"{name}: {generated.element_count} elements, {generated.face_count} faces, {generated.palette_count} palette colours")


if __name__ == "__main__":
    main()
