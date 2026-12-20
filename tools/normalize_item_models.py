"""Normalize hand-held hardware item geometry so inventory icons are readable.

The 3D hardware models use vanilla block/block GUI display transforms. Before
1.6.1 many of them occupied only a tiny part of the 16-unit model cube (a CPU
was about 4.2 x 0.2 x 2.3 units), so they shrank to unrecognisable specks in
the hotbar / inventory. This bakes a uniform scale plus centering into the JSON
element coordinates, preserving each item's aspect ratio and UVs.

Target: longest axis = TARGET units, bounding-box center = (8, 8, 8).
Named PcCaseItem models are deliberately excluded: they are already large,
visually distinct towers with a different intentionally tall silhouette.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "src/main/resources/assets/neonchassis/models/item"
TARGET = 16.0
CENTRE = 8.0
NAMED_CASES = {
    "rog_hyperion", "rog_helios", "rog_mesh", "corsair_4000d",
    "lian_li_o11d", "fractal_north", "nzxt_h5_flow", "cooler_master_nr200p",
}


def bounds(elements: list[dict]) -> tuple[list[float], list[float]]:
    lo = [min(min(float(e["from"][i]), float(e["to"][i])) for e in elements) for i in range(3)]
    hi = [max(max(float(e["from"][i]), float(e["to"][i])) for e in elements) for i in range(3)]
    return lo, hi


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    check_only = "--check" in sys.argv
    failures = []
    changed = 0
    for path in sorted(MODELS.glob("*.json")):
        model = json.loads(path.read_text(encoding="utf-8"))
        if model.get("parent") != "minecraft:block/block" or path.stem in NAMED_CASES:
            continue
        elements = model.get("elements")
        if not elements:
            continue
        lo, hi = bounds(elements)
        extent = max(hi[i] - lo[i] for i in range(3))
        centres = [(lo[i] + hi[i]) / 2 for i in range(3)]
        if check_only:
            if abs(extent - TARGET) > 0.01 or any(abs(centres[i] - CENTRE) > 0.01 for i in range(3)):
                failures.append(f"{path.stem}: extent {extent:.4f}, centers {centres}")
            continue
        # Already normalized? Keep the file byte-for-byte stable.
        if abs(extent - TARGET) <= 0.005 and all(abs(c - CENTRE) <= 0.005 for c in centres):
            continue
        scale = TARGET / extent
        original_max = extent
        for element in elements:
            new_from, new_to = [], []
            for i in range(3):
                a = (float(element["from"][i]) - centres[i]) * scale + CENTRE
                b = (float(element["to"][i]) - centres[i]) * scale + CENTRE
                new_from.append(round(a, 5))
                new_to.append(round(b, 5))
            element["from"] = new_from
            element["to"] = new_to
        path.write_text(json.dumps(model, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        changed += 1
        print(f"{path.stem:24} {original_max:6.2f} -> {extent * scale:6.2f}  scale x{scale:.4f}")
    if check_only:
        if failures:
            raise SystemExit("UNNORMALIZED MODELS:\n" + "\n".join(failures))
        print("ALL_NON_CASE_HARDWARE_MODELS_NORMALIZED")
    else:
        print(f"normalized {changed} model files to longest extent {TARGET} centered at {CENTRE}")


if __name__ == "__main__":
    main()
