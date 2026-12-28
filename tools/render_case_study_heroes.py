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


def ww_thumbnail(mock, x0=290, x1=1560, B=520, F=130):
    """Portrait thumbnail showing the whole laptop and phone.

    The landscape mockup is extended upward (out-of-focus wall plus the framed
    mountain print, given a proper top edge) and downward (desk continued with
    growing foreground blur), then cropped to the 1200x1712 card.
    """
    import numpy as np
    m = np.asarray(mock).astype(np.float32)
    H, W, _ = m.shape
    cw = x1 - x0
    ch = round(cw * 1712 / 1200)
    T = ch - H - B
    rng = np.random.default_rng(1)
    # --- top: stretch row 0 upward, smoothing horizontally with distance ---
    row0 = m[0:4].mean(0)                      # (W,3)
    def hblur(row, r):
        if r < 1: return row
        k = np.ones(int(r)*2+1)/ (int(r)*2+1)
        pad = np.pad(row, ((int(r),int(r)),(0,0)), mode='edge')
        return np.stack([np.convolve(pad[:,c], k, mode='valid') for c in range(3)],1)
    FL, FR = 890, 1543
    row0_nf = row0.copy()
    t = np.linspace(0, 1, FR-FL)[:, None]
    row0_nf[FL:FR] = row0[FL-1]*(1-t) + row0[FR]*t
    # wall colour without the frame, for above the frame top
    # vertical profile of the frame's bottom edge (photo->mat->bar->wall), flipped for the top edge
    prof = m[198:264, 1300:1440].mean(1)[::-1]   # row 0 = wall side, last = plain mat (no photo edge line)
    ftop = T - F - len(prof)                     # canvas row where the band starts
    top = np.zeros((T, W, 3), np.float32)
    for i in range(T):
        j = i - ftop
        r = min(40, (T - i) * 0.15)
        top[i] = hblur(row0_nf, r)
        if j >= 0:
            frame = hblur(row0, 1)
            top[i, FL:FR] = frame[FL:FR]
            d = T - i
            sky = hblur(row0[920:1508], 40)[42:-42]
            w = min(1.0, d / 25)
            top[i, 962:1466] = sky * w + row0[962:1466] * (1 - w)
            k = j - len(prof)
            if 0 <= k < 14:  # soft hand-off from the white mat into the pale sky
                t = (k + 1) / 15
                top[i, 962:1466] = prof[-1] * (1 - t) + top[i, 962:1466] * t
        if 0 <= j < len(prof):
            p = prof[j]
            # outer edge + horizontal bar span the full frame width
            if j < 22:
                top[i, 895:1538] = p
            else:  # mat/photo edge rows: only inside the vertical bars
                top[i, 912:1517] = p
    # soften the synthetic frame edges like the out-of-focus original
    topimg = Image.fromarray(np.clip(top,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))
    top = np.asarray(topimg).astype(np.float32)
    # gentle vertical falloff (slightly darker toward the top) + grain
    fall = (1 - 0.035 * (1 - np.arange(T)/T))[:, None, None]
    top = top * fall + rng.normal(0, 1.2, top.shape)

    # --- bottom: continue the desk with growing magnification (closer to camera) ---
    bot = np.zeros((B, W, 3), np.float32)
    strip = m[900:H]
    sl = strip.shape[0]
    for d in range(B):
        # mirror back into the strip, magnifying progressively
        s = 1 + d / 90
        y = (d / s) % (2*sl)
        y = y if y < sl else 2*sl - y
        src = H - 1 - y
        a = src - int(src)
        lo = int(src); hi = min(H-1, lo+1)
        bot[d] = hblur(m[lo]*(1-a) + m[hi]*a, min(160, 3 + d * 0.45))
    botimg = Image.fromarray(np.clip(bot,0,255).astype(np.uint8))
    bot = np.asarray(botimg.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)
    grain = np.asarray(Image.fromarray(np.clip(128 + rng.normal(0, 40, (B, W)), 0, 255).astype(np.uint8)).resize((W // 6, B)).resize((W, B), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) - 128
    bot = bot * (1 - 0.06*(np.arange(B)/B))[:, None, None] + grain[:, :, None] * 0.12 * np.minimum(1, np.arange(B)/80)[:, None, None] + rng.normal(0, 1.2, bot.shape)

    full = np.concatenate([top, m, bot], 0)[:, x0:x1]
    img = Image.fromarray(np.clip(full, 0, 255).astype(np.uint8))
    return img.resize((1200, 1712), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 40, 2))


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
