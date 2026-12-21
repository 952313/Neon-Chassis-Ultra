"""Resize every placed Neon Chassis furniture model to a usable Minecraft scale.

1.6.x initially kept one real-world metric scale (7.2 model pixels per metre).
That made a fridge only ~4x11 pixels and a coffee machine ~2x2.5 pixels inside a
16x16 block. This tool enlarges the placed geometry without touching item icons.

Four wide pieces (assembly bench, gaming desk, sofa, dining table) become true
two-block structures: the enlarged model is cut at its symmetry plane into
`_left` and `_right` models. The original model file is kept as a scaled
single-block *legacy* form for worlds saved with the old block state (the
block's new WIDE property defaults to false).

The tool is intentionally geometry-only: it preserves face textures and UV
palette patches. Cut faces that would be buried between the two halves are
removed; U ranges on the surviving top/bottom/front/back faces are clipped
proportionally. The original voxel colours are palette samples, so clipping UV
does not change their solid colour.

Run from a checkout that still has the pre-1.6.3 original models (or pass a
source directory containing the 23 originals). If half models already exist
and the original file is already a scaled legacy form, the tool is a no-op.
"""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BLOCK_MODELS = ROOT / "src/main/resources/assets/neonchassis/models/block"
BLOCKSTATES = ROOT / "src/main/resources/assets/neonchassis/blockstates"

# name -> (width X, height Y, depth Z, legacy single-block fallback W,H,D)
WIDE: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "assembly_bench": ((25.3, 15.2, 12.7), (15.5, 12.0, 12.8)),
    "gaming_desk": ((31.5, 14.8, 15.8), (15.5, 10.0, 13.0)),
    "sofa": ((31.0, 11.2, 13.3), (15.5, 10.0, 13.0)),
    "dining_table": ((28.2, 13.2, 15.9), (15.5, 10.5, 14.0)),
}

# All remaining placed blocks stay a single cell, but now fill it sensibly.
# Most are uniform enlargements; tall narrow pieces get extra X/Z width so a
# fridge/wardrobe/bookcase reads as furniture rather than a tiny toy.
SINGLE: dict[str, tuple[float, float, float]] = {
    "bed": (15.2, 9.5, 15.5),
    "bookshelf": (12.8, 15.3, 4.3),
    "floor_lamp": (4.6, 15.5, 5.6),
    "plant": (15.4, 14.8, 14.8),
    "rug": (15.5, 1.1, 14.0),
    "chair": (8.0, 15.2, 8.3),
    "wardrobe": (12.8, 15.3, 8.8),
    "wall_clock": (12.5, 12.5, 1.8),
    "fridge": (11.5, 15.5, 12.0),
    "tv": (15.5, 13.1, 4.4),
    "microwave": (15.5, 8.9, 13.1),
    "washer": (10.5, 15.0, 11.5),
    "coffee_machine": (9.4, 13.3, 15.5),
    "air_conditioner": (15.5, 15.5, 7.0),
    "keyboard": (15.5, 1.9, 9.2),
    "mouse": (6.0, 3.0, 10.5),
    "headset": (10.5, 11.8, 5.5),
    "monitor": (14.0, 11.2, 4.2),
    "pc_case": (7.75, 15.5, 14.8),
}

assert set(WIDE).isdisjoint(SINGLE)
assert len(WIDE) + len(SINGLE) == 23


def bounds(elements: list[dict[str, Any]]) -> tuple[list[float], list[float]]:
    lo = [min(min(float(e["from"][i]), float(e["to"][i])) for e in elements) for i in range(3)]
    hi = [max(max(float(e["from"][i]), float(e["to"][i])) for e in elements) for i in range(3)]
    return lo, hi


def extents(elements: list[dict[str, Any]]) -> list[float]:
    lo, hi = bounds(elements)
    return [hi[i] - lo[i] for i in range(3)]


def near_extent(elements: list[dict[str, Any]], target: tuple[float, float, float], tolerance: float = 0.025) -> bool:
    got = extents(elements)
    return all(abs(got[i] - target[i]) <= tolerance for i in range(3))


