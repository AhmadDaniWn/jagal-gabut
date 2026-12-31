"""Generator sprite 2D resolusi tinggi (1024px+) bergaya 2.5D Hybrid untuk jagal-gabut.

Outputs (folder assets/):
  - bang_jago_pose.png
  - bang_jago_panik.png
  - doel_coffee.png
  - mbak_ratna.png
  - pak_rt.png
  - sign_pos_ronda.png
"""
from __future__ import annotations

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent / "assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

OUTLINE = (11, 11, 13, 255)  # #0B0B0D tebal
SKIN_WARM = (232, 184, 144, 255)
SKIN_PALE = (218, 224, 232, 255)
BLUSH = (242, 132, 130, 175)
HAIR_BLACK = (24, 22, 28, 255)
SPECULAR = (255, 255, 255, 190)


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_pill_head(draw: ImageDraw.ImageDraw, cx: int, cy: int, w: int, h: int, skin: tuple, stroke: int = 18) -> None:
    box = [cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2]
    draw.rounded_rectangle(box, radius=min(w, h) // 2, fill=skin, outline=OUTLINE, width=stroke)
    # Blush pipi
    draw.ellipse([cx - w // 2 + 34, cy + 16, cx - w // 2 + 104, cy + 62], fill=BLUSH)
    draw.ellipse([cx + w // 2 - 104, cy + 16, cx + w // 2 - 34, cy + 62], fill=BLUSH)


def draw_noodle_limb(draw: ImageDraw.ImageDraw, pts: list[tuple[int, int]], width: int, color: tuple, stroke: int = 16) -> None:
    draw.line(pts, fill=OUTLINE, width=width + stroke * 2, joint="curve")
    draw.line(pts, fill=color, width=width, joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = width // 2 + stroke
        draw.ellipse([x - r, y - r, x + r, y + r], fill=OUTLINE)
        r_in = width // 2
        draw.ellipse([x - r_in, y - r_in, x + r_in, y + r_in], fill=color)


def draw_glossy_ribbon(draw: ImageDraw.ImageDraw, box: list[int], width: int = 18) -> None:
    draw.arc(box, start=205, end=330, fill=SPECULAR, width=width)


def draw_eyes_sharp(draw: ImageDraw.ImageDraw, cx: int, cy: int, panic: bool = False, stern: bool = False, kind: bool = False) -> None:
    if panic:
        for dx in (-68, 68):
            draw.ellipse([cx + dx - 30, cy - 34, cx + dx + 30, cy + 34], fill=(255, 255, 255, 255), outline=OUTLINE, width=10)
            draw.ellipse([cx + dx - 10, cy - 10, cx + dx + 10, cy + 10], fill=OUTLINE)
        draw.line([cx - 106, cy - 66, cx - 38, cy - 46], fill=OUTLINE, width=14)
        draw.line([cx + 38, cy - 46, cx + 106, cy - 66], fill=OUTLINE, width=14)
    elif stern:
        for dx in (-68, 68):
            draw.rounded_rectangle([cx + dx - 30, cy - 12, cx + dx + 30, cy + 20], radius=12, fill=(255, 255, 255, 255), outline=OUTLINE, width=10)
            draw.ellipse([cx + dx - 12, cy - 4, cx + dx + 12, cy + 16], fill=OUTLINE)
        draw.line([cx - 108, cy - 36, cx - 34, cy - 16], fill=OUTLINE, width=14)
        draw.line([cx + 34, cy - 16, cx + 108, cy - 36], fill=OUTLINE, width=14)
    elif kind:
        for dx in (-68, 68):
            draw.arc([cx + dx - 28, cy - 20, cx + dx + 28, cy + 28], start=190, end=350, fill=OUTLINE, width=12)
        draw.line([cx - 98, cy - 36, cx - 40, cy - 42], fill=OUTLINE, width=10)
        draw.line([cx + 40, cy - 42, cx + 98, cy - 36], fill=OUTLINE, width=10)
    else:
        for dx in (-68, 68):
            draw.ellipse([cx + dx - 22, cy - 26, cx + dx + 22, cy + 22], fill=OUTLINE)
            draw.ellipse([cx + dx - 10, cy - 18, cx + dx + 2, cy - 6], fill=SPECULAR)
        draw.line([cx - 102, cy - 46, cx - 38, cy - 40], fill=OUTLINE, width=12)
        draw.line([cx + 38, cy - 40, cx + 102, cy - 46], fill=OUTLINE, width=12)


def draw_plaid_shirt(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int) -> None:
    base = (182, 46, 46, 255)
    stripe = (242, 232, 210, 175)
    dark = (96, 22, 28, 175)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=48, fill=base, outline=OUTLINE, width=18)
    for x in range(x0 + 36, x1 - 20, 56):
        draw.line([(x, y0 + 18), (x, y1 - 18)], fill=stripe, width=12)
    for y in range(y0 + 36, y1 - 20, 56):
        draw.line([(x0 + 18, y), (x1 - 18, y)], fill=dark, width=12)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=48, outline=OUTLINE, width=18)


def make_bang_jago(panic: bool = False) -> Image.Image:
    W, H = 1024, 1536
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W // 2
    skin = SKIN_PALE if panic else SKIN_WARM

    # Kaki & celana bahan
    draw_noodle_limb(d, [(cx - 72, 1020), (cx - 88, 1340)], 62, (46, 54, 68, 255))
    draw_noodle_limb(d, [(cx + 72, 1020), (cx + 88, 1340)], 62, (46, 54, 68, 255))
    # Sandal jepit
    for sx in (cx - 98, cx + 98):
        d.rounded_rectangle([sx - 64, 1340, sx + 64, 1408], radius=28, fill=(24, 118, 210, 255), outline=OUTLINE, width=14)
        d.line([(sx - 24, 1368), (sx, 1348), (sx + 24, 1368)], fill=(255, 255, 255, 255), width=10)

    # Tubuh kemeja kotak-kotak
    draw_plaid_shirt(d, cx - 172, 650, cx + 172, 1060)

    # Lengan
    if panic:
        draw_noodle_limb(d, [(cx - 172, 710), (cx - 295, 590), (cx - 240, 480)], 44, skin)
        draw_noodle_limb(d, [(cx + 172, 710), (cx + 295, 590), (cx + 240, 480)], 44, skin)
    else:
        draw_noodle_limb(d, [(cx - 172, 710), (cx - 255, 860), (cx - 210, 960)], 44, skin)
        draw_noodle_limb(d, [(cx + 172, 710), (cx + 275, 620), (cx + 315, 500)], 44, skin)
        # Kaca kecil di tangan kanan
        d.ellipse([cx + 265, 405, cx + 385, 525], fill=(168, 224, 248, 255), outline=OUTLINE, width=14)
        d.line([(cx + 292, 438), (cx + 354, 492)], fill=SPECULAR, width=12)

    # Kepala chibi pill-head
    draw_pill_head(d, cx, 420, 340, 390, skin)

    # Rambut belahan sosialita + specular ribbon
    d.pieslice([cx - 185, 196, cx + 185, 490], start=180, end=360, fill=HAIR_BLACK, outline=OUTLINE, width=18)
    d.polygon([(cx - 150, 310), (cx - 20, 220), (cx + 165, 315), (cx + 150, 385), (cx - 15, 305)], fill=HAIR_BLACK, outline=OUTLINE, width=14)
    draw_glossy_ribbon(d, [cx - 135, 226, cx + 135, 360], width=18)

    # Ekspresi
    draw_eyes_sharp(d, cx, 415, panic=panic)
    if panic:
        d.ellipse([cx - 56, 488, cx + 56, 566], fill=(92, 26, 34, 255), outline=OUTLINE, width=14)
        # Tetes keringat
        d.polygon([(cx + 138, 306), (cx + 178, 396), (cx + 114, 396)], fill=(120, 210, 255, 255), outline=OUTLINE, width=10)
        d.ellipse([cx + 114, 372, cx + 178, 426], fill=(120, 210, 255, 255), outline=OUTLINE, width=10)
    else:
        d.arc([cx - 60, 468, cx + 60, 536], start=15, end=155, fill=OUTLINE, width=14)

    return img


def make_doel() -> Image.Image:
    W, H = 1024, 1536
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W // 2

    # Kaki & celana pendek
    draw_noodle_limb(d, [(cx - 68, 1060), (cx - 78, 1340)], 50, SKIN_WARM)
    draw_noodle_limb(d, [(cx + 68, 1060), (cx + 78, 1340)], 50, SKIN_WARM)
    d.rounded_rectangle([cx - 156, 940, cx + 156, 1110], radius=36, fill=(76, 86, 62, 255), outline=OUTLINE, width=18)

    # Kaos oblong
    d.rounded_rectangle([cx - 164, 650, cx + 164, 980], radius=52, fill=(242, 240, 232, 255), outline=OUTLINE, width=18)
    d.arc([cx - 56, 636, cx + 56, 696], start=0, end=180, fill=OUTLINE, width=14)

    # Lengan & cangkir kopi
    draw_noodle_limb(d, [(cx - 164, 710), (cx - 250, 845), (cx - 208, 945)], 42, SKIN_WARM)
    draw_noodle_limb(d, [(cx + 164, 710), (cx + 264, 760), (cx + 216, 835)], 42, SKIN_WARM)
    d.rounded_rectangle([cx + 164, 760, cx + 256, 858], radius=16, fill=(252, 252, 252, 255), outline=OUTLINE, width=14)
    d.arc([cx + 236, 780, cx + 286, 836], start=270, end=90, fill=OUTLINE, width=12)
    d.ellipse([cx + 174, 766, cx + 246, 786], fill=(92, 52, 28, 255))

    # Kepala & rambut pendek
    draw_pill_head(d, cx, 420, 330, 380, SKIN_WARM)
    d.pieslice([cx - 178, 206, cx + 178, 465], start=180, end=360, fill=HAIR_BLACK, outline=OUTLINE, width=18)
    draw_glossy_ribbon(d, [cx - 122, 232, cx + 122, 344], width=16)
    draw_eyes_sharp(d, cx, 415, kind=True)
    d.arc([cx - 52, 474, cx + 52, 536], start=10, end=170, fill=OUTLINE, width=14)
    return img


def make_mbak_ratna() -> Image.Image:
    W, H = 1024, 1536
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W // 2

    # Kaki
    draw_noodle_limb(d, [(cx - 56, 1210), (cx - 60, 1365)], 44, SKIN_WARM)
    draw_noodle_limb(d, [(cx + 56, 1210), (cx + 60, 1365)], 44, SKIN_WARM)

    # Daster bermotif
    d.polygon([(cx - 156, 650), (cx + 156, 650), (cx + 228, 1250), (cx - 228, 1250)], fill=(198, 92, 138, 255), outline=OUTLINE, width=18)
    for px, py in [(cx - 88, 790), (cx + 68, 860), (cx - 42, 980), (cx + 104, 1080), (cx - 120, 1140), (cx + 12, 1165)]:
        d.ellipse([px - 22, py - 22, px + 22, py + 22], fill=(252, 224, 118, 255), outline=OUTLINE, width=6)

    # Lengan bertolak pinggang tegas
    draw_noodle_limb(d, [(cx - 156, 710), (cx - 266, 825), (cx - 178, 945)], 40, SKIN_WARM)
    draw_noodle_limb(d, [(cx + 156, 710), (cx + 266, 825), (cx + 178, 945)], 40, SKIN_WARM)

    # Kerudung + gloss ribbon
    d.rounded_rectangle([cx - 210, 200, cx + 210, 690], radius=190, fill=(44, 132, 126, 255), outline=OUTLINE, width=18)
    draw_glossy_ribbon(d, [cx - 160, 228, cx + 160, 390], width=20)
    draw_pill_head(d, cx, 428, 300, 340, SKIN_WARM, stroke=16)

    # Tatapan datar/sinis tegas
    draw_eyes_sharp(d, cx, 422, stern=True)
    d.line([(cx - 52, 508), (cx + 52, 502)], fill=OUTLINE, width=14)
    return img


def make_pak_rt() -> Image.Image:
    W, H = 1024, 1536
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W // 2

    # Celana & kaki
    draw_noodle_limb(d, [(cx - 70, 1040), (cx - 78, 1345)], 58, (54, 48, 44, 255))
    draw_noodle_limb(d, [(cx + 70, 1040), (cx + 78, 1345)], 58, (54, 48, 44, 255))

    # Kemeja batik
    d.rounded_rectangle([cx - 178, 650, cx + 178, 1060], radius=48, fill=(134, 82, 42, 255), outline=OUTLINE, width=18)
    for y in range(700, 1020, 74):
        for x in range(cx - 130, cx + 140, 74):
            d.polygon([(x, y - 22), (x + 22, y), (x, y + 22), (x - 22, y)], fill=(236, 198, 108, 220), outline=OUTLINE, width=5)

    # Lengan & uang receh
    draw_noodle_limb(d, [(cx - 178, 710), (cx - 252, 860), (cx - 208, 950)], 44, SKIN_WARM)
    draw_noodle_limb(d, [(cx + 178, 710), (cx + 278, 795), (cx + 236, 865)], 44, SKIN_WARM)
    d.ellipse([cx + 206, 824, cx + 266, 884], fill=(242, 206, 78, 255), outline=OUTLINE, width=10)

    # Kepala + peci hitam + kumis tipis
    draw_pill_head(d, cx, 420, 336, 386, SKIN_WARM)
    d.rounded_rectangle([cx - 176, 194, cx + 176, 306], radius=24, fill=HAIR_BLACK, outline=OUTLINE, width=18)
    draw_glossy_ribbon(d, [cx - 136, 214, cx + 136, 276], width=14)
    draw_eyes_sharp(d, cx, 415, kind=True)
    # Kumis tipis
    d.line([(cx - 64, 474), (cx, 464), (cx + 64, 474)], fill=HAIR_BLACK, width=12)
    d.arc([cx - 56, 482, cx + 56, 540], start=15, end=165, fill=OUTLINE, width=12)
    return img


def make_sign_pos_ronda() -> Image.Image:
    W, H = 1600, 640
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([24, 24, W - 24, H - 24], radius=48, fill=(246, 238, 216, 255), outline=OUTLINE, width=26)
    d.rounded_rectangle([58, 58, W - 58, H - 58], radius=34, outline=(188, 36, 36, 255), width=16)

    font_big = load_font(124, bold=True)
    font_sub = load_font(86, bold=True)

    title = "POS RONDA"
    sub = "DESA SUKAMAJU"
    bt = d.textbbox((0, 0), title, font=font_big)
    bs = d.textbbox((0, 0), sub, font=font_sub)
    d.text(((W - (bt[2] - bt[0])) // 2, 138), title, font=font_big, fill=(182, 28, 28, 255))
    d.text(((W - (bs[2] - bs[0])) // 2, 342), sub, font=font_sub, fill=OUTLINE)
    return img


def main() -> None:
    assets = {
        "bang_jago_pose.png": make_bang_jago(panic=False),
        "bang_jago_panik.png": make_bang_jago(panic=True),
        "doel_coffee.png": make_doel(),
        "mbak_ratna.png": make_mbak_ratna(),
        "pak_rt.png": make_pak_rt(),
        "sign_pos_ronda.png": make_sign_pos_ronda(),
    }
    for name, image in assets.items():
        path = OUT_DIR / name
        image.save(path, "PNG")
        print(f"[OK] {path} ({image.size[0]}x{image.size[1]})")


if __name__ == "__main__":
    main()
