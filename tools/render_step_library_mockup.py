"""Reproduce the Step by Step scene composites (Pillow and ffmpeg).

The supplied scene stays intact: only its placeholder display is replaced,
and the owner's physical companion is seated on the existing upper bezel.
All coordinates below refer to the original 1792 x 1008 scene.
"""

from collections import deque
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "content/sources"
OUTPUT = ROOT / "public/assets"
LANCZOS = Image.Resampling.LANCZOS
SCALE = 2  # Antialias the fitted display and the physical companion.
SOURCE_SIZE = (1792, 1008)
DISPLAY = ((460.5, 157), (1294, 158.3), (1294, 704.5), (460.5, 707.5))


def perspective_coefficients(destination, source):
    """Solve the output-to-input homography, without a NumPy dependency."""
    rows = []
    for (x, y), (u, v) in zip(destination, source):
        rows.extend((
            [x, y, 1, 0, 0, 0, -u * x, -u * y, u],
            [0, 0, 0, x, y, 1, -v * x, -v * y, v],
        ))
    for column in range(8):
        pivot = max(range(column, 8), key=lambda row: abs(rows[row][column]))
        rows[column], rows[pivot] = rows[pivot], rows[column]
        divisor = rows[column][column]
        rows[column] = [value / divisor for value in rows[column]]
        for row in range(8):
            if row != column:
                multiple = rows[row][column]
                rows[row] = [
                    a - multiple * b for a, b in zip(rows[row], rows[column])
                ]
    return tuple(row[-1] for row in rows)


def dashboard():
    """Use the owner's actual dashboard, not the generated scene's UI."""
    frame = subprocess.run(
        [
            "ffmpeg", "-loglevel", "error", "-ss", "2.8",
            "-i", str(OUTPUT / "step-by-step-walkthrough.mp4"),
            "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-",
        ],
        check=True, stdout=subprocess.PIPE,
    ).stdout
    app = Image.open(BytesIO(frame)).crop((210, 112, 1390, 872)).convert("RGBA")
    # The video shows a rounded app window over blue desktop pixels. Remove
    # only that exterior desktop, rather than bringing blue corners along.
    app_mask = Image.new("L", app.size)
    ImageDraw.Draw(app_mask).rounded_rectangle(
        (0, 0, app.width - 1, app.height - 1), radius=31, fill=255
    )
    app.putalpha(app_mask)
    # Contain the complete dashboard with equal top/bottom matting. Resizing
    # both axes by the same factor preserves text and the app's proportions.
    width, height = 1668, 1100
    app = app.resize((width, round(width * app.height / app.width)), LANCZOS)
    screen = Image.new("RGB", (width, height), (245, 244, 248))
    ImageDraw.Draw(screen).rectangle(
        (0, 0, round(width * 219 / 1180), height), fill=(255, 255, 255)
    )
    screen.paste(app, (0, (height - app.height) // 2), app)
    return screen.convert("RGBA")


def companion():
    robot = Image.open(SOURCES / "step-by-step-figma-companion.png").convert("RGBA")
    alpha = robot.getchannel("A")
    draw = ImageDraw.Draw(alpha)
    # Remove detached motion marks only, never repaint the supplied body.
    for box in ((230, 50, 337, 182), (154, 126, 282, 237), (126, 228, 254, 312)):
        draw.rectangle(box, fill=0)
    binary = alpha.point(lambda value: 255 if value >= 90 else 0)
    pixels = binary.load()
    seen = {(650, 650)}
    queue = deque(seen)
    while queue:
        x, y = queue.popleft()
        for xx, yy in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if (0 <= xx < robot.width and 0 <= yy < robot.height
                    and (xx, yy) not in seen and pixels[xx, yy]):
                seen.add((xx, yy))
                queue.append((xx, yy))
    keep = Image.new("L", robot.size)
    pixels = keep.load()
    for x, y in seen:
        pixels[x, y] = 255
    alpha = ImageChops.multiply(alpha, keep.filter(ImageFilter.MaxFilter(5)))
    robot.putalpha(alpha)
    robot = robot.crop(alpha.getbbox())
    return ImageEnhance.Color(robot).enhance(0.92)


def ellipse(image, box, blur, opacity):
    shadow = Image.new("RGBA", image.size)
    ImageDraw.Draw(shadow).ellipse(
        tuple(round(value * SCALE) for value in box), fill=(25, 19, 24, opacity)
    )
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(blur * SCALE)))


