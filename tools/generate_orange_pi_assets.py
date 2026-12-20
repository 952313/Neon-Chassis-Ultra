"""Generate original Orange Pi 4 Pro (SBC) item art for Neon Chassis.

Outputs:
- 3D vanilla hand model JSON + 256x256 palette texture via the existing voxel model writer
- original 128x128 RGBA inventory icon drawn with Pillow
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".work"
sys.path.insert(0, str(ROOT / "tools"))
from minecraft_models import build_model, write_model  # noqa: E402
from voxelize import VoxelModel  # noqa: E402

ASSETS = ROOT / "src/main/resources/assets/neonchassis"
TEXTURES = ASSETS / "textures/item"
MODELS = ASSETS / "models/item"


# ---------------------------------------------------------------------------
# 3D hand-held voxel model
# ---------------------------------------------------------------------------
NX, NY, NZ = 26, 8, 16
ORANGE_SIDE = (183, 82, 25)
ORANGE = (235, 119, 34)
ORANGE_LIGHT = (255, 147, 52)
BLACK = (26, 27, 31)
CHIP = (38, 43, 57)
CHIP_TOP = (49, 56, 75)
GOLD = (243, 190, 72)
SILVER = (160, 167, 177)
SILVER_DARK = (104, 112, 124)
SILVER_LIGHT = (203, 209, 216)
BLUE = (41, 126, 208)
TEAL = (47, 212, 190)
BEIGE = (218, 196, 146)

colors = np.zeros((NX, NY, NZ, 3), dtype=np.uint8)
occupied = np.zeros((NX, NY, NZ), dtype=bool)


def fill(x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, rgb: tuple[int, int, int]) -> None:
    occupied[x0:x1, y0:y1, z0:z1] = True
    colors[x0:x1, y0:y1, z0:z1] = rgb


# PCB with a darker bottom layer and bright orange top.
fill(0, NX, 0, 1, 0, NZ, ORANGE_SIDE)
fill(0, NX, 1, 2, 0, NZ, ORANGE)

# 40-pin GPIO header along the back edge: dark plastic base, gold pins, one keyed gap.
fill(1, 25, 2, 3, 1, 4, BLACK)
for x in range(2, 25, 2):
    for z in (1, 3):
        fill(x, x + 1, 3, 5, z, z + 1, GOLD)

# Back-edge connectors (Ethernet-like metal block, two USB-A, USB-C).
fill(20, 25, 2, 6, 12, 16, SILVER)
fill(21, 24, 6, 7, 13, 16, SILVER_LIGHT)
fill(14, 18, 2, 5, 12, 16, SILVER_DARK)
fill(15, 17, 5, 6, 13, 16, BLACK)
fill(9, 13, 2, 5, 12, 16, SILVER_DARK)
fill(10, 12, 5, 6, 13, 16, BLACK)
fill(19, 22, 2, 4, 12, 15, SILVER)
fill(20, 21, 4, 5, 12, 15, BLUE)

# SoC package: dark substrate, graphite heat spreader, bright centre and a tiny orange accent.
fill(8, 18, 2, 3, 5, 12, CHIP)
fill(9, 17, 3, 5, 6, 11, SILVER_LIGHT)
fill(10, 16, 5, 6, 7, 10, SILVER)
fill(11, 15, 6, 7, 8, 9, ORANGE_LIGHT)

# Two soldered LPDDR5 packages with light pin ends.
for x0, x1 in ((2, 7), (19, 24)):
    fill(x0, x1, 2, 4, 6, 10, CHIP)
    fill(x0 + 1, x1 - 1, 4, 5, 7, 9, CHIP_TOP)
    fill(x0, x1, 4, 5, 6, 7, SILVER_DARK)
    fill(x0, x1, 4, 5, 9, 10, SILVER_DARK)

# PMIC, small controller, capacitors, microSD socket and status LED.
fill(3, 6, 2, 4, 11, 13, BLACK)
fill(7, 9, 2, 3, 13, 14, BLACK)
fill(11, 16, 2, 3, 3, 5, BLACK)
for x in range(12, 16, 2):
    fill(x, x + 1, 3, 4, 4, 5, BEIGE)
fill(19, 24, 2, 4, 3, 5, SILVER_DARK)
fill(20, 23, 4, 5, 3, 4, ORANGE_LIGHT)
fill(21, 23, 2, 3, 11, 12, TEAL)

voxels = VoxelModel(colors=colors, occupied=occupied, source="original Orange Pi 4 Pro SBC pixel model", resolution=max(NX, NZ))
generated = build_model(
    voxels,
    "neonchassis:item/orange_pi_4_pro_3d",
    max_colors=64,
    footprint=15.0,
    origin_y=0.0,
)
write_model(generated, MODELS / "orange_pi_4_pro.json", TEXTURES / "orange_pi_4_pro_3d.png")
print("3D model:", generated.element_count, "elements,", generated.face_count, "faces,", generated.palette_count, "palette colours")


# ---------------------------------------------------------------------------
# Original 128x128 inventory icon (supersampled isometric illustration)
# ---------------------------------------------------------------------------
SS = 4
W = 128
canvas = Image.new("RGBA", (W * SS, W * SS), (0, 0, 0, 0))
draw = ImageDraw.Draw(canvas)

O = np.array([55.0, 20.0])
U = np.array([56.0, 29.0])
V = np.array([-35.0, 50.0])
THICK = 5.0


def p(s: float, t: float, lift: float = 0.0) -> tuple[float, float]:
    q = O + s * U + t * V - np.array([0.0, lift])
    return (float(q[0]), float(q[1]))


def poly(points: list[tuple[float, float]], fill_color: tuple[int, int, int, int] | tuple[int, int, int]) -> None:
    rgb = tuple(fill_color[:3])
    draw.polygon([(x * SS, y * SS) for x, y in points], fill=rgb + (255,))


def line(points: list[tuple[float, float]], fill_color: tuple[int, int, int], width: float = 0.8) -> None:
    draw.line([(x * SS, y * SS) for x, y in points], fill=fill_color + (255,), width=max(1, int(round(width * SS))))


BOARD_TOP = (240, 123, 36)
BOARD_RIGHT = (183, 83, 26)
BOARD_FRONT = (155, 68, 22)
TRACE = (211, 97, 27)
TRACE_HI = (255, 159, 71)
SILVER_TOP = (190, 197, 207)
SILVER_RIGHT = (112, 120, 133)
SILVER_FRONT = (83, 92, 107)
DARK_TOP = (63, 70, 90)
DARK_RIGHT = (29, 32, 44)
DARK_FRONT = (20, 22, 31)
GOLD_TOP = (250, 202, 88)
GOLD_RIGHT = (187, 136, 49)
GOLD_FRONT = (139, 97, 35)


def extrude(s0: float, s1: float, t0: float, t1: float, base: float, height: float,
            top_color: tuple[int, int, int], right_color: tuple[int, int, int], front_color: tuple[int, int, int]) -> None:
    b00, b10, b11, b01 = p(s0, t0, base), p(s1, t0, base), p(s1, t1, base), p(s0, t1, base)
    t00, t10, t11, t01 = p(s0, t0, base + height), p(s1, t0, base + height), p(s1, t1, base + height), p(s0, t1, base + height)
    poly([b10, b11, t11, t10], right_color)
    poly([b01, b11, t11, t01], front_color)
    poly([t00, t10, t11, t01], top_color)


# PCB slab sides and top face.
poly([p(1, 0), p(1, 1), p(1, 1, -THICK), p(1, 0, -THICK)], BOARD_RIGHT)
poly([p(0, 1), p(1, 1), p(1, 1, -THICK), p(0, 1, -THICK)], BOARD_FRONT)
poly([p(0, 0), p(1, 0), p(1, 1), p(0, 1)], BOARD_TOP)

# Traces on the PCB top.
for tt in (0.16, 0.185, 0.76, 0.8, 0.89):
    line([p(0.05, tt), p(0.95, tt)], TRACE if int(tt * 100) % 2 else TRACE_HI, 0.55)
for ss in (0.07, 0.30, 0.61, 0.75, 0.96):
    line([p(ss, 0.14), p(ss, 0.93)], TRACE, 0.55)
for ss, tt in ((0.075, 0.13), (0.94, 0.13), (0.07, 0.90), (0.94, 0.90)):
    cx, cy = p(ss, tt)
    r = 1.25
    draw.ellipse(((cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS), fill=(139, 62, 22, 255), outline=(255, 180, 99, 255), width=SS // 2)
# Small silk labels / test pads.
for ss in (0.32, 0.36, 0.40, 0.68, 0.72):
    cx, cy = p(ss, 0.12)
    draw.rectangle(((cx - 0.9) * SS, (cy - 0.65) * SS, (cx + 0.9) * SS, (cy + 0.65) * SS), fill=GOLD_FRONT + (255,))

# GPIO header along the back edge.
extrude(0.055, 0.945, 0.03, 0.095, 0.0, 1.3, DARK_TOP, DARK_RIGHT, DARK_FRONT)
for i in range(20):
    ss = 0.075 + i * 0.0425
    if i == 11:
        continue  # keyed pin gap
    cx, cy = p(ss, 0.062, 1.3)
    draw.rectangle(((cx - 1.0) * SS, (cy - 0.8) * SS, (cx + 1.0) * SS, (cy + 0.8) * SS), fill=GOLD_TOP + (255,))

# microSD socket near the back-right.
extrude(0.49, 0.65, 0.10, 0.16, 0.0, 1.7, (35, 38, 48), (20, 23, 31), (15, 17, 23))
extrude(0.575, 0.605, 0.115, 0.15, 1.0, 0.8, (240, 201, 106), (193, 148, 64), (153, 112, 44))

# Metal connectors on the right edge: RJ45-sized block and two USB-A ports.
extrude(0.82, 0.955, 0.115, 0.27, 0.0, 4.3, SILVER_TOP, SILVER_RIGHT, SILVER_FRONT)
extrude(0.88, 0.915, 0.135, 0.245, 4.3, 0.6, (106, 114, 128), (77, 85, 99), (61, 69, 83))
for t0, t1 in ((0.30, 0.40), (0.425, 0.525)):
    extrude(0.835, 0.955, t0, t1, 0.0, 3.7, (177, 184, 195), SILVER_RIGHT, SILVER_FRONT)
    extrude(0.855, 0.915, t0 + 0.035, t1 - 0.035, 3.7, 0.25, (44, 78, 139), (29, 55, 105), (25, 46, 89))

# USB-C connector on the lower right edge.
extrude(0.845, 0.955, 0.575, 0.65, 0.0, 2.2, SILVER_TOP, SILVER_RIGHT, SILVER_FRONT)
extrude(0.875, 0.935, 0.60, 0.63, 2.2, 0.3, (35, 38, 48), (22, 24, 31), (18, 20, 26))

# Two soldered LPDDR5 chips.
for s0, s1 in ((0.115, 0.275), (0.64, 0.76)):
    extrude(s0, s1, 0.25, 0.49, 0.0, 2.4, DARK_TOP, DARK_RIGHT, DARK_FRONT)
    for frac in (0.28, 0.5, 0.72):
        line([p(s0 + 0.012, 0.25 + 0.24 * frac, 2.4), p(s1 - 0.012, 0.25 + 0.24 * frac, 2.4)], (112, 121, 146), 0.75)
    line([p(s0 + 0.012, 0.27, 2.4), p(s0 + 0.012, 0.47, 2.4)], GOLD_FRONT, 0.75)

# Main A733 SoC: dark package, metal lid, bright center mark.
extrude(0.325, 0.585, 0.225, 0.55, 0.0, 2.3, DARK_TOP, DARK_RIGHT, DARK_FRONT)
extrude(0.345, 0.565, 0.25, 0.525, 2.3, 3.0, (171, 179, 192), (108, 117, 132), (84, 92, 107))
extrude(0.385, 0.525, 0.305, 0.47, 5.3, 0.45, (218, 224, 232), (170, 178, 190), (146, 153, 166))
extrude(0.435, 0.475, 0.36, 0.415, 5.75, 0.25, ORANGE_LIGHT, (193, 94, 27), (155, 74, 23))
for ss, tt in ((0.35, 0.255), (0.56, 0.255), (0.35, 0.515), (0.56, 0.515)):
    cx, cy = p(ss, tt, 2.3)
    draw.ellipse(((cx - 0.65) * SS, (cy - 0.45) * SS, (cx + 0.65) * SS, (cy + 0.45) * SS), fill=(64, 68, 77, 255))

# PMIC / controllers / capacitors / LED on the open board area.
extrude(0.135, 0.235, 0.60, 0.71, 0.0, 1.5, DARK_TOP, DARK_RIGHT, DARK_FRONT)
extrude(0.26, 0.345, 0.635, 0.72, 0.0, 1.3, (49, 56, 75), DARK_RIGHT, DARK_FRONT)
for s0 in (0.415, 0.47, 0.525):
    extrude(s0, s0 + 0.035, 0.62, 0.70, 0.0, 1.55, GOLD_TOP, GOLD_RIGHT, GOLD_FRONT)
# Status LED and a small button.
extrude(0.64, 0.675, 0.60, 0.635, 0.0, 0.9, (72, 237, 212), (28, 149, 139), (20, 112, 105))
extrude(0.70, 0.755, 0.605, 0.67, 0.0, 1.0, (202, 207, 217), (125, 132, 145), (99, 105, 118))
# A few tiny SMD passives near the SoC.
for ss, tt, cc in ((0.61, 0.57, BEIGE), (0.585, 0.605, BEIGE), (0.30, 0.565, GOLD), (0.275, 0.53, (201, 135, 73))):
    cx, cy = p(ss, tt, 0.25)
    draw.rectangle(((cx - 1.2) * SS, (cy - 0.75) * SS, (cx + 1.2) * SS, (cy + 0.75) * SS), fill=cc + (255,))

# A tiny orange-white mark on the front edge for the Orange Pi family look.
cx, cy = p(0.62, 0.78)
draw.ellipse(((cx - 2.0) * SS, (cy - 1.3) * SS, (cx + 2.0) * SS, (cy + 1.3) * SS), fill=(255, 246, 229, 255), outline=BOARD_FRONT + (255,), width=SS // 2)
draw.ellipse(((cx - 1.0) * SS, (cy - 0.65) * SS, (cx + 1.0) * SS, (cy + 0.65) * SS), fill=BOARD_TOP + (255,))

icon = canvas.resize((W, W), Image.Resampling.LANCZOS)
icon.save(TEXTURES / "orange_pi_4_pro.png", optimize=True)
print("icon:", icon.size, icon.mode, (TEXTURES / "orange_pi_4_pro.png").stat().st_size)
