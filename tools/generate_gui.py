"""Generate an original dark-neon assembly console background (not TaCZ assets)."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/main/resources/assets/neonchassis/textures/gui/assembly.png"
W, H = 420, 240


def rounded_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def main() -> None:
    image = Image.new("RGBA", (W, H))
    pixels = image.load()
    for y in range(H):
        for x in range(W):
            # Graphite blue vertical gradient with a faint red bias near the top-right.
            t = y / (H - 1)
            r = int(7 + 5 * t + 5 * (x / W) * (1 - t))
            g = int(12 + 8 * t)
            b = int(20 + 10 * t)
            if (x + y) % 4 == 0 and 24 < y < 230:
                r += 2
                g += 5
                b += 7
            pixels[x, y] = (r, g, b, 255)
    draw = ImageDraw.Draw(image)

    # Soft cyan / amber edge lighting.
    glow = rounded_layer()
    gd = ImageDraw.Draw(glow)
    gd.line((8, 23, 160, 23), fill=(16, 185, 205, 180), width=2)
    gd.line((270, 23, 412, 23), fill=(244, 88, 60, 150), width=2)
    gd.ellipse((-40, -50, 125, 90), fill=(12, 180, 210, 40))
    gd.ellipse((300, -70, 470, 65), fill=(255, 70, 55, 38))
    image = Image.alpha_composite(image, glow.filter(ImageFilter.GaussianBlur(16)))
    draw = ImageDraw.Draw(image)

    # Header strip.
    draw.rectangle((1, 1, W - 2, 23), fill=(9, 16, 26, 235))
    draw.line((1, 23, W - 2, 23), fill=(32, 105, 124, 220))
    draw.line((12, 3, 58, 3), fill=(255, 115, 48, 255), width=2)

    # Three inset cards.
    for box, outline in [
        ((7, 27, 174, 143), (29, 67, 84, 230)),
        ((181, 27, 413, 136), (28, 76, 96, 235)),
        ((181, 142, 413, 233), (42, 61, 82, 235)),
    ]:
        draw.rounded_rectangle(box, radius=5, fill=(11, 18, 29, 232), outline=outline, width=1)
    # Accent stripes.
    draw.rounded_rectangle((8, 31, 11, 138), radius=1, fill=(255, 101, 44, 255))
    draw.rounded_rectangle((182, 32, 185, 130), radius=1, fill=(35, 198, 221, 255))
    for i in range(8):
        x = 300 + i * 12
        draw.line((x, 9, x + 8, 17), fill=(30, 91, 110, 180), width=1)

    # Subtle border + corner brackets.
    draw.rounded_rectangle((0, 0, W - 1, H - 1), radius=8, outline=(59, 113, 132, 220), width=1)
    for sx, sy, dx, dy in [(3, 3, 1, 1), (W - 4, 3, -1, 1), (3, H - 4, 1, -1), (W - 4, H - 4, -1, -1)]:
        draw.line((sx, sy, sx + dx * 13, sy), fill=(255, 112, 56, 240), width=2)
        draw.line((sx, sy, sx, sy + dy * 13), fill=(255, 112, 56, 240), width=2)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(OUT, optimize=True)
    print(f"{OUT}: {W}x{H}, {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
