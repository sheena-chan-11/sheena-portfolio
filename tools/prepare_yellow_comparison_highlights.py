"""Sharpen the comparison annotations without changing the reference screenshots.

The original 4px teal rectangle is replaced by a 6px golden-yellow rectangle
within the same bounds. At the displayed 300px phone height, this is about 2px,
matching the other CSS-drawn comparison highlights.
"""
from pathlib import Path
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[1] / "public/assets"
GOLD = (170, 130, 0, 255)  # #aa8200
for name, top in (("program", 147), ("competitor", 255)):
    image = Image.open(ASSETS / f"ww-{name}-preview-transparent.png").convert("RGBA")
    # Verify the original four-pixel teal outline before replacing it.
    for y in range(top, top + 541):
        for x in range(2, 528):
            if x < 6 or x >= 524 or y < top + 4 or y >= top + 537:
                assert image.getpixel((x, y)) == (2, 195, 154, 255)
    ImageDraw.Draw(image).rectangle((2, top, 527, top + 540), outline=GOLD, width=6)
    image.save(ASSETS / f"ww-{name}-preview-yellow.png", optimize=True)
