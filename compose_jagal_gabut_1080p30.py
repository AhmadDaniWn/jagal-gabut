#!/usr/bin/env python3
"""Compose Jagal Gabut FULL 1080x1920 @ 30 FPS H.264 + AAC 48 kHz video
from the 4 rendered v2.2 2.5D plates + audio/jagal_gabut_master.wav + audio/timeline.json.

Features:
  - 15 dynamic storyboard camera moves (MS, CU Low Angle push-in, OTS, FS High Angle, Tracking, WS fade-out)
  - Fast whip-pan transitions with horizontal motion blur between the 4 scenes
  - Zoom-punch & micro-shake during panic, debt demand, and shock moments
  - Subtle opening title "JAGAL GABUT — Desa Sukamaju" (0–2.2s)
  - Thin comedy reaction badges (PANIK!, UTANG!, KAGET!)
  - Extra-bold karaoke subtitles at bottom safe zone (~12% from bottom) with active word in #FFE033
  - Smooth fade out at ending
  - Direct FFmpeg rawvideo pipe -> output/Jagal_Gabut_FULL_1080p30.mp4
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30

ROOT = Path(__file__).resolve().parent
RENDERS_DIR = ROOT / "renders"
AUDIO_WAV = ROOT / "audio" / "jagal_gabut_master.wav"
TIMELINE_JSON = ROOT / "audio" / "timeline.json"
OUT_DIR = ROOT / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = OUT_DIR / "Jagal_Gabut_FULL_1080p30.mp4"

YELLOW_KARAOKE = (255, 224, 51, 255)  # #FFE033
WHITE = (255, 255, 255, 255)
OUTLINE_BLACK = (11, 11, 13, 255)     # #0B0B0D

# Camera keyframes per shot: (start_zoom, end_zoom, start_cx, end_cx, start_cy, end_cy)
# Coordinates cx, cy are normalized [0.0..1.0] focal point inside the 1080x1920 plate.
SHOT_CAM: dict[str, tuple[float, float, float, float, float, float]] = {
    # Scene 1: Pos Ronda
    "s01_01": (1.02, 1.12, 0.50, 0.50, 0.52, 0.49),  # MS Eye Level establish
    "s01_02": (1.30, 1.48, 0.38, 0.37, 0.54, 0.48),  # CU Low Angle push-in (Bang Jago)
    "s01_03": (1.18, 1.32, 0.62, 0.66, 0.53, 0.50),  # MS OTS toward Doel
    "s01_04": (1.28, 1.05, 0.48, 0.50, 0.46, 0.52),  # FS High Angle panic pull-back
    # Scene 2: Jalan Desa (Mbak Ratna)
    "s02_01": (1.04, 1.18, 0.46, 0.54, 0.52, 0.50),  # MLS Eye Level arrival
    "s02_02": (1.28, 1.46, 0.36, 0.35, 0.52, 0.48),  # CU Low Angle Mbak Ratna glare
    "s02_03": (1.18, 1.34, 0.64, 0.60, 0.54, 0.50),  # MS POV Mbak Ratna -> Bang Jago
    "s02_04": (1.10, 1.24, 0.50, 0.50, 0.52, 0.50),  # TS Eye Level debt confrontation
    # Scene 3: Rumah Pak RT
    "s03_01": (1.03, 1.14, 0.50, 0.50, 0.50, 0.48),  # MS Eye Level establish
    "s03_02": (1.24, 1.42, 0.50, 0.50, 0.48, 0.52),  # CU POV Jago -> Pak RT coins
    "s03_03": (1.06, 1.22, 0.50, 0.50, 0.52, 0.49),  # TS Eye Level shock reaction
    # Scene 4: Jalan Desa Pulang
    "s04_01": (1.06, 1.20, 0.50, 0.50, 0.56, 0.46),  # MLS Tracking from behind
    "s04_02": (1.30, 1.44, 0.40, 0.39, 0.53, 0.50),  # CU Eye Level Bang Jago
    "s04_03": (1.18, 1.30, 0.60, 0.56, 0.53, 0.50),  # MS Eye Level Doel comforting
    "s04_04": (1.22, 1.00, 0.50, 0.50, 0.48, 0.50),  # WS High Angle pull-back + fade out
}


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def crop_camera(
    img: Image.Image,
    zoom: float,
    cx: float,
    cy: float,
    shake_x: float = 0.0,
    shake_y: float = 0.0,
) -> Image.Image:
    """Sub-pixel smooth zoom/pan crop onto 1080x1920."""
    zoom = max(1.0, zoom)
    cw = W / zoom
    ch = H / zoom
    x0 = cx * W - cw * 0.5 + shake_x
    y0 = cy * H - ch * 0.5 + shake_y
    x0 = max(0.0, min(W - cw, x0))
    y0 = max(0.0, min(H - ch, y0))
    return img.transform(
        (W, H),
        Image.Transform.EXTENT,
        (x0, y0, x0 + cw, y0 + ch),
        resample=Image.Resampling.BILINEAR,
    )


def apply_whip_blur(frame: Image.Image, amount: float) -> Image.Image:
    """Fast horizontal motion blur for whip-pan transitions (0..1)."""
    if amount <= 0.02:
        return frame
    arr = np.asarray(frame, dtype=np.float32)
    shift = int(max(4, min(90, amount * 85)))
    # Average 5 horizontal shifted taps for crisp GPU-free whip blur
    acc = arr * 0.30
    for k, w in ((-2, 0.12), (-1, 0.23), (1, 0.23), (2, 0.12)):
        s = int(k * shift * 0.5)
        acc += np.roll(arr, s, axis=1) * w
    return Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8), mode="RGB")


def chunk_words(words: list[dict[str, Any]], max_words: int = 3) -> list[list[dict[str, Any]]]:
    """Group words into crisp 2-4 word karaoke chunks."""
    chunks: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for w in words:
        cur.append(w)
        txt = str(w.get("word", ""))
        if len(cur) >= max_words or txt.endswith((".", "!", "?", ",")):
            if len(cur) >= 2 or txt.endswith((".", "!", "?")):
                chunks.append(cur)
                cur = []
    if cur:
        if chunks and len(cur) == 1 and len(chunks[-1]) < 4:
            chunks[-1].extend(cur)
        else:
            chunks.append(cur)
    return chunks


def draw_karaoke_subtitle(
    frame: Image.Image,
    line_obj: dict[str, Any],
    t: float,
    font_sub: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    font_spk: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> None:
    words = line_obj.get("words") or []
    if not words:
        return
    chunks = chunk_words(words, max_words=3)
    active_chunk = None
    for ch in chunks:
        if ch[0]["start"] - 0.08 <= t <= ch[-1]["end"] + 0.18:
            active_chunk = ch
            break
    if active_chunk is None:
        return

    draw = ImageDraw.Draw(frame, "RGBA")
    # Speaker tag pill (compact & clean above subtitle)
    speaker = str(line_obj.get("speaker", "")).upper()
    if speaker and speaker != "NARATOR":
        sb = draw.textbbox((0, 0), speaker, font=font_spk)
        sw, sh = sb[2] - sb[0], sb[3] - sb[1]
        px = (W - sw) * 0.5
        py = int(H * 0.812)
        draw.rounded_rectangle(
            [px - 18, py - 6, px + sw + 18, py + sh + 10],
            radius=14,
            fill=(11, 11, 13, 185),
            outline=(255, 224, 51, 220),
            width=2,
        )
        draw.text((px, py), speaker, font=font_spk, fill=YELLOW_KARAOKE)

    # Measure full chunk width
    space_w = draw.textlength(" ", font=font_sub)
    word_widths = [draw.textlength(w["word"], font=font_sub) for w in active_chunk]
    total_w = sum(word_widths) + space_w * (len(active_chunk) - 1)
    y_base = int(H * 0.855)  # bottom ~12% safe area
    x_cur = (W - total_w) * 0.5

    for w, ww in zip(active_chunk, word_widths):
        is_active = w["start"] - 0.02 <= t <= w["end"] + 0.06
        color = YELLOW_KARAOKE if is_active else WHITE
        # Pop active word slightly upward for energetic karaoke feel
        y_off = -5 if is_active else 0
        draw.text(
            (x_cur, y_base + y_off),
            w["word"],
            font=font_sub,
            fill=color,
            stroke_width=8,
            stroke_fill=OUTLINE_BLACK,
        )
        x_cur += ww + space_w


def draw_opening_title(
    frame: Image.Image,
    t: float,
    font_title: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    font_sub: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> None:
    if t > 2.4:
        return
    # Fade in 0..0.35, hold, fade out 1.75..2.4
    if t < 0.35:
        alpha = t / 0.35
    elif t > 1.75:
        alpha = max(0.0, (2.4 - t) / 0.65)
    else:
        alpha = 1.0
    a_int = int(alpha * 255)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    title = "JAGAL GABUT"
    sub = "Desa Sukamaju"
    tb = d.textbbox((0, 0), title, font=font_title)
    sb = d.textbbox((0, 0), sub, font=font_sub)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    sw, sh = sb[2] - sb[0], sb[3] - sb[1]
    bw = max(tw, sw) + 64
    bh = th + sh + 42
    bx0 = (W - bw) * 0.5
    by0 = 115
    d.rounded_rectangle(
        [bx0, by0, bx0 + bw, by0 + bh],
        radius=22,
        fill=(11, 11, 13, int(alpha * 165)),
        outline=(255, 224, 51, int(alpha * 220)),
        width=3,
    )
    d.text(((W - tw) * 0.5, by0 + 14), title, font=font_title, fill=(255, 224, 51, a_int), stroke_width=3, stroke_fill=(11, 11, 13, a_int))
    d.text(((W - sw) * 0.5, by0 + 22 + th), sub, font=font_sub, fill=(255, 255, 255, a_int))
    frame.paste(Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB"))


def draw_badge(
    frame: Image.Image,
    label: str,
    progress: float,
    font_badge: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> None:
    """Thin comedic pop-up badge."""
    if progress < 0.0 or progress > 1.0:
        return
    if progress < 0.15:
        alpha = progress / 0.15
    elif progress > 0.78:
        alpha = max(0.0, (1.0 - progress) / 0.22)
    else:
        alpha = 1.0
    a_int = int(alpha * 255)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    bb = d.textbbox((0, 0), label, font=font_badge)
    bw = bb[2] - bb[0] + 44
    bh = bb[3] - bb[1] + 24
    x0 = W - bw - 56
    y0 = 155 + int(math.sin(progress * math.pi) * -10)
    d.rounded_rectangle(
        [x0, y0, x0 + bw, y0 + bh],
        radius=16,
        fill=(220, 38, 38, int(alpha * 225)),
        outline=(255, 224, 51, a_int),
        width=4,
    )
    d.text((x0 + 22, y0 + 10), label, font=font_badge, fill=(255, 255, 255, a_int))
    frame.paste(Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB"))


def find_active_shot(shots: list[dict[str, Any]], t: float) -> dict[str, Any]:
    for sh in shots:
        if sh["start"] <= t < sh["end"]:
            return sh
    return shots[-1]


def find_active_line(lines: list[dict[str, Any]], t: float) -> dict[str, Any] | None:
    for ln in lines:
        if ln["start"] - 0.08 <= t <= ln["end"] + 0.2:
            return ln
    return None


def main() -> None:
    tl = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    shots: list[dict[str, Any]] = tl["shots"]
    lines: list[dict[str, Any]] = tl["lines"]
    events: list[dict[str, Any]] = tl["events"]
    total_dur = float(tl["total_duration"])
    total_frames = int(math.ceil(total_dur * FPS))

    # Load 4 rendered 2.5D v2.2 plates at 1080x1920
    plates: dict[str, Image.Image] = {}
    for name in ("s01_pos_ronda", "s02_jalan_desa_ratna", "s03_rumah_pak_rt", "s04_jalan_desa_pulang"):
        p = RENDERS_DIR / f"{name}.png"
        if not p.exists():
            raise FileNotFoundError(f"Missing render plate: {p}")
        im = Image.open(p).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)
        plates[name] = im

    font_sub = load_font(56)
    font_spk = load_font(28)
    font_title = load_font(58)
    font_title_sub = load_font(30)
    font_badge = load_font(42)

    whip_times = [e["time"] for e in events if e["type"] == "whip_pan"]
    boing_times = [e["time"] for e in events if e["type"] == "sfx_boing"]
    horn_times = [e["time"] for e in events if e["type"] == "sfx_horn"]
    badges = [e for e in events if e["type"] == "badge"]

    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "warning",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{W}x{H}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(AUDIO_WAV),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "20",
        "-preset",
        "medium",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-shortest",
        "-movflags",
        "+faststart",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f_idx in range(total_frames):
            t = f_idx / FPS
            sh = find_active_shot(shots, t)
            s_dur = max(0.1, float(sh["end"]) - float(sh["start"]))
            p = ease_in_out((t - float(sh["start"])) / s_dur)
            z0, z1, cx0, cx1, cy0, cy1 = SHOT_CAM[sh["shot_id"]]
            zoom = z0 + (z1 - z0) * p
            cx = cx0 + (cx1 - cx0) * p
            cy = cy0 + (cy1 - cy0) * p

            # Subtle organic camera shake / zoom-punch on comedic boing & horn moments
            shake_x = 0.0
            shake_y = 0.0
            for bt in boing_times:
                dt = t - bt
                if 0.0 <= dt < 0.45:
                    decay = math.exp(-dt * 8.5)
                    zoom += 0.08 * decay
                    shake_x += math.sin(dt * 95.0) * 14.0 * decay
                    shake_y += math.cos(dt * 78.0) * 9.0 * decay
            for ht in horn_times:
                dt = t - ht
                if 0.0 <= dt < 0.85:
                    decay = math.exp(-dt * 4.5)
                    shake_x += math.sin(dt * 65.0) * 5.0 * decay

            frame = crop_camera(plates[sh["plate"]], zoom, cx, cy, shake_x, shake_y)

            # Whip-pan horizontal motion blur around scene transitions
            for wt in whip_times:
                dt = abs(t - wt)
                if dt < 0.19:
                    blur_amt = 1.0 - (dt / 0.19)
                    frame = apply_whip_blur(frame, blur_amt)

            # Opening title overlay (0..2.4s)
            if t <= 2.4:
                draw_opening_title(frame, t, font_title, font_title_sub)

            # Comedic reaction badges
            for b in badges:
                if b["time"] <= t <= b["end"]:
                    b_prog = (t - b["time"]) / max(0.1, b["end"] - b["time"])
                    draw_badge(frame, b["label"], b_prog, font_badge)

            # Active karaoke subtitle
            ln = find_active_line(lines, t)
            if ln is not None:
                draw_karaoke_subtitle(frame, ln, t, font_sub, font_spk)

            # Smooth fade out during final 1.4s
            if t > total_dur - 1.4:
                fade = max(0.0, (total_dur - t) / 1.4)
                arr = (np.asarray(frame, dtype=np.float32) * fade).astype(np.uint8)
                frame = Image.fromarray(arr, mode="RGB")

            proc.stdin.write(frame.tobytes())
            if f_idx % (FPS * 15) == 0:
                print(f"Encoded {f_idx}/{total_frames} frames ({t:.1f}s / {total_dur:.1f}s)")
    finally:
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}")

    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"OK video: {OUT_MP4} ({size_mb:.2f} MB, {total_frames} frames @ {FPS} fps)")


if __name__ == "__main__":
    main()
