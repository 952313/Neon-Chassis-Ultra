"""Strict local validation for the generated Fabric resource tree."""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src" / "main" / "resources" / "assets" / "neonchassis"
BLOCKS = {
    "assembly_bench", "gaming_desk", "monitor", "pc_case", "sofa", "bed", "bookshelf",
    "floor_lamp", "plant", "rug", "chair", "dining_table", "wardrobe", "wall_clock",
    "fridge", "tv", "microwave", "washer", "coffee_machine", "air_conditioner",
    "keyboard", "mouse", "headset",
}
WIDE_BLOCKS = {"assembly_bench", "gaming_desk", "sofa", "dining_table"}
EXTRA_MODELS = {f"{name}_{half}" for name in WIDE_BLOCKS for half in ("left", "right")}
PARTS = {
    "rog_hyperion", "rog_helios", "rog_mesh", "rog_z890", "rog_x870e", "msi_z890",
    "msi_b650", "msi_z790", "orange_pi_4_pro", "amd_9950x", "amd_9800x3d", "intel_285k", "intel_14900k",
    "nvidia_5090", "nvidia_4080s", "amd_7900xtx", "ddr5_6000", "ddr5_7200", "ddr5_5600",
    "rog_ryujin", "rog_lc280", "rog_fans", "rog_thor1200", "rog_strix850", "msi_ai1300",
    "nvme_4t", "nvme_2t",
    "amd_x199i", "amd_x199", "amd_x188i", "amd_x188", "amd_x168i", "amd_x168",
    "intel_ultra_x9_388h", "intel_ultra_x9_378h", "intel_ultra_x7_368h",
    "intel_ultra_x7_358h", "intel_ultra_x7_358hr",
    "nvidia_5080", "nvidia_5070_ti", "nvidia_5070", "nvidia_5060_ti_16g",
    "nvidia_5060_ti_8g", "nvidia_5060", "nvidia_5050", "nvidia_rtx_pro_6000",
    "corsair_4000d", "lian_li_o11d", "fractal_north", "nzxt_h5_flow", "cooler_master_nr200p",
    "tf_8g", "tf_16g", "tf_32g", "tf_64g", "tf_128g", "tf_256g", "tf_512g", "tf_1024g", "tf_2048g",
}
NAMED_CASES = {
    "rog_hyperion", "rog_helios", "rog_mesh", "corsair_4000d",
    "lian_li_o11d", "fractal_north", "nzxt_h5_flow", "cooler_master_nr200p",
}
FACES = {"down", "up", "north", "south", "west", "east"}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_png(path: Path, expected: tuple[int, int], alpha_required: bool = False, allow_rgb: bool = False) -> Image.Image:
    assert path.exists(), f"missing texture: {path}"
    image = Image.open(path)
    image.load()
    assert image.size == expected, f"{path.name}: size {image.size}, expected {expected}"
    assert image.mode == "RGBA" or (allow_rgb and image.mode == "RGB"), f"{path.name}: mode {image.mode}"
    if alpha_required:
        alpha = image.getchannel("A")
        lo, hi = alpha.getextrema()
        assert lo == 0 and hi == 255, f"{path.name}: expected transparent icon, alpha={lo,hi}"
        opaque = sum(1 for value in alpha.tobytes() if value > 16)
        assert opaque > 500, f"{path.name}: only {opaque} non-transparent pixels"
    return image


