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
WORKSPACE_MOCKUP = True    # Women's Wilderness: supplied workspace mockup (ww-workspace-mockup.png)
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


PHONE_SCALE = 0.85          # phone size relative to the mockup (it stood out too large on the desk)


def ww_full_scene(crop_y0, out_w, out_h):
    """Complete wide desk scene (500px photo) with the hi-res mockup laid over it.

    The scene photo is only 500px square, but the 1920px mockup is the same photo
    (registered with SIFT: 5.479 mockup px per scene px, x offset 136, y offset 0),
    so the centre of the hero uses the sharp mockup pixels. Only the outer strips
    (left palm/succulents, a sliver on the right) come from the upscaled scene.
    """
    scene = Image.open(ASSETS / "ww-scene-full.jpg").convert("RGB")
    mock = Image.open(ASSETS / "ww-mockup-2.png").convert("RGB")
    R, OX = 5.479, 136
    k = out_w / scene.width
    base = scene.resize((out_w, round(scene.height * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(3, 70, 2))

    # Lift the mockup phone off the iMac chin and desk so it can be re-placed at a new size.
    phone_box = (1236, 1836, 1446, 2232)
    ph = mock.crop((1244, 1838, 1438, 2228)).copy()
    md = ImageDraw.Draw(mock)
    for y in range(phone_box[1] - 40, phone_box[3] + 1):
        l = mock.getpixel((phone_box[0] - 14, y)); r = mock.getpixel((phone_box[2] + 14, y))
        for x in range(phone_box[0] - 6, phone_box[2] + 7):
            t = (x - phone_box[0] + 6) / (phone_box[2] - phone_box[0] + 12)
            if y >= phone_box[1] - 40 and (y >= 1866 or phone_box[0] <= x <= phone_box[2]):
                md.point((x, y), fill=tuple(round(l[i] + (r[i] - l[i]) * t) for i in range(3)))

    hw, hh = round(mock.width / R * k), round(mock.height / R * k)
    hi = mock.resize((hw, hh), Image.LANCZOS)
    hx = round(OX * k)
    mask = Image.new("L", hi.size, 255)
    mdraw = ImageDraw.Draw(mask)
    fl, fr = round(22 * k), round(5 * k)
    for i in range(fl):
        mdraw.line((i, 0, i, hh), fill=round(255 * i / fl))
    for i in range(fr):
        mdraw.line((hw - 1 - i, 0, hw - 1 - i, hh), fill=round(255 * i / fr))
    base.paste(hi, (hx, 0), mask)

    # Phone back on the desk, smaller, feet kept at the same spot.
    sc = PHONE_SCALE * k / R
    phs = ph.resize((round(ph.width * sc), round(ph.height * sc)), Image.LANCZOS)
    pm = Image.new("L", phs.size, 0)
    ImageDraw.Draw(pm).rounded_rectangle((1, 0, phs.width - 2, phs.height - 1), radius=round(42 * sc), fill=255)
    cx = round(((1244 + 1438) / 2 / R + OX) * k)
    bottom = round(2228 / R * k)
    base.paste(phs, (cx - phs.width // 2, bottom - phs.height), pm)
    top = round(crop_y0 * k)
    return base.crop((0, top, out_w, top + out_h))


def ww_thumbnail(mock, x0=300, x1=1540, side=140, device_mid=500, mh=858):
    """Portrait thumbnail with a sharp painted wall and desk around the devices.

    The mockup is landscape; missing portrait margins are filled by painting a clean
    wall and continuing the wood desk — not by stretching/blurring photo edges.
    """
    # Cut just under the laptop base (before the trackpad reflection / desk lip).
    crop = mock.crop((x0, 0, x1, mh)).convert("RGB")
    cw0 = crop.width
    cw = cw0 + 2 * side
    ch = round(cw * 1712 / 1200)
    top = max(60, round(ch * 0.42 - device_mid * (cw0 / mock.width) * 0.5))
    # Prefer optical middle of the laptop+phone block.
    top = max(80, min(ch - mh - 120, round(ch / 2 - (mh * 0.55))))
    bottom = ch - mh - top

    def avg(box):
        return mock.crop(box).resize((1, 1), Image.BOX).getpixel((0, 0))

    wall_l = avg((520, 6, 700, 24))
    wall_r = avg((1480, 6, 1600, 24))
    wall_mid = tuple(round((wall_l[i] + wall_r[i]) / 2) for i in range(3))

    # --- wall ---
    wall = Image.new("RGB", (cw, ch))
    wpx = wall.load()
    for x in range(cw):
        t = x / max(1, cw - 1)
        if t < 0.5:
            u = t * 2
            base = tuple(round(wall_l[i] + (wall_mid[i] - wall_l[i]) * u) for i in range(3))
        else:
            u = (t - 0.5) * 2
            base = tuple(round(wall_mid[i] + (wall_r[i] - wall_mid[i]) * u) for i in range(3))
        for y in range(ch):
            v = 1.0 - 0.03 * (y / max(1, ch - 1))
            wpx[x, y] = tuple(min(255, max(0, round(base[i] * v))) for i in range(3))

    # Soft leaf / window shadows on the wall only (kept very light).
    sh = Image.new("L", (cw, ch), 0)
    sd = ImageDraw.Draw(sh)
    sd.ellipse((-side // 2, top + 20, side + 160, top + 480), fill=20)
    sd.ellipse((cw - side - 100, top + 60, cw + 30, top + 380), fill=16)
    sd.ellipse((cw // 2 - 180, max(0, top - 100), cw // 2 + 240, top + 180), fill=12)
    sh = sh.filter(ImageFilter.GaussianBlur(60))
    wall = Image.composite(Image.new("RGB", (cw, ch), (205, 195, 185)), wall, sh)
    canvas = wall

    # --- desk: real wood from below the laptop, tiled sideways with grain ---
    desk_y0 = top + mh - 6
    desk_h = ch - desk_y0
    # Pure wood strip (no laptop chrome).
    wood_src = mock.crop((x0 + 60, 885, x1 - 60, 930)).resize((cw0, 50), Image.LANCZOS)
    wood = Image.new("RGB", (cw, 50))
    wood.paste(wood_src, (side, 0))
    # Side fills: sample a short run of wood and flip-tile so it isn't a flat colour.
    def side_wood(src_x0, src_x1, width):
        tile = mock.crop((src_x0, 885, src_x1, 930)).resize((max(8, src_x1 - src_x0), 50), Image.LANCZOS)
        out = Image.new("RGB", (width, 50))
        x = 0
        flip = False
        while x < width:
            piece = ImageOps.mirror(tile) if flip else tile
            out.paste(piece, (x, 0))
            x += piece.width
            flip = not flip
        return out
    wood.paste(side_wood(x0 + 60, x0 + 140, side), (0, 0))
    wood.paste(side_wood(x1 - 140, x1 - 60, side), (side + cw0, 0))

    desk = Image.new("RGB", (cw, desk_h))
    dpx, wpx2 = desk.load(), wood.load()
    for y in range(desk_h):
        src_y = min(49, int((y / max(1, desk_h - 1)) ** 0.85 * 49))
        shade = 1.0 - 0.14 * (y / max(1, desk_h - 1)) ** 1.15
        for x in range(cw):
            c = wpx2[x, src_y]
            dpx[x, y] = tuple(min(255, max(0, round(c[i] * shade))) for i in range(3))
    canvas.paste(desk, (0, desk_y0))

    # Cover the picture frame completely, then short soft handoff into the photo wall.
    frame_h = 200
    fade_h = 36
    crop = crop.copy()
    wall_patch = wall.crop((side, top, side + cw0, top + frame_h + fade_h))
    crop.paste(wall_patch.crop((0, 0, cw0, frame_h)), (0, 0))
    fade = Image.new("L", (cw0, fade_h), 0)
    fd = ImageDraw.Draw(fade)
    for y in range(fade_h):
        fd.line((0, y, cw0, y), fill=round(255 * (1 - y / fade_h)))
    crop.paste(wall_patch.crop((0, frame_h, cw0, frame_h + fade_h)), (0, frame_h), fade)

    # Soft-mask plant stems that stick past the crop sides so they don't hard-cut.
    side_fade = Image.new("L", crop.size, 255)
    sfd = ImageDraw.Draw(side_fade)
    for i in range(10):
        a = round(255 * (i / 10))
        sfd.line((i, 0, i, mh), fill=a)
        sfd.line((cw0 - 1 - i, 0, cw0 - 1 - i, mh), fill=a)
    # Keep devices fully opaque: only fade the outer plant slivers.
    # (Devices sit well inside; 18px is only foliage.)
    canvas.paste(crop, (side, top), side_fade)

    # Hairline join soften.
    seam = canvas.filter(ImageFilter.GaussianBlur(2))
    mask = Image.new("L", canvas.size, 0)
    md = ImageDraw.Draw(mask)
    md.rectangle((side, top - 1, side + cw0, top + 3), fill=120)
    md.rectangle((side, desk_y0 - 4, side + cw0, desk_y0 + 4), fill=100)
    canvas = Image.composite(seam, canvas, mask.filter(ImageFilter.GaussianBlur(2)))
    return canvas.resize((1200, 1712), Image.LANCZOS)


def render(slug):
    src, desk_box, mob_box, blur, feather = SOURCES[slug]
    img = Image.open(ASSETS / src).convert("RGB")
    if slug == "womens-wilderness" and WORKSPACE_MOCKUP:
        # Designer-supplied 16:9 laptop mockup: upscale to the hero canvas, crop a mobile view, build a portrait thumbnail.
        mock = Image.open(ASSETS / "ww-laptop-mockup.png").convert("RGB")
        hero = mock.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 40, 2))
        mobile = mock.crop((300, 0, 1560, mock.height)).resize((MW, round(MW * mock.height / 1260)), Image.LANCZOS)
        thumb = ww_thumbnail(mock)
        thumb.save(ASSETS / "womens-wilderness-thumbnail.jpg", quality=90, optimize=True)
        thumb.resize((600, 856), Image.LANCZOS).save(ASSETS / "womens-wilderness-thumbnail-600.jpg", quality=90, optimize=True)
    elif slug == "womens-wilderness" and FULL_SCENE:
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
    elif slug == "sarinc":
        # Designer-supplied 3:2 mockup: 16:9 hero crop, near-portrait mobile crop and a portrait home-page thumbnail.
        mock = Image.open(ASSETS / "sar-sunlit-desk-mockup.png").convert("RGB")
        sharpen = ImageFilter.UnsharpMask(1.2, 40, 2)
        hero = mock.crop((0, 90, 1536, 954)).resize((W, H), Image.LANCZOS).filter(sharpen)
        mobile = mock.crop((335, 0, 1218, 1024)).resize((MW, round(MW * 1024 / 883)), Image.LANCZOS)
        thumb = mock.crop((418, 0, 1136, 1024)).resize((1200, 1712), Image.LANCZOS).filter(sharpen)
        thumb.save(ASSETS / "sarinc-thumbnail.jpg", quality=90, optimize=True)
        thumb.resize((600, 856), Image.LANCZOS).save(ASSETS / "sarinc-thumbnail-600.jpg", quality=90, optimize=True)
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
