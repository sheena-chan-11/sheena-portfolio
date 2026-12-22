"""Annotate the genuine Step by Step menu-bar detail without changing its crop.

Run from the repository root with Pillow installed:
    .venv/bin/python tools/annotate_step_menu_timer.py

All coordinates are in the original 1743 x 1087 detail image. Its countdown
(robot and "Next Break · in 45 mins") occupies approximately x=456..808,
y=9..57; Wi-Fi starts at x=842. The arrow ends at (632, 88), directly below
the countdown, with a clear gap below the menu bar (y=64). No UI is covered.
The original detail and full-screen link target are never modified.
"""

from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "public/assets/step-by-step-testing-02-after-detail.webp"
OUTPUT = ROOT / "public/assets/step-by-step-testing-02-after-detail-annotated.webp"
SIZE = (1743, 1087)
SCALE = 3
PURPLE = "#7550ff"


def curve():
    """Cubic Bézier: a quiet curved tail leading up to the timer's center."""
    points = ((424, 248), (544, 248), (632, 202), (632, 88))
    return [
        tuple(
            sum(
                weight * point[axis]
                for weight, point in zip(
                    ((1 - t) ** 3, 3 * (1 - t) ** 2 * t,
                     3 * (1 - t) * t * t, t ** 3),
                    points,
                )
            )
            for axis in (0, 1)
        )
        for t in (step / 120 for step in range(121))
    ]


def main():
    image = Image.open(SOURCE).convert("RGBA")
    if image.size != SIZE:
        raise ValueError(f"Expected {SIZE}, got {image.size}; recheck arrow placement")
    overlay = Image.new("RGBA", (SIZE[0] * SCALE, SIZE[1] * SCALE))
    draw = ImageDraw.Draw(overlay)
    paths = (curve(), [(603, 128), (632, 88), (661, 128)])
    # 22px white keyline and 12px purple core remain visible at the page's
    # ~550px desktop and ~340px mobile display widths. Supersample only the
    # transparent annotation, leaving the source screenshot at native size.
    for color, width in (("white", 22), (PURPLE, 12)):
        for path in paths:
            scaled = [(x * SCALE, y * SCALE) for x, y in path]
            draw.line(scaled, fill=color, width=width * SCALE, joint="curve")
            radius = width * SCALE / 2
            for x, y in scaled:
                draw.ellipse(
                    (x - radius, y - radius, x + radius, y + radius),
                    fill=color,
                )
    overlay = overlay.resize(SIZE, Image.Resampling.LANCZOS)
    image = Image.alpha_composite(image, overlay).convert("RGB")
    image.save(OUTPUT, "WEBP", quality=92, method=6)
    digest = sha256(OUTPUT.read_bytes()).hexdigest()
    print(f"{OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} bytes)")
    print(f"Version: {digest[:12]}")


if __name__ == "__main__":
    main()
