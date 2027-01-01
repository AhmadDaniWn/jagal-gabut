"""Generator sprite 2D resolusi tinggi (1280x1920, 2x supersampling) untuk jagal-gabut v2.

Outputs (folder assets/):
- bang_jago_pose.png    (1280x1920)
- bang_jago_panik.png   (1280x1920)
- doel_coffee.png       (1280x1920)
- mbak_ratna.png        (1280x1920)
- pak_rt.png            (1280x1920)
- sign_pos_ronda.png    (1600x640)
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path(__file__).resolve().parent / "assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Master logical canvas (output) & 2x supersampling factor
CW, CH = 1280, 1920
SS = 2
GY = 1810  # Ground line where all feet/sandals plant evenly

# Palette
OUTLINE = (11, 11, 13, 255)      # #0B0B0D thick crisp outer line
INNER_LINE = (24, 20, 24, 235)   # subtle detail line
SKIN_WARM = (232, 182, 138, 255)
SKIN_SHADE = (196, 144, 102, 255)
SKIN_PALE = (212, 220, 230, 255)
SKIN_PALE_SHADE = (172, 184, 202, 255)
SKIN_TAN = (216, 162, 118, 255)
SKIN_TAN_SHADE = (182, 128, 86, 255)
BLUSH = (240, 120, 118, 120)
HAIR_BLACK = (26, 24, 30, 255)
HAIR_BROWN = (52, 34, 26, 255)
SPEC_WHITE = (255, 255, 255, 195)
SPEC_SOFT = (255, 250, 235, 145)
EYE_WHITE = (252, 252, 254, 255)
MOUTH_DARK = (92, 34, 36, 255)
TONGUE = (218, 92, 96, 255)

OW = 8 * SS   # 8px final outer outline
IW = 3 * SS   # 3px final inner detail line


def sc(v: float) -> int:
    return int(round(v * SS))


def pts(coords: list[tuple[float, float]]) -> list[tuple[int, int]]:
    return [(sc(x), sc(y)) for x, y in coords]


def box(x0: float, y0: float, x1: float, y1: float) -> tuple[int, int, int, int]:
    return (sc(x0), sc(y0), sc(x1), sc(y1))


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def new_canvas(w: int = CW, h: int = CH) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img, "RGBA")


def finalize(img: Image.Image, out_path: Path, w: int = CW, h: int = CH) -> None:
    arr = np.asarray(img, dtype=np.float32)
    alpha = arr[:, :, 3:4] / 255.0
    # Premultiply before downsampling to avoid dark/white fringe halos
    arr[:, :, :3] *= alpha
    pm = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    sm = pm.resize((w, h), Image.Resampling.LANCZOS)
    sarr = np.asarray(sm, dtype=np.float32)
    sa = sarr[:, :, 3:4] / 255.0
    mask = sa > 1e-4
    sarr[:, :, :3] = np.where(mask, sarr[:, :, :3] / np.maximum(sa, 1e-4), 0.0)
    out = Image.fromarray(np.clip(sarr, 0, 255).astype(np.uint8), "RGBA")
    out.save(out_path, optimize=True)


def draw_thick_segment(
    draw: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    width: float,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] = OUTLINE,
    ow: float = 8.0,
) -> None:
    """Draw a rounded limb segment with crisp outer outline and seamless rounded caps."""
    r_out = sc((width + ow * 2) * 0.5)
    r_in = sc(width * 0.5)
    x0, y0 = sc(p0[0]), sc(p0[1])
    x1, y1 = sc(p1[0]), sc(p1[1])
    draw.line([(x0, y0), (x1, y1)], fill=outline, width=r_out * 2)
    draw.ellipse((x0 - r_out, y0 - r_out, x0 + r_out, y0 + r_out), fill=outline)
    draw.ellipse((x1 - r_out, y1 - r_out, x1 + r_out, y1 + r_out), fill=outline)
    draw.line([(x0, y0), (x1, y1)], fill=fill, width=r_in * 2)
    draw.ellipse((x0 - r_in, y0 - r_in, x0 + r_in, y0 + r_in), fill=fill)
    draw.ellipse((x1 - r_in, y1 - r_in, x1 + r_in, y1 + r_in), fill=fill)


def draw_arm_2seg(
    canvas: Image.Image,
    shoulder: tuple[float, float],
    elbow: tuple[float, float],
    wrist: tuple[float, float],
    sleeve_color: tuple[int, int, int, int],
    skin_color: tuple[int, int, int, int],
    upper_w: float = 86,
    fore_w: float = 70,
    hand_r: float = 42,
    short_sleeve: bool = True,
) -> None:
    """Draw a crisp 2-segment arm with continuous outer outline and clean cuff seam."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    # Pass 1: continuous dark silhouette
    draw_thick_segment(d, shoulder, elbow, upper_w, OUTLINE, OUTLINE, 8.0)
    draw_thick_segment(d, elbow, wrist, fore_w, OUTLINE, OUTLINE, 8.0)
    hx, hy = sc(wrist[0]), sc(wrist[1])
    hr_out = sc(hand_r + 8)
    d.ellipse((hx - hr_out, hy - hr_out, hx + hr_out, hy + hr_out), fill=OUTLINE)
    # Pass 2: inner fills
    if short_sleeve:
        mid = (shoulder[0] * 0.42 + elbow[0] * 0.58, shoulder[1] * 0.42 + elbow[1] * 0.58)
        draw_thick_segment(d, shoulder, elbow, upper_w, skin_color, skin_color, 0)
        draw_thick_segment(d, elbow, wrist, fore_w, skin_color, skin_color, 0)
        draw_thick_segment(d, shoulder, mid, upper_w + 8, sleeve_color, sleeve_color, 0)
        # Cuff band line
        dx, dy = elbow[0] - shoulder[0], elbow[1] - shoulder[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        c0 = (mid[0] - nx * (upper_w * 0.54), mid[1] - ny * (upper_w * 0.54))
        c1 = (mid[0] + nx * (upper_w * 0.54), mid[1] + ny * (upper_w * 0.54))
        d.line(pts([c0, c1]), fill=OUTLINE, width=sc(6))
    else:
        draw_thick_segment(d, shoulder, elbow, upper_w, sleeve_color, sleeve_color, 0)
        draw_thick_segment(d, elbow, wrist, fore_w + 6, sleeve_color, sleeve_color, 0)
        # Wrist cuff
        dx, dy = wrist[0] - elbow[0], wrist[1] - elbow[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        c0 = (wrist[0] - nx * (fore_w * 0.55), wrist[1] - ny * (fore_w * 0.55))
        c1 = (wrist[0] + nx * (fore_w * 0.55), wrist[1] + ny * (fore_w * 0.55))
        d.line(pts([c0, c1]), fill=OUTLINE, width=sc(6))
    # Rounded palm + subtle thumb bump
    hr = sc(hand_r)
    d.ellipse((hx - hr, hy - hr, hx + hr, hy + hr), fill=skin_color)
    canvas.alpha_composite(layer)


def draw_sandal(
    d: ImageDraw.ImageDraw,
    cx: float,
    ground_y: float,
    skin_color: tuple[int, int, int, int],
    strap_color: tuple[int, int, int, int],
    facing: int = 1,
    width: float = 128,
) -> None:
    """Draw a sandal/flip-flop solidly resting on ground_y."""
    x0 = cx - width * 0.45 if facing > 0 else cx - width * 0.55
    x1 = x0 + width
    # Sole
    d.rounded_rectangle(box(x0, ground_y - 24, x1, ground_y), radius=sc(12), fill=(52, 58, 72, 255), outline=OUTLINE, width=OW)
    # Foot top
    fx0 = x0 + 10
    fx1 = x1 - 12
    d.rounded_rectangle(box(fx0, ground_y - 54, fx1, ground_y - 18), radius=sc(22), fill=skin_color, outline=OUTLINE, width=OW)
    # Y-strap
    mid_x = (fx0 + fx1) * 0.5 + facing * 12
    d.line(pts([(mid_x, ground_y - 22), (mid_x - facing * 10, ground_y - 48), (cx - facing * 26, ground_y - 22)]), fill=strap_color, width=sc(11))
    d.line(pts([(mid_x, ground_y - 22), (mid_x - facing * 10, ground_y - 48), (cx + facing * 24, ground_y - 22)]), fill=strap_color, width=sc(11))


def draw_shoe(
    d: ImageDraw.ImageDraw,
    cx: float,
    ground_y: float,
    color: tuple[int, int, int, int],
    facing: int = 1,
    width: float = 142,
) -> None:
    """Draw a neat slip-on shoe flatly resting on ground_y."""
    x0 = cx - width * 0.42 if facing > 0 else cx - width * 0.58
    x1 = x0 + width
    d.rounded_rectangle(box(x0, ground_y - 56, x1, ground_y - 6), radius=sc(26), fill=color, outline=OUTLINE, width=OW)
    d.rounded_rectangle(box(x0 - 2, ground_y - 18, x1 + 2, ground_y), radius=sc(8), fill=(26, 26, 30, 255), outline=OUTLINE, width=OW)
    # Specular highlight
    d.arc(box(x0 + 18, ground_y - 48, x1 - 24, ground_y - 24), start=195, end=330, fill=(255, 255, 255, 110), width=sc(4))


def draw_legs_pair(
    d: ImageDraw.ImageDraw,
    hip_y: float,
    cx: float,
    pants_color: tuple[int, int, int, int],
    skin_color: tuple[int, int, int, int],
    shoe_type: str = "sandal",
    strap_color: tuple[int, int, int, int] = (205, 58, 52, 255),
    spread: float = 88,
    shorts: bool = False,
) -> None:
    """Full 2-segment legs (hip -> knee -> ankle) planted on GY."""
    knee_y = hip_y + 340
    ankle_y = GY - 48
    for side in (-1, 1):
        hx = cx + side * (spread * 0.65)
        kx = cx + side * (spread * 0.85)
        ax = cx + side * (spread * 0.92)
        if shorts:
            draw_thick_segment(d, (hx, hip_y), (kx, knee_y - 20), 118, pants_color, OUTLINE, 8.0)
            draw_thick_segment(d, (kx, knee_y - 10), (ax, ankle_y), 74, skin_color, OUTLINE, 8.0)
            # Re-draw hem band over knee top
            d.rounded_rectangle(box(kx - 68, knee_y - 52, kx + 68, knee_y - 10), radius=sc(14), fill=pants_color, outline=OUTLINE, width=OW)
        else:
            draw_thick_segment(d, (hx, hip_y), (kx, knee_y), 112, pants_color, OUTLINE, 8.0)
            draw_thick_segment(d, (kx, knee_y), (ax, ankle_y), 96, pants_color, OUTLINE, 8.0)
            # Subtle knee crease
            d.arc(box(kx - 28, knee_y - 14, kx + 28, knee_y + 22), start=20, end=160, fill=INNER_LINE, width=IW)
        if shoe_type == "shoe":
            draw_shoe(d, ax, GY, (46, 40, 38, 255), facing=side)
        else:
            draw_sandal(d, ax, GY, skin_color, strap_color, facing=side)


def make_plaid_pattern(w: int, h: int) -> Image.Image:
    """Crisp red-navy Indonesian flannel plaid pattern."""
    y, x = np.mgrid[0:h, 0:w]
    img = np.zeros((h, w, 4), dtype=np.uint8)
    img[:, :] = (168, 36, 38, 255)  # rich crimson base
    cell = 96
    mx = x % cell
    my = y % cell
    dark_v = (mx < 28)
    dark_h = (my < 28)
    gold_v = (mx >= 46) & (mx < 54)
    gold_h = (my >= 46) & (my < 54)
    navy_v = (mx >= 72) & (mx < 80)
    navy_h = (my >= 72) & (my < 80)
    img[dark_v | dark_h] = (34, 42, 68, 255)
    img[dark_v & dark_h] = (18, 22, 38, 255)
    img[gold_v | gold_h] = (232, 188, 74, 255)
    img[navy_v | navy_h] = (242, 236, 220, 255)
    return Image.fromarray(img, "RGBA")


def make_batik_pattern(w: int, h: int) -> Image.Image:
    """Neat brown-and-gold kawung batik motif for Pak RT."""
    img = Image.new("RGBA", (w, h), (96, 54, 30, 255))
    d = ImageDraw.Draw(img, "RGBA")
    step = 96
    gold = (224, 174, 88, 255)
    cream = (248, 226, 172, 255)
    dark = (62, 34, 18, 255)
    for row, cy in enumerate(range(-step, h + step, step)):
        off = step // 2 if row % 2 else 0
        for cx in range(-step, w + step, step):
            px = cx + off
            for dx, dy in ((0, -24), (24, 0), (0, 24), (-24, 0)):
                d.ellipse((px + dx - 18, cy + dy - 18, px + dx + 18, cy + dy + 18), fill=gold, outline=dark, width=3)
            d.ellipse((px - 10, cy - 10, px + 10, cy + 10), fill=cream, outline=dark, width=2)
    return img


def make_polkadot_pattern(w: int, h: int) -> Image.Image:
    """Clean polka-dot daster pattern for Mbak Ratna."""
    img = Image.new("RGBA", (w, h), (192, 58, 108, 255))
    d = ImageDraw.Draw(img, "RGBA")
    step = 92
    for row, cy in enumerate(range(0, h + step, step)):
        off = step // 2 if row % 2 else 0
        for cx in range(0, w + step, step):
            px = cx + off
            d.ellipse((px - 15, cy - 15, px + 15, cy + 15), fill=(255, 244, 248, 235))
    return img


def paste_patterned_polygon(
    canvas: Image.Image,
    poly: list[tuple[float, float]],
    pattern_fn,
    shade_bottom: bool = True,
) -> None:
    """Fill a polygon cleanly with a tiled pattern + crisp outer outline."""
    mask = Image.new("L", canvas.size, 0)
    md = ImageDraw.Draw(mask)
    md.polygon(pts(poly), fill=255)
    pat = pattern_fn(canvas.size[0], canvas.size[1])
    if shade_bottom:
        ys = [p[1] for p in poly]
        y0, y1 = sc(min(ys)), sc(max(ys))
        arr = np.asarray(pat, dtype=np.float32)
        grad = np.clip((np.arange(canvas.size[1], dtype=np.float32) - y0) / max(y1 - y0, 1), 0.0, 1.0)
        factor = 1.0 - 0.16 * grad[:, None, None]
        arr[:, :, :3] *= factor
        pat = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    canvas.paste(pat, (0, 0), mask)
    d = ImageDraw.Draw(canvas, "RGBA")
    d.polygon(pts(poly), outline=OUTLINE, width=OW)


def draw_connected_neck(
    d: ImageDraw.ImageDraw,
    cx: float,
    head_bottom_y: float,
    collar_y: float,
    width: float,
    skin_color: tuple[int, int, int, int],
    shade_color: tuple[int, int, int, int],
) -> None:
    """Seamless neck firmly connecting head to shirt collar with chin shadow."""
    half = width * 0.5
    d.rounded_rectangle(
        box(cx - half, head_bottom_y - 24, cx + half, collar_y + 28),
        radius=sc(20),
        fill=skin_color,
        outline=OUTLINE,
        width=OW,
    )
    # Soft cast shadow from chin
    d.ellipse(box(cx - half + 6, head_bottom_y - 16, cx + half - 6, head_bottom_y + 42), fill=shade_color)


def draw_ears(
    d: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    skin_color: tuple[int, int, int, int],
) -> None:
    for side in (-1, 1):
        ex = cx + side * (rx + 4)
        d.ellipse(box(ex - 26, cy - 30, ex + 26, cy + 36), fill=skin_color, outline=OUTLINE, width=OW)
        d.arc(box(ex - 12, cy - 12, ex + 12, cy + 16), start=40 if side < 0 else 160, end=210 if side < 0 else 320, fill=INNER_LINE, width=IW)


def draw_gloss_ribbon(d: ImageDraw.ImageDraw, bbox: tuple[float, float, float, float], start: int = 200, end: int = 315, width: float = 11) -> None:
    d.arc(box(*bbox), start=start, end=end, fill=SPEC_WHITE, width=sc(width))


def build_bang_jago(panic: bool = False) -> None:
    img, d = new_canvas()
    cx = CW * 0.5
    skin = SKIN_PALE if panic else SKIN_WARM
    shade = SKIN_PALE_SHADE if panic else SKIN_SHADE

    # Legs planted on GY
    draw_legs_pair(d, 1085, cx, (42, 50, 68, 255), skin, shoe_type="sandal", strap_color=(196, 48, 42, 255), spread=92)

    # Back arms
    if panic:
        draw_arm_2seg(img, (cx - 170, 665), (cx - 295, 515), (cx - 255, 315), (168, 36, 38, 255), skin, short_sleeve=True)
        draw_arm_2seg(img, (cx + 170, 665), (cx + 295, 515), (cx + 255, 315), (168, 36, 38, 255), skin, short_sleeve=True)
    else:
        draw_arm_2seg(img, (cx - 165, 670), (cx - 255, 860), (cx - 170, 1015), (168, 36, 38, 255), skin, short_sleeve=True)
        draw_arm_2seg(img, (cx + 165, 670), (cx + 265, 835), (cx + 175, 975), (168, 36, 38, 255), skin, short_sleeve=True)

    # Neck BEFORE torso collar so collar wraps naturally
    draw_connected_neck(d, cx, 515, 620, 96, skin, shade)

    # Torso: sharp plaid flannel shirt
    torso = [
        (cx - 185, 640),
        (cx - 90, 608),
        (cx + 90, 608),
        (cx + 185, 640),
        (cx + 168, 1110),
        (cx - 168, 1110),
    ]
    paste_patterned_polygon(img, torso, make_plaid_pattern)
    d = ImageDraw.Draw(img, "RGBA")

    # White undershirt V-neck peek + collar flaps
    d.polygon(pts([(cx - 56, 610), (cx + 56, 610), (cx, 725)]), fill=(248, 248, 250, 255), outline=OUTLINE, width=OW)
    d.polygon(pts([(cx - 64, 602), (cx - 20, 695), (cx - 98, 668)]), fill=(154, 30, 32, 255), outline=OUTLINE, width=OW)
    d.polygon(pts([(cx + 64, 602), (cx + 20, 695), (cx + 98, 668)]), fill=(154, 30, 32, 255), outline=OUTLINE, width=OW)
    # Shirt placket & buttons
    d.line(pts([(cx, 725), (cx, 1104)]), fill=OUTLINE, width=IW)
    for by in (780, 865, 950, 1035):
        d.ellipse(box(cx - 9, by - 9, cx + 9, by + 9), fill=(244, 240, 228, 255), outline=OUTLINE, width=sc(2))
    # Subtle shirt folds
    d.arc(box(cx - 135, 860, cx - 55, 990), start=110, end=250, fill=INNER_LINE, width=IW)
    d.arc(box(cx + 55, 860, cx + 135, 990), start=290, end=70, fill=INNER_LINE, width=IW)

    # Head
    draw_ears(d, cx, 395, 134, skin)
    d.ellipse(box(cx - 136, 232, cx + 136, 535), fill=skin, outline=OUTLINE, width=OW)

    # Cheek blush
    if not panic:
        d.ellipse(box(cx - 102, 405, cx - 44, 444), fill=BLUSH)
        d.ellipse(box(cx + 44, 405, cx + 102, 444), fill=BLUSH)

    # Spiky black hair + curved glossy specular ribbon
    hair_poly = [
        (cx - 144, 358),
        (cx - 154, 260),
        (cx - 104, 198),
        (cx - 48, 162),
        (cx + 12, 136),
        (cx + 68, 172),
        (cx + 128, 194),
        (cx + 152, 268),
        (cx + 140, 358),
        (cx + 108, 300),
        (cx + 48, 286),
        (cx - 12, 298),
        (cx - 72, 282),
        (cx - 114, 304),
    ]
    d.polygon(pts(hair_poly), fill=HAIR_BLACK, outline=OUTLINE, width=OW)
    draw_gloss_ribbon(d, (cx - 106, 186, cx + 106, 308), start=205, end=318, width=11)

    # Face expressions
    if panic:
        # Wide panicked eyes + trembling eyebrows
        for side in (-1, 1):
            ex = cx + side * 52
            d.ellipse(box(ex - 36, 336, ex + 36, 412), fill=EYE_WHITE, outline=OUTLINE, width=OW)
            d.ellipse(box(ex - 9, 362, ex + 9, 384), fill=OUTLINE)
            d.line(pts([(ex - 38, 308 + side * 12), (ex + 38, 308 - side * 12)]), fill=OUTLINE, width=sc(12))
        # Open screaming mouth
        d.ellipse(box(cx - 56, 434, cx + 56, 514), fill=MOUTH_DARK, outline=OUTLINE, width=OW)
        d.chord(box(cx - 40, 466, cx + 40, 520), start=180, end=360, fill=TONGUE)
        # Sweat drops
        for sx, sy in ((cx + 148, 285), (cx + 178, 345), (cx - 158, 305)):
            d.polygon(pts([(sx, sy - 34), (sx - 18, sy + 12), (sx, sy + 28), (sx + 18, sy + 12)]), fill=(120, 210, 255, 240), outline=OUTLINE, width=sc(4))
    else:
        # Confident eyes + bold comedic brows + smirk + mustache
        for side in (-1, 1):
            ex = cx + side * 52
            d.ellipse(box(ex - 30, 344, ex + 30, 400), fill=EYE_WHITE, outline=OUTLINE, width=OW)
            d.ellipse(box(ex - 13, 356, ex + 13, 388), fill=OUTLINE)
            d.ellipse(box(ex - 6, 360, ex + 2, 368), fill=SPEC_WHITE)
            d.line(pts([(ex - 34, 326), (ex + 34, 314 if side < 0 else 326)]), fill=OUTLINE, width=sc(13))
        # Nose
        d.arc(box(cx - 18, 384, cx + 18, 424), start=10, end=155, fill=OUTLINE, width=IW)
        # Stylish mustache
        d.polygon(pts([(cx - 64, 444), (cx, 432), (cx + 64, 444), (cx + 50, 458), (cx, 448), (cx - 50, 458)]), fill=HAIR_BLACK)
        # Confident smirk
        d.arc(box(cx - 46, 448, cx + 52, 496), start=12, end=152, fill=OUTLINE, width=sc(7))

    out = OUT_DIR / ("bang_jago_panik.png" if panic else "bang_jago_pose.png")
    finalize(img, out)


def build_doel() -> None:
    img, d = new_canvas()
    cx = CW * 0.5
    skin = SKIN_TAN
    shade = SKIN_TAN_SHADE

    # Legs with casual dark shorts & sandals
    draw_legs_pair(d, 1080, cx, (54, 62, 74, 255), skin, shoe_type="sandal", strap_color=(52, 132, 92, 255), spread=86, shorts=True)

    # Left arm relaxed, right arm holding coffee mug
    draw_arm_2seg(img, (cx - 165, 675), (cx - 238, 865), (cx - 208, 1045), (56, 118, 82, 255), skin, short_sleeve=True)
    draw_arm_2seg(img, (cx + 165, 675), (cx + 252, 855), (cx + 150, 885), (56, 118, 82, 255), skin, short_sleeve=True)

    # Coffee mug held in right hand
    mx, my = cx + 148, 868
    d.arc(box(mx + 26, my - 28, mx + 72, my + 24), start=-80, end=80, fill=(242, 236, 224, 255), outline=OUTLINE, width=OW) if False else d.arc(box(mx + 26, my - 28, mx + 72, my + 24), start=-80, end=80, fill=OUTLINE, width=sc(16))
    d.arc(box(mx + 26, my - 28, mx + 72, my + 24), start=-80, end=80, fill=(242, 236, 224, 255), width=sc(7))
    d.rounded_rectangle(box(mx - 42, my - 46, mx + 44, my + 48), radius=sc(10), fill=(245, 240, 228, 255), outline=OUTLINE, width=OW)
    d.ellipse(box(mx - 38, my - 56, mx + 40, my - 36), fill=(96, 56, 32, 255), outline=OUTLINE, width=IW)
    # Steam curls
    for sx in (mx - 14, mx + 12):
        d.arc(box(sx - 12, my - 118, sx + 12, my - 66), start=120, end=310, fill=(255, 255, 255, 190), width=sc(5))

    # Neck
    draw_connected_neck(d, cx, 520, 622, 94, skin, shade)

    # Torso: olive/forest green relaxed t-shirt with folds
    torso = [
        (cx - 178, 646),
        (cx - 88, 612),
        (cx + 88, 612),
        (cx + 178, 646),
        (cx + 166, 1110),
        (cx - 166, 1110),
    ]
    d.polygon(pts(torso), fill=(64, 134, 92, 255), outline=OUTLINE, width=OW)
    # Ribbed collar
    d.arc(box(cx - 66, 594, cx + 66, 668), start=12, end=168, fill=(44, 96, 66, 255), width=sc(20))
    d.arc(box(cx - 66, 594, cx + 66, 668), start=12, end=168, fill=OUTLINE, width=OW)
    # Subtle chest stripe
    d.rectangle(box(cx - 166, 800, cx + 166, 858), fill=(238, 228, 196, 255), outline=OUTLINE, width=IW)
    # Folds
    d.arc(box(cx - 135, 920, cx - 50, 1020), start=120, end=250, fill=INNER_LINE, width=IW)
    d.arc(box(cx + 50, 920, cx + 135, 1020), start=290, end=60, fill=INNER_LINE, width=IW)

    # Head
    draw_ears(d, cx, 400, 130, skin)
    d.ellipse(box(cx - 132, 240, cx + 132, 536), fill=skin, outline=OUTLINE, width=OW)
    d.ellipse(box(cx - 98, 408, cx - 44, 444), fill=BLUSH)
    d.ellipse(box(cx + 44, 408, cx + 98, 444), fill=BLUSH)

    # Slightly messy soft hair + specular ribbon
    hair = [
        (cx - 138, 354),
        (cx - 140, 258),
        (cx - 94, 196),
        (cx - 28, 178),
        (cx + 38, 182),
        (cx + 102, 204),
        (cx + 140, 266),
        (cx + 136, 352),
        (cx + 96, 296),
        (cx + 32, 278),
        (cx - 38, 286),
        (cx - 98, 304),
    ]
    d.polygon(pts(hair), fill=HAIR_BROWN, outline=OUTLINE, width=OW)
    draw_gloss_ribbon(d, (cx - 96, 196, cx + 96, 310), start=205, end=318, width=10)

    # Relaxed half-lidded eyes + friendly grin
    for side in (-1, 1):
        ex = cx + side * 48
        d.ellipse(box(ex - 26, 356, ex + 26, 396), fill=EYE_WHITE, outline=OUTLINE, width=OW)
        d.ellipse(box(ex - 11, 366, ex + 11, 390), fill=OUTLINE)
        d.line(pts([(ex - 28, 354), (ex + 28, 354)]), fill=OUTLINE, width=sc(8))
        d.arc(box(ex - 30, 314, ex + 30, 344), start=200, end=340, fill=OUTLINE, width=sc(7))
    d.arc(box(cx - 14, 388, cx + 14, 422), start=20, end=160, fill=OUTLINE, width=IW)
    d.arc(box(cx - 48, 434, cx + 48, 492), start=15, end=165, fill=OUTLINE, width=sc(7))

    finalize(img, OUT_DIR / "doel_coffee.png")


def build_mbak_ratna() -> None:
    img, d = new_canvas()
    cx = CW * 0.5
    skin = SKIN_WARM
    shade = SKIN_SHADE

    # Feet & sandals peeking cleanly beneath daster hem
    for side in (-1, 1):
        ax = cx + side * 78
        draw_thick_segment(d, (ax, 1650), (ax, GY - 48), 66, skin, OUTLINE, 8.0)
        draw_sandal(d, ax, GY, skin, (192, 58, 108, 255), facing=side, width=118)

    # Two-segment arms (one resting holding market tote, one waving slightly)
    draw_arm_2seg(img, (cx - 165, 680), (cx - 242, 855), (cx - 196, 1015), (192, 58, 108, 255), skin, short_sleeve=False, upper_w=76, fore_w=64)
    draw_arm_2seg(img, (cx + 165, 680), (cx + 258, 795), (cx + 298, 690), (192, 58, 108, 255), skin, short_sleeve=False, upper_w=76, fore_w=64)

    # Polka-dot daster silhouette (continuous from shoulders to ankles)
    daster = [
        (cx - 172, 646),
        (cx - 92, 608),
        (cx + 92, 608),
        (cx + 172, 646),
        (cx + 256, 1690),
        (cx - 256, 1690),
    ]
    paste_patterned_polygon(img, daster, make_polkadot_pattern)
    d = ImageDraw.Draw(img, "RGBA")
    # Vertical drape folds
    for fx in (cx - 120, cx - 22, cx + 98):
        d.line(pts([(fx, 980), (fx + (fx - cx) * 0.14, 1665)]), fill=(112, 26, 58, 120), width=IW)

    # Kerudung/hijab outer drape connecting seamlessly around head & neck to shoulders
    hijab_col = (242, 214, 146, 255)
    hijab_shadow = (210, 178, 108, 255)
    hijab_poly = [
        (cx - 168, 365),
        (cx - 162, 250),
        (cx - 92, 182),
        (cx, 166),
        (cx + 92, 182),
        (cx + 162, 250),
        (cx + 168, 365),
        (cx + 194, 650),
        (cx + 112, 760),
        (cx, 788),
        (cx - 112, 760),
        (cx - 194, 650),
    ]
    d.polygon(pts(hijab_poly), fill=hijab_col, outline=OUTLINE, width=OW)
    # Soft drape shadow lines
    d.arc(box(cx - 150, 480, cx + 150, 742), start=25, end=155, fill=hijab_shadow, width=sc(12))
    draw_gloss_ribbon(d, (cx - 134, 198, cx + 134, 344), start=205, end=325, width=11)

    # Connected neck inside hijab wrap
    draw_connected_neck(d, cx, 502, 578, 84, skin, shade)

    # Face oval framed neatly inside kerudung
    d.ellipse(box(cx - 116, 262, cx + 116, 514), fill=skin, outline=OUTLINE, width=OW)
    d.ellipse(box(cx - 86, 402, cx - 36, 434), fill=BLUSH)
    d.ellipse(box(cx + 36, 402, cx + 86, 434), fill=BLUSH)

    # Warm eyes with eyelashes + smile
    for side in (-1, 1):
        ex = cx + side * 44
        d.ellipse(box(ex - 25, 346, ex + 25, 392), fill=EYE_WHITE, outline=OUTLINE, width=OW)
        d.ellipse(box(ex - 11, 356, ex + 11, 382), fill=OUTLINE)
        d.ellipse(box(ex - 5, 360, ex + 2, 366), fill=SPEC_WHITE)
        d.line(pts([(ex + side * 20, 352), (ex + side * 34, 342)]), fill=OUTLINE, width=sc(5))
        d.arc(box(ex - 26, 316, ex + 26, 340), start=200, end=340, fill=OUTLINE, width=sc(6))
    d.arc(box(cx - 12, 384, cx + 12, 414), start=20, end=160, fill=OUTLINE, width=IW)
    d.arc(box(cx - 42, 428, cx + 42, 478), start=18, end=162, fill=OUTLINE, width=sc(7))

    finalize(img, OUT_DIR / "mbak_ratna.png")


def build_pak_rt() -> None:
    img, d = new_canvas()
    cx = CW * 0.5
    skin = SKIN_WARM
    shade = SKIN_SHADE

    # Full trousers & neat slip-on shoes grounded on GY
    draw_legs_pair(d, 1085, cx, (40, 44, 54, 255), skin, shoe_type="shoe", spread=84)

    # Arms: left resting, right raised warmly
    draw_arm_2seg(img, (cx - 172, 668), (cx - 250, 845), (cx - 196, 1018), (96, 54, 30, 255), skin, short_sleeve=True)
    draw_arm_2seg(img, (cx + 172, 668), (cx + 260, 815), (cx + 286, 675), (96, 54, 30, 255), skin, short_sleeve=True)

    # Neck
    draw_connected_neck(d, cx, 514, 616, 94, skin, shade)

    # Torso: neat batik shirt
    torso = [
        (cx - 186, 640),
        (cx - 92, 608),
        (cx + 92, 608),
        (cx + 186, 640),
        (cx + 176, 1110),
        (cx - 176, 1110),
    ]
    paste_patterned_polygon(img, torso, make_batik_pattern)
    d = ImageDraw.Draw(img, "RGBA")
    # Crisp collar flaps + placket
    d.polygon(pts([(cx - 56, 608), (cx + 56, 608), (cx, 706)]), fill=(72, 40, 22, 255), outline=OUTLINE, width=OW)
    d.polygon(pts([(cx - 66, 602), (cx - 18, 690), (cx - 96, 660)]), fill=(116, 66, 36, 255), outline=OUTLINE, width=OW)
    d.polygon(pts([(cx + 66, 602), (cx + 18, 690), (cx + 96, 660)]), fill=(116, 66, 36, 255), outline=OUTLINE, width=OW)
    d.line(pts([(cx, 706), (cx, 1104)]), fill=OUTLINE, width=IW)
    for by in (768, 854, 940, 1026):
        d.ellipse(box(cx - 8, by - 8, cx + 8, by + 8), fill=(238, 198, 112, 255), outline=OUTLINE, width=sc(2))

    # Head
    draw_ears(d, cx, 396, 130, skin)
    d.ellipse(box(cx - 130, 240, cx + 130, 530), fill=skin, outline=OUTLINE, width=OW)
    d.ellipse(box(cx - 94, 406, cx - 42, 438), fill=BLUSH)
    d.ellipse(box(cx + 42, 406, cx + 94, 438), fill=BLUSH)

    # Classic black velvet peci with glossy curved specular ribbon
    peci = [
        (cx - 138, 294),
        (cx - 122, 168),
        (cx + 122, 168),
        (cx + 138, 294),
    ]
    d.polygon(pts(peci), fill=(20, 20, 24, 255), outline=OUTLINE, width=OW)
    draw_gloss_ribbon(d, (cx - 102, 184, cx + 102, 244), start=198, end=342, width=10)

    # Friendly dignified face + glasses + mustache
    for side in (-1, 1):
        ex = cx + side * 48
        d.ellipse(box(ex - 25, 348, ex + 25, 392), fill=EYE_WHITE, outline=OUTLINE, width=OW)
        d.ellipse(box(ex - 10, 358, ex + 10, 382), fill=OUTLINE)
        d.ellipse(box(ex - 5, 362, ex + 1, 368), fill=SPEC_WHITE)
        d.rounded_rectangle(box(ex - 36, 336, ex + 36, 404), radius=sc(12), outline=(42, 36, 32, 255), width=sc(6))
        d.arc(box(ex - 30, 306, ex + 30, 332), start=200, end=340, fill=OUTLINE, width=sc(7))
    d.line(pts([(cx - 12, 368), (cx + 12, 368)]), fill=(42, 36, 32, 255), width=sc(6))
    d.arc(box(cx - 14, 386, cx + 14, 418), start=20, end=160, fill=OUTLINE, width=IW)
    d.polygon(pts([(cx - 56, 444), (cx, 434), (cx + 56, 444), (cx + 42, 458), (cx, 448), (cx - 42, 458)]), fill=(82, 74, 68, 255))
    d.arc(box(cx - 42, 450, cx + 42, 492), start=15, end=165, fill=OUTLINE, width=sc(7))

    finalize(img, OUT_DIR / "pak_rt.png")


def build_sign_pos_ronda() -> None:
    """High-contrast 1600x640 wooden-framed Pos Ronda signboard (no glare/fade)."""
    W, H = 1600, 640
    img, d = new_canvas(W, H)
    SW, SH = W * SS, H * SS

    # Numpy aged wood grain for frame
    rng = np.random.default_rng(42)
    y, x = np.mgrid[0:SH, 0:SW]
    grain = (
        np.sin(y * 0.045 + np.sin(x * 0.012) * 2.2) * 14.0
        + np.sin(y * 0.16) * 5.0
        + rng.normal(0.0, 4.0, (SH, SW))
    )
    wood = np.zeros((SH, SW, 4), dtype=np.uint8)
    wood[:, :, 0] = np.clip(98 + grain, 48, 138).astype(np.uint8)
    wood[:, :, 1] = np.clip(62 + grain * 0.7, 30, 96).astype(np.uint8)
    wood[:, :, 2] = np.clip(34 + grain * 0.45, 16, 58).astype(np.uint8)
    wood[:, :, 3] = 255
    img.paste(Image.fromarray(wood, "RGBA"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # Outer frame border
    d.rectangle((0, 0, SW - 1, SH - 1), outline=OUTLINE, width=sc(16))

    # Inner deep-slate plaque (high contrast, zero glare)
    pad = 58
    d.rounded_rectangle(box(pad, pad, W - pad, H - pad), radius=sc(18), fill=(18, 28, 44, 255), outline=(238, 198, 112, 255), width=sc(10))
    # Subtle red-white village accent bars
    d.rectangle(box(pad + 34, pad + 34, W - pad - 34, pad + 56), fill=(198, 46, 42, 255))
    d.rectangle(box(pad + 34, pad + 56, W - pad - 34, pad + 72), fill=(246, 242, 232, 255))
    d.rectangle(box(pad + 34, H - pad - 72, W - pad - 34, H - pad - 56), fill=(246, 242, 232, 255))
    d.rectangle(box(pad + 34, H - pad - 56, W - pad - 34, H - pad - 34), fill=(198, 46, 42, 255))

    # Corner brass/iron nails with tiny highlights
    for nx, ny in ((30, 30), (W - 30, 30), (30, H - 30), (W - 30, H - 30)):
        d.ellipse(box(nx - 16, ny - 16, nx + 16, ny + 16), fill=(168, 148, 112, 255), outline=OUTLINE, width=sc(4))
        d.ellipse(box(nx - 7, ny - 9, nx - 1, ny - 3), fill=(255, 248, 224, 220))

    # Ultra-crisp high-contrast text
    font_big = load_font(sc(156), bold=True)
    font_sub = load_font(sc(102), bold=True)
    t1 = "POS RONDA"
    t2 = "DESA SUKAMAJU"
    for text, font, cy, fill in (
        (t1, font_big, 238, (255, 244, 214, 255)),
        (t2, font_sub, 422, (255, 255, 255, 255)),
    ):
        bb = d.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = (SW - tw) // 2
        ty = sc(cy) - th // 2 - bb[1]
        # Subtle dark drop shadow
        d.text((tx + sc(5), ty + sc(6)), text, font=font, fill=(6, 8, 14, 220))
        d.text((tx, ty), text, font=font, fill=fill)

    finalize(img, OUT_DIR / "sign_pos_ronda.png", w=W, h=H)


def main() -> None:
    build_bang_jago(panic=False)
    build_bang_jago(panic=True)
    build_doel()
    build_mbak_ratna()
    build_pak_rt()
    build_sign_pos_ronda()
    print(f"Generated v2 assets in {OUT_DIR}:")
    for p in sorted(OUT_DIR.glob("*.png")):
        im = Image.open(p)
        print(f"  - {p.name}: {im.size[0]}x{im.size[1]} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()

# === v2.2 Rich Background & Detail Graphic Textures ===
def build_sign_ketua_rt() -> None:
    W, H = 1600, 560
    img, d = new_canvas(W, H)
    SW, SH = W * SS, H * SS
    rng = np.random.default_rng(101)
    y, x = np.mgrid[0:SH, 0:SW]
    grain = np.sin(y * 0.045 + np.sin(x * 0.012) * 2.0) * 14.0 + rng.normal(0.0, 3.5, (SH, SW))
    wood = np.zeros((SH, SW, 4), dtype=np.uint8)
    wood[:, :, 0] = np.clip(92 + grain, 44, 132).astype(np.uint8)
    wood[:, :, 1] = np.clip(56 + grain * 0.7, 26, 90).astype(np.uint8)
    wood[:, :, 2] = np.clip(30 + grain * 0.45, 14, 52).astype(np.uint8)
    wood[:, :, 3] = 255
    img.paste(Image.fromarray(wood, "RGBA"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, SW - 1, SH - 1), outline=OUTLINE, width=sc(16))
    pad = 50
    d.rounded_rectangle(box(pad, pad, W - pad, H - pad), radius=sc(18), fill=(18, 46, 36, 255), outline=(238, 198, 112, 255), width=sc(10))
    d.rectangle(box(pad + 30, pad + 30, W - pad - 30, pad + 52), fill=(198, 46, 42, 255))
    d.rectangle(box(pad + 30, pad + 52, W - pad - 30, pad + 68), fill=(246, 242, 232, 255))
    for nx, ny in ((26, 26), (W - 26, 26), (26, H - 26), (W - 26, H - 26)):
        d.ellipse(box(nx - 14, ny - 14, nx + 14, ny + 14), fill=(186, 158, 102, 255), outline=OUTLINE, width=sc(4))
    font_big = load_font(sc(150), bold=True)
    font_sub = load_font(sc(86), bold=True)
    for text, font, cy, fill in (("KETUA RT 03", font_big, 224, (255, 244, 210, 255)), ("DESA SUKAMAJU", font_sub, 384, (255, 255, 255, 255))):
        bb = d.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx, ty = (SW - tw) // 2, sc(cy) - th // 2 - bb[1]
        d.text((tx + sc(5), ty + sc(6)), text, font=font, fill=(6, 12, 10, 220))
        d.text((tx, ty), text, font=font, fill=fill)
    finalize(img, OUT_DIR / "sign_ketua_rt.png", w=W, h=H)


def build_clock_face() -> None:
    W, H = 1024, 1024
    img, d = new_canvas(W, H)
    cx, cy = W // 2, H // 2
    r_outer = 478
    # Dark wood bezel ring
    d.ellipse(box(cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), fill=(72, 42, 22, 255), outline=OUTLINE, width=sc(12))
    r_face = 422
    d.ellipse(box(cx - r_face, cy - r_face, cx + r_face, cy + r_face), fill=(250, 248, 242, 255), outline=(196, 162, 92, 255), width=sc(10))
    # Minute & hour ticks
    for m in range(60):
        ang = math.radians(m * 6 - 90)
        is_hr = (m % 5 == 0)
        r0 = 362 if is_hr else 386
        r1 = 406
        w = sc(10 if is_hr else 4)
        col = (24, 24, 30, 255) if is_hr else (120, 120, 128, 255)
        x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
        x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
        d.line(pts([(x0, y0), (x1, y1)]), fill=col, width=w)
    # Crisp numerals 1-12
    font_num = load_font(sc(76), bold=True)
    for h in range(1, 13):
        ang = math.radians(h * 30 - 90)
        nx = cx + math.cos(ang) * 306
        ny = cy + math.sin(ang) * 306
        txt = str(h)
        bb = d.textbbox((0, 0), txt, font=font_num)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text((sc(nx) - tw // 2, sc(ny) - th // 2 - bb[1]), txt, font=font_num, fill=(20, 22, 28, 255))
    # Subtle brand text
    font_sm = load_font(sc(28), bold=True)
    bt = "SUKAMAJU"
    bb = d.textbbox((0, 0), bt, font=font_sm)
    d.text((sc(cx) - (bb[2] - bb[0]) // 2, sc(cy - 120) - bb[1]), bt, font=font_sm, fill=(130, 120, 108, 255))
    # Clock hands set to 22:15 (night watch!)
    ang_hr = math.radians((10 + 15 / 60.0) * 30 - 90)
    ang_min = math.radians(15 * 6 - 90)
    ang_sec = math.radians(42 * 6 - 90)
    d.line(pts([(cx, cy), (cx + math.cos(ang_hr) * 205, cy + math.sin(ang_hr) * 205)]), fill=(18, 20, 26, 255), width=sc(24))
    d.line(pts([(cx, cy), (cx + math.cos(ang_min) * 290, cy + math.sin(ang_min) * 290)]), fill=(18, 20, 26, 255), width=sc(16))
    d.line(pts([(cx - math.cos(ang_sec) * 58, cy - math.sin(ang_sec) * 58), (cx + math.cos(ang_sec) * 330, cy + math.sin(ang_sec) * 330)]), fill=(198, 42, 38, 255), width=sc(7))
    d.ellipse(box(cx - 24, cy - 24, cx + 24, cy + 24), fill=(214, 174, 86, 255), outline=OUTLINE, width=sc(5))
    finalize(img, OUT_DIR / "clock_face.png", w=W, h=H)


def build_calendar_wall() -> None:
    W, H = 1024, 1360
    img, d = new_canvas(W, H)
    # Crisp white paper base
    d.rounded_rectangle(box(14, 14, W - 14, H - 14), radius=sc(24), fill=(250, 248, 242, 255), outline=OUTLINE, width=sc(12))
    # Red header banner
    d.rounded_rectangle(box(14, 14, W - 14, 310), radius=sc(24), fill=(192, 38, 36, 255), outline=OUTLINE, width=sc(12))
    d.rectangle(box(20, 220, W - 20, 310), fill=(192, 38, 36, 255))
    # Hanging metal ring hole
    d.ellipse(box(W // 2 - 26, 40, W // 2 + 26, 92), fill=(246, 242, 232, 255), outline=OUTLINE, width=sc(6))
    font_hdr = load_font(sc(96), bold=True)
    hdr = "JANUARI 2027"
    bb = d.textbbox((0, 0), hdr, font=font_hdr)
    d.text(((W * SS - (bb[2] - bb[0])) // 2, sc(142) - bb[1]), hdr, font=font_hdr, fill=(255, 252, 244, 255))
    # Sub-strip
    d.rectangle(box(20, 310, W - 20, 378), fill=(28, 36, 52, 255))
    days = ["SEN", "SEL", "RAB", "KAM", "JUM", "SAB", "MIN"]
    font_day = load_font(sc(34), bold=True)
    gx0, gx1 = 44, W - 44
    col_w = (gx1 - gx0) / 7.0
    for i, day in enumerate(days):
        col_fill = (255, 132, 128, 255) if i == 6 else (255, 255, 255, 255)
        cx = gx0 + (i + 0.5) * col_w
        bb = d.textbbox((0, 0), day, font=font_day)
        d.text((sc(cx) - (bb[2] - bb[0]) // 2, sc(326) - bb[1]), day, font=font_day, fill=col_fill)
    # Date grid (Jan 1, 2027 = Friday -> col index 4)
    gy0 = 408
    row_h = 152
    font_dt = load_font(sc(58), bold=True)
    start_col = 4
    for day_num in range(1, 32):
        idx = start_col + day_num - 1
        r = idx // 7
        c = idx % 7
        x0 = gx0 + c * col_w
        y0 = gy0 + r * row_h
        d.rectangle(box(x0 + 4, y0 + 4, x0 + col_w - 4, y0 + row_h - 4), outline=(212, 206, 196, 255), width=sc(3))
        if day_num == 1:
            d.ellipse(box(x0 + 18, y0 + 22, x0 + col_w - 18, y0 + row_h - 22), fill=(252, 224, 152, 255), outline=(192, 38, 36, 255), width=sc(6))
        col_txt = (192, 38, 36, 255) if c == 6 else (24, 28, 36, 255)
        t = str(day_num)
        bb = d.textbbox((0, 0), t, font=font_dt)
        d.text((sc(x0 + col_w * 0.5) - (bb[2] - bb[0]) // 2, sc(y0 + row_h * 0.5) - (bb[3] - bb[1]) // 2 - bb[1]), t, font=font_dt, fill=col_txt)
    # Bottom village footer
    font_ft = load_font(sc(34), bold=True)
    ft = "RT 03 DESA SUKAMAJU"
    bb = d.textbbox((0, 0), ft, font=font_ft)
    d.text(((W * SS - (bb[2] - bb[0])) // 2, sc(1245) - bb[1]), ft, font=font_ft, fill=(92, 86, 78, 255))
    finalize(img, OUT_DIR / "calendar_wall.png", w=W, h=H)


def build_photo_frame_rt() -> None:
    W, H = 1024, 1280
    img, d = new_canvas(W, H)
    SW, SH = W * SS, H * SS
    # Thick warm wooden frame
    d.rectangle((0, 0, SW - 1, SH - 1), fill=(88, 52, 28, 255), outline=OUTLINE, width=sc(18))
    pad = 78
    d.rectangle(box(pad - 12, pad - 12, W - pad + 12, H - pad + 12), fill=(214, 178, 102, 255), outline=OUTLINE, width=sc(6))
    # Inner canvas sky gradient (twilight indigo -> warm dusk horizon)
    ix0, iy0, ix1, iy1 = sc(pad), sc(pad), sc(W - pad), sc(H - pad)
    iw, ih = ix1 - ix0, iy1 - iy0
    t = np.linspace(0.0, 1.0, ih)[:, None]
    sky = np.zeros((ih, iw, 4), dtype=np.uint8)
    sky[:, :, 0] = np.clip(22 + 124 * (t ** 1.6), 0, 255).astype(np.uint8)
    sky[:, :, 1] = np.clip(38 + 86 * (t ** 1.4), 0, 255).astype(np.uint8)
    sky[:, :, 2] = np.clip(92 + 52 * (1.0 - t * 0.4), 0, 255).astype(np.uint8)
    sky[:, :, 3] = 255
    img.paste(Image.fromarray(sky, "RGBA"), (ix0, iy0))
    d = ImageDraw.Draw(img, "RGBA")
    # Soft sun/moon glow + crescent moon
    d.ellipse(box(W - 310, 190, W - 180, 320), fill=(255, 244, 206, 255))
    d.ellipse(box(W - 275, 175, W - 155, 295), fill=(36, 48, 96, 255))
    # Far mountain silhouette
    m_far = [(pad, 780), (260, 440), (490, 620), (740, 380), (W - pad, 740), (W - pad, H - pad), (pad, H - pad)]
    d.polygon(pts(m_far), fill=(34, 58, 72, 255))
    # Near mountain ridge
    m_near = [(pad, 840), (310, 560), (580, 740), (830, 580), (W - pad, 800), (W - pad, H - pad), (pad, H - pad)]
    d.polygon(pts(m_near), fill=(24, 68, 52, 255))
    # Rice field terraces (sawah)
    for k, (yt, col) in enumerate(((790, (56, 124, 64, 255)), (860, (78, 146, 68, 255)), (940, (108, 162, 68, 255)), (1030, (66, 118, 52, 255)))):
        pts_ter = [(pad, yt + (k % 2) * 18), (W // 2, yt - 24), (W - pad, yt + 14), (W - pad, H - pad), (pad, H - pad)]
        d.polygon(pts(pts_ter), fill=col)
        d.line(pts([(pad, yt + (k % 2) * 18), (W // 2, yt - 24), (W - pad, yt + 14)]), fill=(208, 224, 152, 180), width=sc(5))
    # Tiny village hut silhouette on left ridge
    d.rectangle(box(240, 740, 326, 795), fill=(46, 36, 28, 255))
    d.polygon(pts([(224, 744), (283, 698), (342, 744)]), fill=(96, 44, 28, 255))
    d.rectangle(box(270, 756, 296, 780), fill=(255, 212, 118, 255))
    # Clean frame inner border
    d.rectangle(box(pad, pad, W - pad, H - pad), outline=OUTLINE, width=sc(8))
    finalize(img, OUT_DIR / "photo_frame_rt.png", w=W, h=H)


def build_poster_ronda() -> None:
    W, H = 1200, 1600
    img, d = new_canvas(W, H)
    # Wooden border + crisp cream paper
    d.rectangle(box(0, 0, W, H), fill=(84, 50, 26, 255), outline=OUTLINE, width=sc(16))
    d.rounded_rectangle(box(44, 44, W - 44, H - 44), radius=sc(14), fill=(248, 244, 232, 255), outline=OUTLINE, width=sc(8))
    # Red header
    d.rectangle(box(64, 64, W - 64, 260), fill=(186, 38, 36, 255), outline=OUTLINE, width=sc(6))
    f_title = load_font(sc(68), bold=True)
    f_sub = load_font(sc(38), bold=True)
    for txt, fnt, cy, col in (("JADWAL RONDA MALAM", f_title, 134, (255, 248, 224, 255)), ("RT 03 • DESA SUKAMAJU", f_sub, 216, (255, 255, 255, 255))):
        bb = d.textbbox((0, 0), txt, font=fnt)
        d.text(((W * SS - (bb[2] - bb[0])) // 2, sc(cy) - (bb[3] - bb[1]) // 2 - bb[1]), txt, font=fnt, fill=col)
    # Table header
    tx0, tx1, c_split = 84, W - 84, 380
    ty = 304
    d.rectangle(box(tx0, ty, tx1, ty + 88), fill=(24, 34, 54, 255), outline=OUTLINE, width=sc(5))
    f_th = load_font(sc(40), bold=True)
    d.text((sc(tx0 + 60), sc(ty + 22)), "HARI", font=f_th, fill=(255, 236, 152, 255))
    d.text((sc(c_split + 40), sc(ty + 22)), "PETUGAS RONDA", font=f_th, fill=(255, 236, 152, 255))
    rows = [
        ("SENIN", "Bang Jago, Doel, Slamet"),
        ("SELASA", "Budi, Agus, Wawan"),
        ("RABU", "Pak RT, Hendra, Tono"),
        ("KAMIS", "Joko, Rudi, Darma"),
        ("JUMAT", "Bang Jago, Doel, Andi"),
        ("SABTU", "Semua Warga (Gilir)"),
        ("MINGGU", "Budi, Slamet, Pak RT"),
    ]
    f_td = load_font(sc(38), bold=True)
    f_nm = load_font(sc(36), bold=False)
    row_h = 132
    for i, (hari, nama) in enumerate(rows):
        ry = ty + 88 + i * row_h
        bg = (238, 234, 220, 255) if i % 2 == 0 else (252, 250, 244, 255)
        d.rectangle(box(tx0, ry, tx1, ry + row_h), fill=bg, outline=(160, 152, 138, 255), width=sc(4))
        d.line(pts([(c_split, ry), (c_split, ry + row_h)]), fill=(160, 152, 138, 255), width=sc(4))
        d.text((sc(tx0 + 36), sc(ry + 44)), hari, font=f_td, fill=(176, 36, 32, 255) if i == 4 else (24, 30, 42, 255))
        d.text((sc(c_split + 34), sc(ry + 46)), nama, font=f_nm, fill=(32, 34, 40, 255))
    # Footer note box
    fy = ty + 88 + len(rows) * row_h + 36
    d.rounded_rectangle(box(tx0, fy, tx1, H - 84), radius=sc(12), fill=(252, 234, 174, 255), outline=(186, 128, 32, 255), width=sc(6))
    f_nt = load_font(sc(34), bold=True)
    for txt, ny in (("KENTONGAN: 3x = Aman  |  5x = Darurat", fy + 40), ("Mulai 22.00 - 04.00 WIB • Wajib Lapor!", fy + 94)):
        bb = d.textbbox((0, 0), txt, font=f_nt)
        d.text(((W * SS - (bb[2] - bb[0])) // 2, sc(ny) - bb[1]), txt, font=f_nt, fill=(48, 30, 12, 255))
    finalize(img, OUT_DIR / "poster_ronda.png", w=W, h=H)


if __name__ == "__main__":
    build_sign_ketua_rt()
    build_clock_face()
    build_calendar_wall()
    build_photo_frame_rt()
    build_poster_ronda()
    print("Generated v2.2 graphic textures in assets/")
