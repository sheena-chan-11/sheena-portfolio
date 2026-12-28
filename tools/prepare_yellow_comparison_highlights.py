"""Recolor only the existing annotation rectangles on the comparison screenshots."""
from pathlib import Path
from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / "public/assets"
for name, top in (("program", 147), ("competitor", 255)):
    image = Image.open(ASSETS / f"ww-{name}-preview-transparent.png").convert("RGBA")
    for y in range(top, top + 541):
        for x in range(2, 528):
            if x < 6 or x >= 524 or y < top + 4 or y >= top + 537:
                assert image.getpixel((x, y)) == (2, 195, 154, 255)
                image.putpixel((x, y), (230, 183, 37, 255))
    image.save(ASSETS / f"ww-{name}-preview-yellow.png", optimize=True)
