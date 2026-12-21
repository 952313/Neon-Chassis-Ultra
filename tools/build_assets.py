"""Regenerate Neon Chassis furniture/hardware assets from the licensed source models.

Source GLB files are deliberately kept outside the mod JAR. The JAR receives
only converted voxel models, small palette maps and rendered item icons.

1.6.3 note: generate_blocks still bakes the original metric furniture (7.2
units per metre, tiny in a Minecraft block). After it runs, always run
`tools/resize_placed_models.py` to enlarge all 23 placed models and split the
four wide pieces into their two-cell halves. The release assets are already
post-processed; do not blindly overwrite them without that second step.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys
import time
from typing import Callable

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
WORK = TOOLS.parent
# Raw model research is archived outside the active build; only asset regeneration reads it.
RESEARCH = WORK / "others" / "research" / "model-research"
sys.path.insert(0, str(TOOLS))
from mesh_render import RenderSettings, render_icon
from minecraft_models import _quantize, build_model, subset, write_model
from preview_voxel import preview
from recolors import hue_variant, neutral_tint
from voxelize import voxelize


ASSETS = WORK / "src" / "main" / "resources" / "assets" / "neonchassis"
MODELS_BLOCK = ASSETS / "models" / "block"
TEXTURES_BLOCK = ASSETS / "textures" / "block"
TEXTURES_ITEM = ASSETS / "textures" / "item"
TEXTURES_ITEM3D = TEXTURES_ITEM  # item atlas only stitches textures/item
PREVIEWS = WORK / "build" / "asset-previews"

GRAB = RESEARCH / "grab3d-models"
VINISH_COMPUTERS = RESEARCH / "vinish-computers" / "computers"
VINISH_PARTS = RESEARCH / "vinish-pc-parts" / "pc-parts"


@dataclass
class BlockSpec:
    name: str
    source: str
    resolution: int = 28
    rotate_y: float = 0.0
    max_colors: int = 128
    footprint: float = 15.0
    preview_az: float = 30.0
    preview_el: float = 24.0
    source_title: str = ""
    source_url: str = ""
    license: str = "CC0-1.0"


@dataclass
class PartSpec:
    name: str
    source: str
    title: str
    url: str
    license: str
    settings: RenderSettings
    recolor_name: str
    recolor: Callable | None = None


def grab(name: str, title: str) -> tuple[str, str]:
    meta = json.loads((RESEARCH / "grab3d-meta" / f"{name}.json").read_text(encoding="utf-8"))
    assert meta["slug"] == name and meta["license"] == "CC0-1.0"
    return str(GRAB / f"{name}.glb"), meta["page"]


BLOCK_SPECS: list[BlockSpec] = []


def add_block(name: str, source_path: str, title: str, *, url: str | None = None, **kwargs) -> None:
    BLOCK_SPECS.append(
        BlockSpec(
            name=name,
            source=source_path,
            source_title=title,
            source_url=url or "",
            **kwargs,
        )
    )


for _name, _title, _res, _kwargs in [
    ("assembly_bench", "Workbench", 30, {}),
    ("monitor", "Computer Monitor", 30, {"rotate_y": 180.0, "max_colors": 160, "preview_az": 210.0}),
    ("sofa", "Chesterfield Sofa", 28, {}),
    ("bed", "Double Bed", 28, {}),
    ("bookshelf", "Bookshelf", 28, {}),
    ("floor_lamp", "Floor Lamp", 30, {}),
    ("rug", "Area Rug", 28, {"max_colors": 96}),
    ("chair", "Dining Chair", 28, {}),
    ("dining_table", "Dining Table", 30, {}),
    ("wardrobe", "Old Wardrobe", 28, {}),
    ("wall_clock", "Wall Clock", 28, {}),
    ("fridge", "Refrigerator", 30, {}),
    ("tv", "Television", 32, {}),
    ("microwave", "Microwave", 26, {}),
    ("washer", "Washing Machine", 30, {}),
    ("coffee_machine", "Coffee Machine", 28, {}),
    ("air_conditioner", "Wall AC Unit", 24, {}),
    ("keyboard", "Mechanical Keyboard", 32, {}),
    ("mouse", "Computer Mouse", 28, {}),
    ("headset", "Headphones", 28, {}),
]:
    # Asset filenames do not always equal the Minecraft registry name.
    _slug = {
        "assembly_bench": "workbench",
        "sofa": "chesterfield-sofa",
        "plant": "houseplant-set",
        "chair": "dining-chair",
        "coffee_machine": "coffee-machine",
        "dining_table": "dining-table",
        "floor_lamp": "floor-lamp",
        "wardrobe": "old-wardrobe",
        "wall_clock": "wall-clock",
        "fridge": "refrigerator",
        "tv": "television",
        "washer": "washing-machine",
        "air_conditioner": "wall-ac-unit",
        "mouse": "computer-mouse",
        "headset": "headphones",
        "monitor": "computer-monitor",
    }.get(_name, _name)
    _path, _url = grab(_slug, _title)
    add_block(_name, _path, _title, url=_url, resolution=_res, **_kwargs)

add_block(
    "plant",
    str(RESEARCH / "kaykit-furniture-bits" / "KayKit-Furniture-Bits-1.0-main" / "addons" / "kaykit_furniture_bits" / "Assets" / "gltf" / "cactus_medium_A.gltf"),
    "Cactus Pot (KayKit Furniture Bits)",
    url="https://github.com/KayKit-Game-Assets/KayKit-Furniture-Bits-1.0",
    resolution=22,
)

# Two-block office desk; generate_blocks builds the inventory model and the
# foot/head placement halves from one shared voxel grid.
add_block(
    "gaming_desk",
    str(GRAB / "office-desk.glb"),
    "Office Desk",
    url="https://grab3d.com/models/furniture/office-desk/",
    resolution=32,
)

# The functional case is rotated so that its front follows the block's
# `facing` property (vanilla north at blockstate y=0).
add_block(
    "pc_case",
    str(VINISH_PARTS / "pc-case.glb"),
    "PC Case",
    url="https://vinish.dev/free-3d-models/pc-parts/",
    resolution=22,
    rotate_y=180.0,
    max_colors=160,
    license="CC-BY-4.0",
    preview_az=210.0,
)


def S(az: float, el: float, *, gamma: float, ambient: float = 0.76, diffuse: float = 0.24) -> RenderSettings:
    return RenderSettings(size=128, supersample=3, azimuth=az, elevation=el, gamma=gamma, ambient=ambient, diffuse=diffuse)


PART_SPECS: list[PartSpec] = []


def add_part(name, path, title, url, license, settings, recolor_name="original", recolor=None):
    PART_SPECS.append(PartSpec(name, str(path), title, url, license, settings, recolor_name, recolor))


VINISH_HOME = "https://vinish.dev/free-3d-models/"
VINISH_PARTS_URL = "https://vinish.dev/free-3d-models/pc-parts/"

# PC cases (generic licensed case art, not manufacturer CAD).
add_part("rog_hyperion", VINISH_COMPUTERS / "gaming-pc.glb", "Gaming PC", VINISH_HOME, "CC-BY-4.0", S(32, 18, gamma=0.72), "rgb-original")
add_part(
    "rog_helios", VINISH_COMPUTERS / "panoramic-gaming-pc.glb", "Panoramic Gaming PC", VINISH_HOME, "CC-BY-4.0",
    S(32, 18, gamma=0.86, ambient=0.8, diffuse=0.2),
    "hue-variant:354",
    hue_variant(354, source_ranges=((185, 335),), min_saturation=0.1, saturation_scale=1.7, value_scale=1.05),
)
add_part("rog_mesh", VINISH_COMPUTERS / "workstation.glb", "Workstation", VINISH_HOME, "CC-BY-4.0", S(32, 18, gamma=0.8), "original")
add_part("corsair_4000d", VINISH_COMPUTERS / "office-pc.glb", "Office PC", VINISH_HOME, "CC-BY-4.0", S(32, 18, gamma=0.92, ambient=0.8, diffuse=0.2), "original")
add_part("lian_li_o11d", VINISH_COMPUTERS / "panoramic-gaming-pc.glb", "Panoramic Gaming PC", VINISH_HOME, "CC-BY-4.0", S(32, 18, gamma=0.92, ambient=0.8, diffuse=0.2), "original")
add_part(
    "fractal_north", VINISH_COMPUTERS / "gaming-pc.glb", "Gaming PC", VINISH_HOME, "CC-BY-4.0",
    S(32, 18, gamma=0.78, ambient=0.78, diffuse=0.22), "hue-variant:38",
    hue_variant(38, source_ranges=((175, 340),), saturation_scale=1.05, value_scale=1.0),
)
add_part("nzxt_h5_flow", VINISH_PARTS / "pc-case.glb", "PC Case", VINISH_PARTS_URL, "CC-BY-4.0", S(32, 18, gamma=0.8, ambient=0.78, diffuse=0.22), "original")
add_part("cooler_master_nr200p", VINISH_COMPUTERS / "cube-pc.glb", "Cube PC", VINISH_HOME, "CC-BY-4.0", S(32, 18, gamma=0.96, ambient=0.8, diffuse=0.2), "original")

# Motherboards.
for _name, _target, _label in [
    ("rog_z890", 350, "crimson"),
    ("rog_x870e", 322, "magenta"),
    ("msi_z890", 215, "cobalt"),
    ("msi_b650", 150, "emerald"),
    ("msi_z790", 8, "ember"),
]:
    add_part(
        _name, VINISH_COMPUTERS / "motherboard.glb", "Motherboard", VINISH_HOME, "CC-BY-4.0",
        S(28, 52, gamma=0.82, ambient=0.78, diffuse=0.22),
        f"hue-variant:{_target}",
        hue_variant(_target, source_ranges=((185, 315),), saturation_scale=1.15, value_scale=1.22),
    )

# CPUs: Grab3D's CC0 dual-view processor package is colour-keyed to
# brand-inspired substrate colours and reads much more clearly at slot size.
_cpu_path, _cpu_url = grab("cpu", "CPU Processor")
for _name, _target, _label in [
    ("amd_9950x", 22, "amd-orange"),
    ("amd_9800x3d", 352, "amd-red"),
    ("intel_285k", 218, "intel-blue"),
    ("intel_14900k", 200, "intel-cyan"),
    ("amd_x199i", 340, "amd-ai-crimson"),
    ("amd_x199", 12, "amd-ai-vermilion"),
    ("amd_x188i", 320, "amd-ai-fuchsia"),
    ("amd_x188", 38, "amd-ai-amber"),
    ("amd_x168i", 300, "amd-ai-purple"),
    ("amd_x168", 48, "amd-ai-gold"),
    ("intel_ultra_x9_388h", 228, "intel-ultra-cobalt"),
    ("intel_ultra_x9_378h", 250, "intel-ultra-indigo"),
    ("intel_ultra_x7_368h", 210, "intel-ultra-azure"),
    ("intel_ultra_x7_358h", 192, "intel-ultra-cyan"),
    ("intel_ultra_x7_358hr", 270, "intel-ultra-violet"),
]:
    add_part(
        _name, _cpu_path, "CPU Processor", _cpu_url, "CC0-1.0",
        S(30, 55, gamma=0.95, ambient=0.8, diffuse=0.2),
        f"hue-variant:{_target}",
        hue_variant(_target, source_ranges=((75, 190),), saturation_scale=1.28, value_scale=1.06),
    )

# Graphics cards.
for _name, _target, _label in [
    ("nvidia_5090", 124, "nvidia-green"),
    ("nvidia_4080s", 158, "nvidia-teal"),
    ("amd_7900xtx", 355, "amd-red"),
    ("nvidia_5080", 108, "nvidia-neon-green"),
    ("nvidia_5070_ti", 90, "nvidia-lime"),
    ("nvidia_5070", 142, "nvidia-mint"),
    ("nvidia_5060_ti_16g", 174, "nvidia-turquoise"),
    ("nvidia_5060_ti_8g", 190, "nvidia-cyan-blue"),
    ("nvidia_5060", 212, "nvidia-azure"),
    ("nvidia_5050", 72, "nvidia-yellowgreen"),
    ("nvidia_rtx_pro_6000", 42, "nvidia-pro-gold"),
]:
    add_part(
        _name, VINISH_COMPUTERS / "graphics-card.glb", "Graphics Card", VINISH_HOME, "CC-BY-4.0",
        S(26, 16, gamma=0.84),
        f"hue-variant:{_target}",
        hue_variant(_target, source_ranges=((170, 265),), saturation_scale=1.55, value_scale=1.3),
    )

# DDR5 kits.
for _name, _target, _label in [
    ("ddr5_6000", 178, "aqua"),
    ("ddr5_7200", 316, "magenta"),
    ("ddr5_5600", 145, "jade"),
]:
    add_part(
        _name, VINISH_PARTS / "ram-kit.glb", "RAM Kit", VINISH_PARTS_URL, "CC-BY-4.0",
        S(28, 22, gamma=0.86),
        f"hue-variant:{_target}",
        hue_variant(_target, source_ranges=((195, 300),), saturation_scale=1.1, value_scale=1.1),
    )

# Cooling.
add_part(
    "rog_ryujin", VINISH_PARTS / "aio-liquid-cooler.glb", "AIO Liquid Cooler", VINISH_PARTS_URL, "CC-BY-4.0",
    S(28, 38, gamma=0.8),
    "hue-variant:350",
    hue_variant(350, source_ranges=((165, 300),), saturation_scale=1.22, value_scale=1.12),
)
add_part(
    "rog_lc280", VINISH_PARTS / "aio-liquid-cooler.glb", "AIO Liquid Cooler", VINISH_PARTS_URL, "CC-BY-4.0",
    S(28, 38, gamma=0.8),
    "hue-variant:278",
    hue_variant(278, source_ranges=((165, 230),), saturation_scale=1.2, value_scale=1.12),
)
add_part(
    "rog_fans", VINISH_PARTS / "rgb-case-fan.glb", "RGB Case Fan", VINISH_PARTS_URL, "CC-BY-4.0",
    S(26, 16, gamma=0.82),
    "hue-variant:352",
    hue_variant(352, source_ranges=((180, 285),), saturation_scale=1.18, value_scale=1.12),
)

# Power supplies (neutral metals receive different anodised-like tints).
add_part("rog_thor1200", VINISH_PARTS / "power-supply.glb", "Power Supply", VINISH_PARTS_URL, "CC-BY-4.0", S(28, 28, gamma=0.8), "tint:warm-bronze", neutral_tint((1.0, 0.62, 0.4), 0.45))
add_part("rog_strix850", VINISH_PARTS / "power-supply.glb", "Power Supply", VINISH_PARTS_URL, "CC-BY-4.0", S(-28, 28, gamma=0.8), "tint:cool-steel", neutral_tint((0.58, 0.8, 1.0), 0.38))
add_part("msi_ai1300", VINISH_PARTS / "power-supply.glb", "Power Supply", VINISH_PARTS_URL, "CC-BY-4.0", S(28, 28, gamma=0.8), "tint:rose-copper", neutral_tint((1.0, 0.52, 0.58), 0.42))

# M.2 storage.
for _name, _target, _label in [("nvme_4t", 274, "violet"), ("nvme_2t", 205, "cyan")]:
    add_part(
        _name, VINISH_PARTS / "nvme-ssd.glb", "NVMe SSD", VINISH_PARTS_URL, "CC-BY-4.0",
        S(28, 45, gamma=0.88, ambient=0.78, diffuse=0.22),
        f"hue-variant:{_target}",
        hue_variant(_target, source_ranges=((85, 190),), saturation_scale=1.12, value_scale=1.14),
    )


WIDE_DISPLAY = {
    "gui": {"rotation": [30, 225, 0], "translation": [0, 0, 0], "scale": [0.3125, 0.3125, 0.3125]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.125, 0.125, 0.125]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.25, 0.25, 0.25]},
    "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.1875, 0.1875, 0.1875]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [0.2, 0.2, 0.2]},
    "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 0, 0], "scale": [0.2, 0.2, 0.2]},
}


def generate_blocks(report: list[dict], only: set[str] | None = None) -> None:
    (PREVIEWS / "blocks").mkdir(parents=True, exist_ok=True)
    for spec in BLOCK_SPECS:
        if only and spec.name not in only:
            continue
        src = Path(spec.source)
        if not src.exists():
            raise FileNotFoundError(src)
        started = time.monotonic()
        vox = voxelize(src, spec.resolution, rotate_y_degrees=spec.rotate_y)
        if spec.name == "pc_case":
            # Vinish's charcoal finish is nearly black before Minecraft's own
            # directional shading; lift the mid-tones so the RGB fans stay legible.
            lifted = np.power(vox.colors.astype(np.float32) / 255.0, 0.70) * 255.0
            vox.colors = np.rint(lifted).astype(np.uint8)
        real_scale = spec.name not in {"pc_case", "plant"}
        cell: float | None = None
        offset_x: float | None = None
        offset_z: float | None = None
        origin_y = 0.0
        if real_scale:
            # Keep ONE common metric scale for all Grab furniture so their
            # relative real-world sizes stay correct, but choose 7.2 units/m:
            # the widest real piece (double bed 2.145 m) still fits inside the
            # 0..16 block box. This prevents oversized/negative-coordinate
            # furniture geometry from touching neighbouring chunks or the
            # ground plane (which caused visual void/tearing issues).
            cell = 7.2 * max(vox.extents_m) / max(vox.shape)
            offset_x = 8.0 - vox.shape[0] * cell / 2.0
            offset_z = 8.0 - vox.shape[2] * cell / 2.0
            origin_y = 0.0
        generated = None
        for colours in dict.fromkeys([spec.max_colors, 112, 96, 80, 64, 48, 32, 24, 16]):
            candidate = build_model(
                vox, f"neonchassis:block/{spec.name}", max_colors=colours, footprint=spec.footprint,
                cell_override=cell, offset_x_override=offset_x, offset_z_override=offset_z, origin_y=origin_y,
            )
            generated = candidate
            if candidate.face_count <= 1900:
                break
        assert generated is not None
        model_path = MODELS_BLOCK / f"{spec.name}.json"
        texture_path = TEXTURES_BLOCK / f"{spec.name}.png"
        write_model(generated, model_path, texture_path)
        preview(vox, PREVIEWS / "blocks" / f"{spec.name}.png", 384, spec.preview_az, spec.preview_el)
        report.append({
            "name": spec.name, "kind": "block", "source": spec.source_title, "url": spec.source_url, "license": spec.license,
            "grid": list(vox.shape), "occupied": int(vox.occupied.sum()), "palette": generated.palette_count,
            "elements": generated.element_count, "faces": generated.face_count,
            "bytes": model_path.stat().st_size + texture_path.stat().st_size,
            "seconds": round(time.monotonic() - started, 2),
            "scale": ("relative real-world ratios, 7.2 units per metre, confined to one block" if real_scale else "normalised to one block"),
            "world_size_units": ([round(vox.shape[0] * cell, 3), round(vox.shape[1] * cell, 3), round(vox.shape[2] * cell, 3)] if cell is not None else [round(vox.shape[i] * spec.footprint / max(vox.shape), 3) for i in range(3)]),
            "world_origin_y": round(origin_y, 3),
        })
        print(f"BLOCK {spec.name}: grid={vox.shape} occupied={int(vox.occupied.sum())} palette={generated.palette_count} faces={generated.face_count} bytes={model_path.stat().st_size + texture_path.stat().st_size} time={time.monotonic()-started:.1f}s", flush=True)


def generate_block_icons(report: list[dict], only: set[str] | None = None) -> None:
    """Use transparent renders of the original online models as inventory icons."""
    (PREVIEWS / "items").mkdir(parents=True, exist_ok=True)
    for spec in BLOCK_SPECS:
        if only and spec.name not in only:
            continue
        src = Path(spec.source)
        if spec.name == "pc_case":
            settings = S(32, 18, gamma=0.80, ambient=0.78, diffuse=0.22)
        else:
            settings = S(30, 24, gamma=0.95, ambient=0.8, diffuse=0.2)
        started = time.monotonic()
        icon = render_icon(src, settings)
        destination = TEXTURES_ITEM / f"{spec.name}.png"
        icon.save(destination, optimize=True)
        icon.save(PREVIEWS / "items" / f"{spec.name}.png", optimize=True)
        item_model = {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"neonchassis:item/{spec.name}"},
        }
        (ASSETS / "models" / "item" / f"{spec.name}.json").write_text(
            json.dumps(item_model, separators=(",", ":"), ensure_ascii=False), encoding="utf-8"
        )
        report.append({
            "name": spec.name, "kind": "block-icon", "source": spec.source_title, "url": spec.source_url, "license": spec.license,
            "camera": {"azimuth": settings.azimuth, "elevation": settings.elevation, "gamma": settings.gamma},
            "size": [icon.width, icon.height], "bytes": destination.stat().st_size,
            "seconds": round(time.monotonic() - started, 2),
        })
        print(f"ICON  {spec.name}: {icon.size} {destination.stat().st_size} bytes {time.monotonic()-started:.1f}s", flush=True)


def generate_parts(report: list[dict], only: set[str] | None = None) -> None:
    (PREVIEWS / "items").mkdir(parents=True, exist_ok=True)
    for spec in PART_SPECS:
        if only and spec.name not in only:
            continue
        src = Path(spec.source)
        if not src.exists():
            raise FileNotFoundError(src)
        started = time.monotonic()
        icon = render_icon(src, spec.settings, spec.recolor)
        destination = TEXTURES_ITEM / f"{spec.name}.png"
        icon.save(destination, optimize=True)
        icon.save(PREVIEWS / "items" / f"{spec.name}.png", optimize=True)
        item_model = {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"neonchassis:item/{spec.name}"},
        }
        (ASSETS / "models" / "item" / f"{spec.name}.json").write_text(
            json.dumps(item_model, separators=(",", ":"), ensure_ascii=False), encoding="utf-8"
        )
        report.append({
            "name": spec.name, "kind": "item", "source": spec.title, "url": spec.url, "license": spec.license,
            "camera": {"azimuth": spec.settings.azimuth, "elevation": spec.settings.elevation, "gamma": spec.settings.gamma},
            "recolor": spec.recolor_name, "size": [icon.width, icon.height], "bytes": destination.stat().st_size,
            "seconds": round(time.monotonic() - started, 2),
        })
        print(f"ITEM  {spec.name}: {icon.size} {destination.stat().st_size} bytes {time.monotonic()-started:.1f}s", flush=True)


def part_model_resolution(spec: PartSpec) -> int:
    """Voxel density per held item; tuned for recognisable silhouettes in hand."""
    filename = Path(spec.source).name.lower()
    if any(key in filename for key in ("gaming-pc", "panoramic-gaming-pc", "workstation", "pc-case", "office-pc", "cube-pc")):
        return 15
    if "cpu.glb" in filename or "desktop-processor" in filename:
        return 22
    if "graphics-card" in filename:
        return 32
    if "motherboard" in filename:
        return 22
    if any(key in filename for key in ("aio-liquid-cooler", "rgb-case-fan", "power-supply")):
        return 18
    return 20


def generate_part_models(report: list[dict], only: set[str] | None = None) -> None:
    """Create real 3D vanilla item geometry with one common hardware scale.

    Source GLBs are metric. Using 48 model units per metre keeps every part's
    real relative size: an RTX card is much longer than a CPU package, a
    motherboard is broad and flat, a PSU is a compact box, and cases are taller.
    """
    (PREVIEWS / "items3d").mkdir(parents=True, exist_ok=True)
    TEXTURES_ITEM3D.mkdir(parents=True, exist_ok=True)
    for spec in PART_SPECS:
        if only and spec.name not in only:
            continue
        src = Path(spec.source)
        if not src.exists():
            raise FileNotFoundError(src)
        started = time.monotonic()
        resolution = part_model_resolution(spec)
        vox = voxelize(src, resolution, recolor=spec.recolor)
        filename = src.name.lower()
        lift_gamma = next((gamma for key, gamma in {
            "graphics-card": 0.78, "gaming-pc": 0.78, "workstation": 0.82, "pc-case": 0.75,
            "office-pc": 0.9, "cube-pc": 0.9,
            "ram-kit": 0.55, "aio-liquid-cooler": 0.80, "rgb-case-fan": 0.80, "power-supply": 0.82,
        }.items() if key in filename), None)
        if lift_gamma is not None:
            lifted = np.power(vox.colors.astype(np.float32) / 255.0, lift_gamma) * 255.0
            vox.colors = np.rint(lifted).astype(np.uint8)
        generated = None
        for colours in (128, 96, 72, 56, 40, 28):
            real_footprint = max(vox.extents_m) * 48.0
            candidate = build_model(
                vox, f"neonchassis:item/{spec.name}_3d", max_colors=colours, footprint=real_footprint
            )
            generated = candidate
            if candidate.face_count <= 2200:
                break
        assert generated is not None
        model_path = ASSETS / "models" / "item" / f"{spec.name}.json"
        texture_path = TEXTURES_ITEM3D / f"{spec.name}_3d.png"
        write_model(generated, model_path, texture_path)
        preview(vox, PREVIEWS / "items3d" / f"{spec.name}.png", 256, 30.0, 22.0)
        report.append({
            "name": spec.name, "kind": "item-3d", "source": spec.title, "url": spec.url, "license": spec.license,
            "resolution": resolution, "grid": list(vox.shape), "occupied": int(vox.occupied.sum()), "palette": generated.palette_count,
            "faces": generated.face_count, "bytes": model_path.stat().st_size + texture_path.stat().st_size,
            "recolor": spec.recolor_name, "seconds": round(time.monotonic() - started, 2),
            "hardware_scale_units_per_m": 48.0, "real_footprint_units": round(real_footprint, 3),
        })
        print(f"3D    {spec.name}: grid={vox.shape} palette={generated.palette_count} faces={generated.face_count} bytes={model_path.stat().st_size}", flush=True)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--blocks-only", action="store_true")
    parser.add_argument("--parts-only", action="store_true")
    parser.add_argument("--models-only", action="store_true")
    args = parser.parse_args()
    only = set(args.only) if args.only else None
    report_path = WORK / "build" / "asset-generation-report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report: list[dict] = []
    if args.models_only:
        generate_part_models(report, only)
    elif not args.parts_only:
        generate_blocks(report, only)
        generate_block_icons(report, only)
    if not args.blocks_only and not args.models_only:
        generate_parts(report, only)
        generate_part_models(report, only)
    if not only and not args.models_only:
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {len(report)} assets")


if __name__ == "__main__":
    main()