def compose_scene():
    photo = Image.open(SOURCES / "step-by-step-grok-scene.png").convert("RGB")
    if photo.size != SOURCE_SIZE:
        raise ValueError(f"Expected scene {SOURCE_SIZE}, got {photo.size}")
    scene = photo.resize(tuple(value * SCALE for value in photo.size), LANCZOS).convert("RGBA")
    screen = dashboard()
    destination = tuple((x * SCALE, y * SCALE) for x, y in DISPLAY)
    source = ((0, 0), (screen.width, 0), screen.size, (0, screen.height))
    fitted = screen.transform(
        scene.size, Image.Transform.PERSPECTIVE,
        perspective_coefficients(destination, source),
        resample=Image.Resampling.BICUBIC,
    )
    # Cover every old placeholder pixel while preserving the original bezel.
    mask = Image.new("L", scene.size)
    ImageDraw.Draw(mask).polygon(destination, fill=255)
    fitted.putalpha(mask)
    scene.alpha_composite(fitted)

    robot = companion()
    height = 110 * SCALE
    robot = robot.resize((round(height * robot.width / robot.height), height), LANCZOS)
    x = round(1111 * SCALE - robot.width / 2)
    y = 140 * SCALE - robot.height
    # Lid begins at y=132: feet overlap its front by eight pixels, wholly
    # inside the black bezel and above all meaningful dashboard text.
    ellipse(scene, (1081, 132, 1143, 145), 2.6, 90)
    ellipse(scene, (1088, 137, 1107, 142), 0.8, 130)
    ellipse(scene, (1114, 137, 1135, 142), 0.8, 130)
    scene.alpha_composite(robot, (x, y))
    return scene.convert("RGB")


def portrait(scene, size):
    """Keep the complete MacBook, with softly extended scene above and below.

    The middle is one undistorted crop of the same finished hero. The blurred
    regions are decorative extensions, not new scenery.
    """
    width, height = size
    # Retains both edges of the laptop base (x=326..1430).
    crop = scene.crop((250 * SCALE, 0, 1506 * SCALE, 1008 * SCALE))
    sharp = crop.resize((width, round(width * crop.height / crop.width)), LANCZOS)
    top = round((height - sharp.height) * 0.50)
    bottom = height - top - sharp.height
    # Extend only the outer bookshelf/table pixels, not the laptop itself:
    # this avoids giant duplicated display/keyboard ghosts in the backdrop.
    background = Image.new("RGB", size)
    upper = sharp.crop((0, 0, width, 20)).resize(
        (width, top + 24), Image.Resampling.BICUBIC
    ).filter(ImageFilter.GaussianBlur(22))
    lower = sharp.crop((0, sharp.height - 45, width, sharp.height)).resize(
        (width, bottom + 60), Image.Resampling.BICUBIC
    ).filter(ImageFilter.GaussianBlur(22))
    background.paste(upper, (0, 0))
    background.paste(lower, (0, top + sharp.height - 60))
    # Feather only the unimportant bookshelf/table edges into the extension.
    # The entire companion and device remain at full opacity.
    alpha = Image.new("L", sharp.size, 255)
    draw = ImageDraw.Draw(alpha)
    feather_top = round(width * 0.020)
    feather_bottom = round(width * 0.045)
    for y in range(feather_top):
        draw.line((0, y, width, y), fill=round(255 * y / feather_top))
    for y in range(feather_bottom):
        draw.line(
            (0, sharp.height - 1 - y, width, sharp.height - 1 - y),
            fill=round(255 * y / feather_bottom),
        )
    background.paste(sharp, (0, top), alpha)
    return background


