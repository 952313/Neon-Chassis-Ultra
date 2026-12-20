"""Make a labelled contact sheet for fast visual asset triage."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--columns", type=int, default=3)
    parser.add_argument("--thumb-width", type=int, default=420)
    parser.add_argument("--thumb-height", type=int, default=300)
    parser.add_argument("--pattern", default="*")
    args = parser.parse_args()

    paths = sorted(args.source.rglob(args.pattern))
    paths = [
        p
        for p in paths
        if p.is_file() and p.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}
    ]
    if not paths:
        raise SystemExit("No images found")
    cell_w = args.thumb_width + 16
    cell_h = args.thumb_height + 38
    rows = (len(paths) + args.columns - 1) // args.columns
    sheet = Image.new("RGB", (cell_w * args.columns, cell_h * rows), "#24262b")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=15)
    for i, path in enumerate(paths):
        x = (i % args.columns) * cell_w
        y = (i // args.columns) * cell_h
        image = Image.open(path).convert("RGBA")
        bg = Image.new("RGBA", image.size, "#f4f4f4")
        bg.alpha_composite(image)
        thumb = ImageOps.contain(bg.convert("RGB"), (args.thumb_width, args.thumb_height))
        sheet.paste(thumb, (x + 8 + (args.thumb_width - thumb.width) // 2, y + 8))
        draw.text((x + 10, y + args.thumb_height + 12), path.stem, fill="white", font=font)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    print(f"{args.output}: {len(paths)} images, {sheet.size}")


if __name__ == "__main__":
    main()
