from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "src" / "main" / "resources" / "assets" / "neonchassis"


def main() -> None:
    for folder in ("block", "item"):
        print(f"--- {folder} ---")
        for path in sorted((ASSETS / "textures" / folder).glob("*.png")):
            image = Image.open(path).convert("RGBA")
            colors = image.getcolors(maxcolors=100_000)
            color_count = len(colors) if colors else ">100000"
            print(
                f"{path.name:28} {image.width}x{image.height} "
                f"{path.stat().st_size:4} bytes colors={color_count} "
                f"pixel00={image.getpixel((0, 0))}"
            )


if __name__ == "__main__":
    main()
