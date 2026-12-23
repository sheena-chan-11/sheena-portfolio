"""Render full-width hero images for the SARINC and Women's Wilderness case studies.

The original mockups are portrait photos. To fill a 16:9 hero without
stretching them, the scene is scaled to the hero height and the sides are
extended with a mirrored, heavily blurred copy of the photo (an out-of-focus
continuation of the same backdrop), then feathered into the sharp centre.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "public/assets"
W, H = 2400, 1350           # same canvas as Step by Step
FEATHER = 28                # px of overlap between the sharp scene and its extended backdrop
MW, MH = 1200, 1392         # same mobile canvas as Step by Step

DECOR_FEATHER = 60
FULL_SCENE = True          # use the complete wide scene with the real screen dropped in
KEEP_DECOR = True          # Women's Wilderness: keep the original desk decoration
SOURCES = {
    # slug: (source png, desktop crop box, mobile crop box, backdrop blur, feather)
    "sarinc": ("42624f67082a0fe4c638.png", (0, 540, 1920, 2520), (330, 600, 1650, 2380), 150, 320),
    "womens-wilderness": ("ww-mockup-2.png", None, None, 0, 0),
}


def extend(crop, width, height, blur, feather):
    """Scale `crop` to `height`, then extend to `width` with a mirrored blurred backdrop."""
    scale = height / crop.height
    scene = crop.resize((round(crop.width * scale), height), Image.LANCZOS)
    pad = (width - scene.width) // 2
    if pad <= 0:
        return scene.resize((width, height), Image.LANCZOS)
    mirrored = Image.new("RGB", (width, height))
    mirrored.paste(scene, (pad, 0))
    left = ImageOps.mirror(scene.crop((0, 0, min(pad, scene.width), height)))
    right = ImageOps.mirror(scene.crop((scene.width - min(pad, scene.width), 0, scene.width, height)))
    mirrored.paste(left, (pad - left.width, 0))
    mirrored.paste(right, (pad + scene.width, 0))
    # Fill any remaining sliver with edge colour so blur never samples black.
    soft = mirrored.filter(ImageFilter.GaussianBlur(blur))
    mask = Image.new("L", (width, height), 0)
    px = mask.load()
    x0, x1 = pad, pad + scene.width
    for x in range(x0, x1):
        a = min(1.0, (x - x0) / feather, (x1 - 1 - x) / feather)
        v = round(255 * max(0.0, a))
        for y in range(height):
            px[x, y] = v
    canvas = soft.copy()
    sharp = Image.new("RGB", (width, height))
    sharp.paste(scene, (pad, 0))
    canvas.paste(sharp, (0, 0), mask)
    return canvas


def womens_wilderness_scene(img, pad=520, keep_decor=False):
    """Wide, clean desk scene: iMac + phone kept sharp, side clutter replaced.

    The portrait photo has a succulent and book on the left and a plant and
    mouse on the right. Those are painted out with the wall/desk colour sampled
    row by row, and the wall and desk are extended sideways.
    """
    sw, sh = img.size
    px = img.load()
    desk_top = 2095                      # wall -> desk surface row
    left, right = 118, 1727              # sharp iMac span (bezel edges 146..1728)
    if keep_decor:
        left, right = 0, sw              # keep the whole photo, decoration included

    def row_mean(y, x0, x1):
        vals = [px[x, y] for x in range(x0, x1)]
        return tuple(round(sum(v[i] for v in vals) / len(vals)) for i in range(3))

    # Wall colour per row from clean columns left of the iMac (above the
    # succulent), held constant below it; smoothed so no streaks appear.
    def smooth(rows, r):
        out = []
        for y in range(len(rows)):
            seg = rows[max(0, y - r): y + r + 1]
            out.append(tuple(round(sum(c[i] for c in seg) / len(seg)) for i in range(3)))
        return out

    far = [row_mean(y, 40, 90) for y in range(sh)]
    near = [row_mean(y, 133, 143) for y in range(sh)]
    for y in range(1700, sh):               # below the succulent keep the last clean wall row
        far[y], near[y] = far[1699], near[1699]
    far, near = smooth(far, 30), smooth(near, 12)
    desk = [row_mean(y, 580, 604) for y in range(sh)]
    desk_right = [row_mean(y, 1560, 1600) for y in range(sh)]

    def offset(rows_a, rows_b, y0, y1):
        n = y1 - y0
        return tuple(round(sum(rows_a[y][i] - rows_b[y][i] for y in range(y0, y1)) / n) for i in range(3))

    # The right side is lit slightly differently; measure the offset on clean rows.
    near_off = offset([row_mean(y, 1731, 1741) for y in range(sh)], near, 1000, 1240)
    far_off = offset([row_mean(y, 1745, 1800) for y in range(sh)], far, 1000, 1240)
    desk_off = offset(desk_right, desk, 2250, 2385)

    def shift(c, off):
        return tuple(max(0, min(255, c[i] + off[i])) for i in range(3))

    def side_fill(width, near_rows, far_rows, desk_rows, iMac_on_right):
        """Wall blends from the shadowed colour at the iMac to open-wall colour; desk rows are flat."""
        fill = Image.new("RGB", (width, sh))
        dd = ImageDraw.Draw(fill)
        for x in range(width):
            dist = (width - 1 - x) if iMac_on_right else x
            t = min(1.0, dist / 360) ** 0.7
            for y in range(desk_top):
                n, f = near_rows[y], far_rows[y]
                dd.point((x, y), fill=tuple(round(n[i] + (f[i] - n[i]) * t) for i in range(3)))
        for y in range(desk_top, sh):
            dd.line((0, y, width, y), fill=desk_rows[y])
        return fill

    under = DECOR_FEATHER if keep_decor else FEATHER
    runder = DECOR_FEATHER if keep_decor else 5
    canvas = Image.new("RGB", (sw + 2 * pad, sh))
    canvas.paste(side_fill(pad + left + under, near, far, desk, True), (0, 0))   # +FEATHER: sits under the feathered edge
    canvas.paste(
        side_fill(
            canvas.width - (pad + right) + runder,
            [shift(c, near_off) for c in near],
            [shift(c, far_off) for c in far],
            [shift(c, desk_off) for c in desk],
            False,
        ),
        (pad + right - runder, 0),
    )

    work = img.copy()
    if keep_decor:
        # The pot and plant are cut off by the photo edge: mirror a short strip so
        # they read as whole objects, soften it outward and blend into the wall/desk fill.
        pass   # the photo edge is feathered into the wall/desk fill below
    else:
        for y in range(desk_top, sh):               # book (left)
            wd = ImageDraw.Draw(work); wd.line((left, y, 585, y), fill=desk[y])
        for y in range(2240, 2390):                 # mouse (right)
            wd = ImageDraw.Draw(work); wd.line((1640, y, right, y), fill=desk_right[y])
    sharp = work.crop((left, 0, right, sh))
    mask = Image.new("L", sharp.size, 255)
    md = ImageDraw.Draw(mask)
    lf, rf = (DECOR_FEATHER, DECOR_FEATHER) if keep_decor else (FEATHER, 5)
    for i in range(max(lf, rf)):
        if i < lf: md.line((i, 0, i, sh), fill=round(255 * (i / lf) ** 1.5))
        if i < rf: md.line((sharp.width - 1 - i, 0, sharp.width - 1 - i, sh), fill=round(255 * (i / rf) ** (1.5 if keep_decor else 1)))
    canvas.paste(sharp, (pad + left, 0), mask)
    return canvas


def ww_full_scene(crop_y0, out_w, out_h):
    """Complete (wider) desk scene with a blank iMac; drop in the real site screen and phone.

    The scene photo is 500px square, so it is upscaled and lightly sharpened; the
    iMac face and the phone come from the hi-res mockup so the screen stays crisp.
    """
    scene = Image.open(ASSETS / "ww-scene-full.jpg").convert("RGB")
    mock = Image.open(ASSETS / "ww-mockup-2.png").convert("RGB")
    phone_src = mock.copy()                      # keep the phone before it is painted off the bezel
    md = ImageDraw.Draw(mock)
    for y in range(1800, 1869):                  # the mockup phone overlaps the bezel: restore it
        md.line((1236, y, 1446, y), fill=mock.getpixel((1200, y)))
    k = out_w / scene.width
    base = scene.resize((out_w, round(scene.height * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
    # iMac face (bezel + screen) in the scene: x 164..450, y 170..339 (500px space)
    fx0, fy0, fx1, fy1 = (round(v * k) for v in (164, 170, 451, 340))
    face = mock.crop((146, 931, 1729, 1866)).resize((fx1 - fx0, fy1 - fy0), Image.LANCZOS)
    fm = Image.new("L", face.size, 0)
    ImageDraw.Draw(fm).rounded_rectangle((0, 0, face.width - 1, face.height - 1), radius=max(2, round(6 * k)), fill=255)
    base.paste(face, (fx0, fy0), fm)
    # phone, mapped with the same scale as the face
    sx = (fx1 - fx0) / (1729 - 146)
    ph = phone_src.crop((1244, 1838, 1438, 2228))
    ph = ph.resize((round(ph.width * sx), round(ph.height * sx)), Image.LANCZOS)
    pm = Image.new("L", ph.size, 0)
    ImageDraw.Draw(pm).rounded_rectangle((round(3 * sx), 0, ph.width - round(3 * sx), ph.height - round(3 * sx)), radius=round(42 * sx), fill=255)
    base.paste(ph, (round(360 * k), round(420 * k) - ph.height), pm)   # standing on the desk, right of the keyboard
    top = round(crop_y0 * k)
    return base.crop((0, top, out_w, top + out_h))


def render(slug):
    src, desk_box, mob_box, blur, feather = SOURCES[slug]
    img = Image.open(ASSETS / src).convert("RGB")
    if slug == "womens-wilderness" and FULL_SCENE:
        hero = ww_full_scene(152, W, H)
        mobile = ww_full_scene(15, MW, round(MW * 485 / 500))
    elif slug == "womens-wilderness":
        pad = 700
        scene = womens_wilderness_scene(img, pad=pad, keep_decor=KEEP_DECOR)
        cx = pad + (146 + 1728) // 2           # iMac centre in scene coordinates
        top, bottom = (800, 2470) if KEEP_DECOR else (830, 2410)
        half = round((bottom - top) * 16 / 9 / 2)
        hero = scene.crop((cx - half, top, cx + half, bottom)).resize((W, H), Image.LANCZOS)
        mtop, mbottom, mhalf = 600, 2540, 1000          # whole iMac, near-square for phones
        mobile = scene.crop((cx - mhalf, mtop, cx + mhalf, mbottom)).resize((MW, round(MW * (mbottom - mtop) / (2 * mhalf))), Image.LANCZOS)
    else:
        hero = extend(img.crop(desk_box), W, H, blur=blur, feather=feather)
        mobile = img.crop(mob_box).resize((MW, MH), Image.LANCZOS)
    hero.save(ASSETS / f"{slug}-hero.webp", quality=92, method=6)
    hero.save(ASSETS / f"{slug}-hero.jpg", quality=94, subsampling=0, optimize=True)
    hero.resize((1600, 900), Image.LANCZOS).save(ASSETS / f"{slug}-hero-1600.webp", quality=92, method=6)
    mobile.save(ASSETS / f"{slug}-hero-mobile.webp", quality=92, method=6)


if __name__ == "__main__":
    for name in SOURCES:
        render(name)
