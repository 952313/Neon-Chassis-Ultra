from collections import Counter
from pathlib import Path
import sys

from PIL import Image

for arg in sys.argv[1:]:
    path = Path(arg)
    image = Image.open(path).convert("RGBA")
    hsv = image.convert("HSV")
    bins = Counter()
    for (h, s, v), a in zip(hsv.getdata(), image.getdata()):
        if a[3] > 128 and s > 55 and v > 45:
            bins[round(h * 360 / 255 / 10) * 10] += 1
    print(path.name, "transparent", sum(a[3] == 0 for a in image.getdata()), "top hues:", bins.most_common(10))