def bookshelf_thumbnail(scene, size):
    """Extend the thumbnail with real shelf/desk pixels from the supplied scene.

    The full device and companion are one undistorted crop, at the same scale
    and position as the previous thumbnail. Clean book bays are cloned above
    it, aligned with the existing uprights. No display, keyboard, companion,
    lamp or open-book pixels are used as extension material.
    """
    width, height = size
    photo = Image.open(SOURCES / "step-by-step-grok-scene.png").convert("RGB")
    crop = scene.crop((250 * SCALE, 0, 1506 * SCALE, 1008 * SCALE))
    sharp = crop.resize((width, round(width * crop.height / crop.width)), LANCZOS)
    top = round((height - sharp.height) * 0.50)
    scale = width / 1256

    background = Image.new("RGB", size)
    # Only the plain wall and timber uprights use the top-edge continuation.
    # The book bays below cover every stretched book pixel in that edge.
    uprights = photo.crop((250, 0, 1506, 1)).resize((width, top), LANCZOS)
    background.paste(uprights, (0, 0))
    background.paste(sharp, (0, top))

    # Coordinates are relative to the original x=250 crop. The center/right
    # bays' shelves sit higher in the original scene, so their cloned rows
    # finish at those existing shelf boards, not at one artificial seam.
    bays = ((-250, 14, -80), (50, 454, -80),
            (498, 823, 22), (862, 1078, 23))
    for bay, (left, right, bottom) in enumerate(bays):
        x = round(left * scale)
        bay_width = round(right * scale) - x
        row_height = round(292 * scale)
        for row in range(2):
            # Alternate two genuinely different source rows and their order,
            # rather than making an obvious repeated wallpaper pattern.
            box = (0, 0, 264, 243) if (
                bay == 2 or (bay == 1 and row == 0)
            ) else (0, 243, 264, 535)
            books = photo.crop(box)
            if (bay + row) % 2:
                books = books.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            books = books.resize((bay_width, row_height), LANCZOS)
            y = top + round((bottom - 292 * (2 - row)) * scale)
            alpha = Image.new("L", books.size, 255)
            if row == 1 and bottom > 0:
                # This overlap is only the original upper shelf board. It
                # ends at y=23; the companion begins at y=30 and is untouched.
                feather = round(20 * scale)
                draw = ImageDraw.Draw(alpha)
                for offset in range(feather):
                    draw.line(
                        (0, row_height - feather + offset,
                         bay_width, row_height - feather + offset),
                        fill=round(255 * (feather - 1 - offset) / (feather - 1)),
                    )
            background.paste(books, (x, y), alpha)

    # Use a single, clean desk-grain patch, not repeated bottom-edge strips.
    # A small rotation continues the source grain's diagonal direction. The
    # blend starts below the complete MacBook and its existing contact shadow.
    desk_top = top + round(962 * scale)
    border = round(150 * scale)
    desk_height = height - desk_top
    desk = photo.crop((1440, 748, 1792, 1008)).resize(
        (width + 2 * border, desk_height + 2 * border), LANCZOS
    ).rotate(8, resample=Image.Resampling.BICUBIC).crop(
        (border, border, width + border, desk_height + border)
    )
    alpha = Image.new("L", desk.size, 255)
    draw = ImageDraw.Draw(alpha)
    feather = round(42 * scale)
    for y in range(feather):
        draw.line((0, y, width, y), fill=round(255 * y / feather))
    background.paste(desk, (0, desk_top), alpha)
    return background


def main():
    scene = compose_scene()
    # Match the supplied 16:9 scene, preserving all four original edges.
    hero = scene.resize((2400, 1350), LANCZOS)
    hero.save(OUTPUT / "step-by-step-hero.webp", quality=93, method=6)
    hero.save(OUTPUT / "step-by-step-hero.jpg", quality=95, subsampling=0, optimize=True)
    hero.resize((1600, 900), LANCZOS).save(
        OUTPUT / "step-by-step-hero-1600.webp", quality=92, method=6
    )
    mobile = portrait(scene, (1200, 1392))
    mobile.save(OUTPUT / "step-by-step-hero-mobile.webp", quality=93, method=6)
    thumbnail = bookshelf_thumbnail(scene, (1200, 1712))
    thumbnail.save(
        OUTPUT / "step-by-step-thumbnail.jpg", quality=95, subsampling=0, optimize=True
    )
    thumbnail.resize((600, 856), LANCZOS).save(
        OUTPUT / "step-by-step-thumbnail-600.jpg",
        quality=93, subsampling=0, optimize=True,
    )
    print("Rendered six assets. Hero: 2400x1350 / 1600x900 (16:9).")


if __name__ == "__main__":
    main()