def transform(
    elements: list[dict[str, Any]],
    original_lo: list[float],
    original_hi: list[float],
    target: tuple[float, float, float],
    *,
    half: str | None = None,
) -> list[dict[str, Any]]:
    """Scale about the original bounds into a single block or a wide half.

    Wide full models are centred at local X=16; left keeps 0..16, right is
    shifted to 0..16 for its adjacent block.
    """
    old_ext = [original_hi[i] - original_lo[i] for i in range(3)]
    scale = [target[i] / old_ext[i] for i in range(3)]
    cx = (original_lo[0] + original_hi[0]) / 2.0
    cz = (original_lo[2] + original_hi[2]) / 2.0
    out: list[dict[str, Any]] = []
    for source in elements:
        element = deepcopy(source)
        new_from = []
        new_to = []
        for axis in range(3):
            def mapped(value: float) -> float:
                v = float(value)
                if half is not None and axis == 0:
                    x = 16.0 + (v - cx) * scale[0]
                    return x if half == "left" else x - 16.0
                if axis == 0:
                    return 8.0 + (v - cx) * scale[0]
                if axis == 1:
                    return (v - original_lo[1]) * scale[1]
                return 8.0 + (v - cz) * scale[2]

            new_from.append(round(mapped(element["from"][axis]), 5))
            new_to.append(round(mapped(element["to"][axis]), 5))
        element["from"] = new_from
        element["to"] = new_to
        out.append(element)
    lo, hi = bounds(out)
    assert all(-0.00002 <= lo[i] < hi[i] <= 16.00002 for i in range(3)), (target, half, lo, hi)
    return out


def clip_uv(face: dict[str, Any], fraction_a: float, fraction_b: float) -> None:
    """Keep the U sub-range of a paletted top/bottom/front/back face."""
    u0, v0, u1, v1 = (float(v) for v in face["uv"])
    face["uv"] = [
        round(u0 + (u1 - u0) * fraction_a, 5),
        round(v0, 5),
        round(u0 + (u1 - u0) * fraction_b, 5),
        round(v1, 5),
    ]


X_SPANNING_FACES = {"up", "down", "north", "south"}