def main() -> None:
    errors: list[str] = []
    model_dir = ASSETS / "models" / "block"
    total_elements = 0
    total_faces = 0
    faces_by_model = {}
    for path in sorted(model_dir.glob("*.json")):
        model = load_json(path)
        assert model.get("parent") == "minecraft:block/block", f"{path.name}: bad parent"
        tex = model["textures"]["all"]
        base_name = path.stem.removesuffix("_left").removesuffix("_right")
        assert tex == f"neonchassis:block/{base_name}", f"{path.name}: unexpected texture {tex}"
        assert model["textures"]["particle"] == tex
        png = ASSETS / "textures" / "block" / f"{base_name}.png"
        check_png(png, (256, 256))
        elements = model["elements"]
        assert elements, f"{path.name}: no elements"
        for index, element in enumerate(elements):
            box_from, box_to = element["from"], element["to"]
            assert len(box_from) == len(box_to) == 3
            for low, high in zip(box_from, box_to):
                # Every placed furniture element must stay in its own block.
                # Larger/negative coordinates can spill into neighbouring
                # chunk sections and caused void/tearing reports in 1.4.0.
                assert 0.0 <= low < high <= 16.0, f"{path.name}[{index}]: out-of-block bounds {low}..{high}"
            face_map = element["faces"]
            assert face_map and set(face_map) <= FACES, f"{path.name}[{index}]: invalid faces"
            for face_name, face in face_map.items():
                assert face["texture"] == "#all"
                uv = face["uv"]
                assert len(uv) == 4 and all(isinstance(v, (int, float)) for v in uv)
                assert 0.0 <= uv[0] < uv[2] <= 16.0 and 0.0 <= uv[1] < uv[3] <= 16.0
        total_elements += len(elements)
        face_count = sum(len(element["faces"]) for element in elements)
        total_faces += face_count
        faces_by_model[path.stem] = face_count
    expected_models = BLOCKS | EXTRA_MODELS
    assert set(faces_by_model) == expected_models, f"block model set mismatch: {set(faces_by_model) ^ expected_models}"
    assert max(faces_by_model.values()) < 4000, f"excessive faces: {max(faces_by_model.items(), key=lambda kv: kv[1])}"

    # Blockstates must only reference models that exist and all states must be mapped.
    for name in BLOCKS:
        state_path = ASSETS / "blockstates" / f"{name}.json"
        state = load_json(state_path)
        variants = state["variants"]
        assert variants, f"{name}: no variants"
        for key, variant in variants.items():
            model_id = variant["model"]
            assert model_id.startswith("neonchassis:block/"), f"{name}: external model {model_id}"
            assert (model_dir / (model_id.split("/")[-1] + ".json")).exists(), f"{name}/{key}: missing {model_id}"
            assert variant.get("y", 0) in (0, 90, 180, 270)
        if name in WIDE_BLOCKS:
            assert len(variants) == 16, f"{name}: expected facing x part x wide states"
            for key, variant in variants.items():
                props = dict(part.split("=") for part in key.split(","))
                assert set(props) == {"facing", "part", "wide"}, f"{name}/{key}: wrong properties"
                assert variant["y"] == {"north": 0, "east": 90, "south": 180, "west": 270}[props["facing"]]
                if props["wide"] == "true":
                    expected = f"neonchassis:block/{name}_{'left' if props['part'] == 'foot' else 'right'}"
                else:
                    expected = f"neonchassis:block/{name}"
                assert variant["model"] == expected, f"{name}/{key}: {variant['model']} != {expected}"
        elif name == "pc_case":
            assert len(variants) == 4, f"{name}: expected four facing variants"
        elif name == "monitor":
            assert len(variants) >= 4, f"{name}: expected facing/OS variants"
        else:
            assert len(variants) == 1, f"{name}: expected one static decor variant"

    # Inventory icons remain high-resolution renders used by the custom console.
    item_model_dir = ASSETS / "models" / "item"
    for name in sorted(BLOCKS):
        model = load_json(item_model_dir / f"{name}.json")
        assert model["parent"] == "minecraft:item/generated", f"{name}: still using old model parent {model['parent']}"
        assert model["textures"]["layer0"] == f"neonchassis:item/{name}"
        check_png(ASSETS / "textures" / "item" / f"{name}.png", (128, 128), alpha_required=True)

    # Hardware parts are real 3D vanilla element models for hand rendering.
    item3d_count = 0
    max_item3d_faces = 0
    for name in sorted(PARTS):
        model = load_json(item_model_dir / f"{name}.json")
        assert model["parent"] == "minecraft:block/block", f"{name}: not a 3D item model"
        assert model["textures"]["all"] == f"neonchassis:item/{name}_3d"
        check_png(ASSETS / "textures" / "item" / f"{name}.png", (128, 128), alpha_required=True)
        atlas = Image.open(ASSETS / "textures" / "item" / f"{name}_3d.png").convert("RGBA")
        assert atlas.size == (256, 256) and atlas.getchannel("A").getextrema()[1] == 255
        elements = model["elements"]
        assert elements
        count = 0
        model_lo = [float("inf")] * 3
        model_hi = [float("-inf")] * 3
        for element in elements:
            for axis, (low, high) in enumerate(zip(element["from"], element["to"])):
                assert -16.0 <= low < high <= 32.0
                model_lo[axis] = min(model_lo[axis], low)
                model_hi[axis] = max(model_hi[axis], high)
            for face in element["faces"].values():
                uv = face["uv"]
                assert face["texture"] == "#all" and len(uv) == 4
                assert 0.0 <= uv[0] < uv[2] <= 16.0 and 0.0 <= uv[1] < uv[3] <= 16.0
                count += 1
        if name not in NAMED_CASES:
            # 1.6.1: every non-case hardware model is uniformly normalized by
            # tools/normalize_item_models.py to fill the 16-unit icon volume.
            spans = [model_hi[i] - model_lo[i] for i in range(3)]
            centres = [(model_hi[i] + model_lo[i]) / 2 for i in range(3)]
            assert abs(max(spans) - 16.0) <= 0.02, f"{name}: not normalized, spans {spans}"
            assert all(abs(c - 8.0) <= 0.02 for c in centres), f"{name}: not centered, centres {centres}"
            assert all(-0.02 <= lo and hi <= 16.02 for lo, hi in zip(model_lo, model_hi)), f"{name}: outside normalized cube {model_lo}..{model_hi}"
        max_item3d_faces = max(max_item3d_faces, count)
        item3d_count += 1
    assert max_item3d_faces < 2000, f"unexpectedly heavy 3D item model: {max_item3d_faces} faces"
    gui = Image.open(ASSETS / "textures" / "gui" / "assembly.png")
    assert gui.size == (420, 240)
    assert (item_model_dir / "os_modifier.json").exists()
    assert check_png(ASSETS / "textures" / "item" / "os_modifier.png", (16, 16), allow_rgb=True) is not None

    # Palette files must remain packed RGBA atlases.
    block_textures = list((ASSETS / "textures" / "block").glob("*.png"))
    assert len(block_textures) == len(BLOCKS)
    for path in block_textures:
        image = check_png(path, (256, 256))
        alpha = image.getchannel("A")
        assert alpha.getextrema()[1] == 255 and any(v == 255 for v in alpha.tobytes()), f"{path.name}: no opaque palette cells"

    credits = (ASSETS / "ASSET_CREDITS.txt").read_text(encoding="utf-8")
    for needle in ["vinish.dev", "CC BY 4.0", "Grab3D", "KayKit", "CC0 1.0"]:
        assert needle in credits, f"credits missing {needle}"
    for required in ["CC-BY-4.0.txt", "CC0-1.0.txt", "vinish.dev-CC-BY-4.0-summary.txt", "KayKit-Furniture-Bits-LICENSE.txt"]:
        assert (ASSETS / "licenses" / required).is_file(), f"missing bundled license {required}"

    print(f"VALIDATION_OK")
    print(f"  block models: {len(faces_by_model)} files ({len(BLOCKS)} logical blocks)")
    print(f"  voxel elements: {total_elements}, faces: {total_faces}, max per model: {max(faces_by_model.values())}")
    print(f"  blockstate files: {len(BLOCKS)}")
    print(f"  128x128 rendered inventory icons: {len(BLOCKS | PARTS)}")
    print(f"  3D vanilla hand models: {item3d_count} (max {max_item3d_faces} faces)")
    print(f"  original console background: {gui.size}")
    print(f"  256x256 mip-safe voxel palette textures: {len(block_textures)}")
    print(f"  os_modifier left untouched (16x16 placeholder)")


if __name__ == "__main__":
    main()