def split_half(element: dict[str, Any], split: float) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return the left/right portions of an element crossing the centre plane."""
    lo = float(element["from"][0])
    hi = float(element["to"][0])
    assert lo < split < hi
    fraction = (split - lo) / (hi - lo)
    left = deepcopy(element)
    right = deepcopy(element)
    left["to"][0] = split
    right["from"][0] = split
    # The cut faces are internal to the assembled wide object.
    left["faces"].pop("east", None)
    right["faces"].pop("west", None)
    for face_name, face in left["faces"].items():
        if face_name in X_SPANNING_FACES:
            clip_uv(face, 0.0, fraction)
    for face_name, face in right["faces"].items():
        if face_name in X_SPANNING_FACES:
            clip_uv(face, fraction, 1.0)
    if not left["faces"]:
        left = None
    if not right["faces"]:
        right = None
    return left, right


def write_model(path: Path, base: dict[str, Any], elements: list[dict[str, Any]]) -> None:
    model = {
        "parent": base["parent"],
        "textures": deepcopy(base["textures"]),
        "elements": elements,
    }
    path.write_text(json.dumps(model, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")


def wide_blockstate(name: str) -> dict[str, Any]:
    """All facing/part/wide states; legacy wide=false uses the single-block model."""
    variants: dict[str, Any] = {}
    for facing, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        for part in ("foot", "head"):
            for wide in (False, True):
                if wide:
                    model = f"{name}_left" if part == "foot" else f"{name}_right"
                else:
                    model = name
                variants[f"facing={facing},part={part},wide={str(wide).lower()}"] = {
                    "model": f"neonchassis:block/{model}", "y": y,
                }
    return {"variants": variants}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    check_only = "--check" in sys.argv
    source_arg = None
    if "--source-dir" in sys.argv:
        source_arg = sys.argv[sys.argv.index("--source-dir") + 1]
    source_dir = Path(source_arg) if source_arg else BLOCK_MODELS
    failures = []
    single_done = 0
    wide_done = 0
    for name, target in SINGLE.items():
        path = BLOCK_MODELS / f"{name}.json"
        model = json.loads((source_dir / f"{name}.json").read_text(encoding="utf-8"))
        if check_only:
            if not near_extent(model["elements"], target):
                failures.append(f"{name}: {extents(model['elements'])} != {target}")
            continue
        if source_dir == BLOCK_MODELS and near_extent(model["elements"], target):
            # Already processed in place; do not scale the target a second time.
            continue
        lo, hi = bounds(model["elements"])
        elements = transform(model["elements"], lo, hi, target)
        write_model(path, model, elements)
        single_done += 1
        print(f"SINGLE {name:18} {lo} .. {hi} -> {target}")
    for name, (wide_target, legacy_target) in WIDE.items():
        path = BLOCK_MODELS / f"{name}.json"
        left_path = BLOCK_MODELS / f"{name}_left.json"
        right_path = BLOCK_MODELS / f"{name}_right.json"
        if check_only:
            for p, target in ((path, legacy_target),):
                if not p.exists():
                    failures.append(f"{p.name}: missing")
                elif not near_extent(json.loads(p.read_text(encoding="utf-8"))["elements"], target):
                    failures.append(f"{p.name}: {extents(json.loads(p.read_text(encoding='utf-8'))['elements'])} != {target}")
            half_extents = []
            for p in (left_path, right_path):
                if not p.exists():
                    failures.append(f"{p.name}: missing")
                    continue
                half_elements = json.loads(p.read_text(encoding="utf-8"))["elements"]
                half_extents.append(extents(half_elements))
                lo, hi = bounds(half_elements)
                if abs(half_extents[-1][0] - wide_target[0] / 2) > 0.025 or any(
                        half_extents[-1][i] > wide_target[i] + 0.025 for i in (1, 2)) or any(
                        v < -0.00002 or v > 16.00002 for v in (*lo, *hi)):
                    failures.append(f"{p.name}: bad half geometry ext={half_extents[-1]} bounds={lo}..{hi}")
            if len(half_extents) == 2 and any(abs(max(h[i] for h in half_extents) - wide_target[i]) > 0.025 for i in (1, 2)):
                failures.append(f"{name}: combined halves do not span the full target height/depth")
            state_path = BLOCKSTATES / f"{name}.json"
            if not state_path.exists() or json.loads(state_path.read_text(encoding="utf-8")) != wide_blockstate(name):
                failures.append(f"{state_path.name}: blockstate is not the expected 16 wide/legacy variants")
            continue
        source = json.loads((source_dir / f"{name}.json").read_text(encoding="utf-8"))
        if (source_dir == BLOCK_MODELS and left_path.is_file() and right_path.is_file()
                and near_extent(source["elements"], legacy_target)
                and BLOCKSTATES.joinpath(f"{name}.json").is_file()
                and json.loads(BLOCKSTATES.joinpath(f"{name}.json").read_text(encoding="utf-8")) == wide_blockstate(name)):
            continue
        lo, hi = bounds(source["elements"])
        split = (lo[0] + hi[0]) / 2.0
        left_elements: list[dict[str, Any]] = []
        right_elements: list[dict[str, Any]] = []
        for element in source["elements"]:
            ex_lo, ex_hi = float(element["from"][0]), float(element["to"][0])
            if ex_hi <= split + 1e-9:
                left_elements.append(deepcopy(element))
            elif ex_lo >= split - 1e-9:
                right_elements.append(deepcopy(element))
            else:
                left, right = split_half(element, split)
                if left is not None:
                    left_elements.append(left)
                if right is not None:
                    right_elements.append(right)
        # Both halves use the same full-object scale and centre. left stays in
        # 0..16; right is shifted -16 for the adjacent block.
        write_model(left_path, source, transform(left_elements, lo, hi, wide_target, half="left"))
        write_model(right_path, source, transform(right_elements, lo, hi, wide_target, half="right"))
        # Old worlds have WIDE=false and no stored companion; keep a readable
        # single-block fallback instead of leaving them as the old tiny models.
        write_model(path, source, transform(source["elements"], lo, hi, legacy_target))
        (BLOCKSTATES / f"{name}.json").write_text(
            json.dumps(wide_blockstate(name), separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        wide_done += 1
        print(f"WIDE   {name:18} {wide_target}; legacy fallback {legacy_target}; elements {len(source['elements'])} -> L{len(left_elements)}/R{len(right_elements)}")
    if check_only:
        if failures:
            raise SystemExit("PLACED MODEL SIZE FAILURES:\n" + "\n".join(failures))
        print("ALL_23_PLACED_MODEL_TARGETS_OK")
    else:
        if single_done == 0 and wide_done == 0:
            print("Placed models already processed; nothing changed.")
        else:
            print(f"Resized {single_done} single-block models; generated {wide_done}x2 wide halves + {wide_done} legacy fallbacks.")


if __name__ == "__main__":
    main()
