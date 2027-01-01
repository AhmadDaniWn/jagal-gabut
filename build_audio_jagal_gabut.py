#!/usr/bin/env python3
"""Build full Indonesian VO, SFX, ambience, comedy gamelan/koplo BGM, and exact karaoke timeline
for Jagal Gabut (4 Scenes, 15 Shots, 48 kHz stereo master WAV).

Outputs:
  - audio/jagal_gabut_master.wav (48 kHz stereo, 16-bit PCM, normalized cleanly)
  - audio/timeline.json (exact start/end per shot, line, and word for karaoke subtitles)
"""
from __future__ import annotations

import asyncio
import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import edge_tts
import numpy as np
import soundfile as sf

SR = 48000
ROOT = Path(__file__).resolve().parent
AUDIO_DIR = ROOT / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Voice casting per character requirement
VOICES: dict[str, dict[str, str]] = {
    "Bang Jago": {"voice": "id-ID-ArdiNeural", "pitch": "-4Hz", "rate": "-2%"},
    "Doel": {"voice": "id-ID-ArdiNeural", "pitch": "+8Hz", "rate": "+8%"},
    "Pak RT": {"voice": "id-ID-ArdiNeural", "pitch": "-12Hz", "rate": "-8%"},
    "Mbak Ratna": {"voice": "id-ID-GadisNeural", "pitch": "+4Hz", "rate": "+6%"},
    "Narator": {"voice": "id-ID-ArdiNeural", "pitch": "-2Hz", "rate": "+2%"},
}

# 4 Adegan, 15 Shot exact storyboard — target total ~2m15s–2m30s (135–150 s)
SCRIPT_SHOTS: list[dict[str, Any]] = [
    # --- ADEGAN 1: INT. Pos Ronda (Malam) ---
    {
        "scene": 1,
        "shot": 1,
        "shot_id": "s01_01",
        "plate": "s01_pos_ronda",
        "camera": "MS Eye Level",
        "pad_before": 0.8,
        "pad_after": 0.6,
        "ambience": "night_ext",
        "sfx": [],
        "lines": [
            ("Narator", "Malam tenang di Desa Sukamaju. Pos ronda sepi, lampu bohlam kuning temaram, dan dua legenda pengangguran sedang tugas jaga."),
        ],
    },
    {
        "scene": 1,
        "shot": 2,
        "shot_id": "s01_02",
        "plate": "s01_pos_ronda",
        "camera": "CU Low Angle",
        "pad_before": 0.35,
        "pad_after": 0.45,
        "ambience": "night_ext",
        "sfx": [],
        "lines": [
            ("Bang Jago", "Wibawa itu, Doel, bukan dari otot doang. Tapi dari belahan rambut sosialita yang presisi di kaca spion motor."),
        ],
    },
    {
        "scene": 1,
        "shot": 3,
        "shot_id": "s01_03",
        "plate": "s01_pos_ronda",
        "camera": "MS OTS",
        "pad_before": 0.3,
        "pad_after": 0.45,
        "ambience": "night_ext",
        "sfx": [("coffee", 0.25)],
        "lines": [
            ("Doel", "Mantap Bang Jago. Kopi itemnya masih anget, rokok nyala, aman sentosa. Asal jangan ada tukang sayur lewat aja malam ini."),
        ],
    },
    {
        "scene": 1,
        "shot": 4,
        "shot_id": "s01_04",
        "plate": "s01_pos_ronda",
        "camera": "FS High Angle",
        "pad_before": 0.25,
        "pad_after": 1.15,
        "ambience": "night_ext",
        "sfx": [("horn", -0.85), ("boing", 0.45)],
        "badge": {"label": "PANIK!", "offset": 0.45, "duration": 1.5},
        "lines": [
            ("Doel", "Loh, suara motor tua itu... jangan-jangan Mbak Ratna!"),
            ("Bang Jago", "Aduh gawat! Bilang aja aku lagi patroli ke luar negeri, Doel! Cepat tutup pintu!"),
        ],
    },
    # --- ADEGAN 2: EXT. Jalan Desa (Malam) ---
    {
        "scene": 2,
        "shot": 1,
        "shot_id": "s02_01",
        "plate": "s02_jalan_desa_ratna",
        "camera": "MLS Eye Level",
        "pad_before": 0.65,
        "pad_after": 0.5,
        "ambience": "night_ext",
        "sfx": [("horn", 0.15)],
        "lines": [
            ("Mbak Ratna", "Permisi malam-malam! Sayur segar, kangkung, tempe, tahu bulat... sekalian ada misi penagihan nasional!"),
        ],
    },
    {
        "scene": 2,
        "shot": 2,
        "shot_id": "s02_02",
        "plate": "s02_jalan_desa_ratna",
        "camera": "CU Low Angle",
        "pad_before": 0.25,
        "pad_after": 0.45,
        "ambience": "night_ext",
        "sfx": [("boing", 0.3)],
        "lines": [
            ("Mbak Ratna", "Doel, jangan sok sibuk ngaduk kopi. Mana itu preman berambut rapi yang ngaku jagoan sekampung?"),
        ],
    },
    {
        "scene": 2,
        "shot": 3,
        "shot_id": "s02_03",
        "plate": "s02_jalan_desa_ratna",
        "camera": "MS POV Mbak Ratna",
        "pad_before": 0.3,
        "pad_after": 0.45,
        "ambience": "night_ext",
        "sfx": [],
        "lines": [
            ("Bang Jago", "Ehem. Siapa yang nyari saya? Sebagai tokoh penting Desa Sukamaju, saya sedang sibuk mengurus stabilitas keamanan."),
        ],
    },
    {
        "scene": 2,
        "shot": 4,
        "shot_id": "s02_04",
        "plate": "s02_jalan_desa_ratna",
        "camera": "TS Eye Level",
        "pad_before": 0.25,
        "pad_after": 0.65,
        "ambience": "night_ext",
        "sfx": [("boing", 0.6)],
        "badge": {"label": "UTANG!", "offset": 0.55, "duration": 1.6},
        "lines": [
            ("Mbak Ratna", "Halah, stabilitas keamanan apaan! Utang kerupuk seribu perak dari bulan lalu kapan dibayar, Bang Jago?"),
            ("Bang Jago", "Seribu doang diributin, Mbak! Nanti cair dari Pak RT saya bayar sekalian sama bunganya... mungkin!"),
        ],
    },
    # --- ADEGAN 3: INT. Rumah Pak RT (Malam) ---
    {
        "scene": 3,
        "shot": 1,
        "shot_id": "s03_01",
        "plate": "s03_rumah_pak_rt",
        "camera": "MS Eye Level",
        "pad_before": 0.55,
        "pad_after": 0.4,
        "ambience": "interior",
        "sfx": [("coffee", 0.2)],
        "lines": [
            ("Pak RT", "Wah, malam-malam datang ke rumah saya. Kalian ini petugas ronda paling berdedikasi, ya? Duduk, ngopi dulu."),
        ],
    },
    {
        "scene": 3,
        "shot": 2,
        "shot_id": "s03_02",
        "plate": "s03_rumah_pak_rt",
        "camera": "CU POV Jago",
        "pad_before": 0.3,
        "pad_after": 0.5,
        "ambience": "interior",
        "sfx": [],
        "lines": [
            ("Pak RT", "Ini uang kopi dari kas desa untuk bulan ini. Totalnya dua ribu perak, bagi dua ya. Jangan lupa tanda tangan kuitansi seratus ribu."),
        ],
    },
    {
        "scene": 3,
        "shot": 3,
        "shot_id": "s03_03",
        "plate": "s03_rumah_pak_rt",
        "camera": "TS Eye Level",
        "pad_before": 0.25,
        "pad_after": 0.8,
        "ambience": "interior",
        "sfx": [("boing", 0.3)],
        "badge": {"label": "KAGET!", "offset": 0.25, "duration": 1.6},
        "lines": [
            ("Bang Jago", "Lho, Pak RT! Ini koin dua ribu perak buat berdua? Harga parkir motor aja kalah!"),
            ("Doel", "Berarti bagianku seribu, Bang. Pas banget buat bayar kerupuk Mbak Ratna!"),
        ],
    },
    # --- ADEGAN 4: EXT. Jalan Desa (Malam) ---
    {
        "scene": 4,
        "shot": 1,
        "shot_id": "s04_01",
        "plate": "s04_jalan_desa_pulang",
        "camera": "MLS Tracking",
        "pad_before": 0.55,
        "pad_after": 0.45,
        "ambience": "night_ext",
        "sfx": [],
        "lines": [
            ("Narator", "Di bawah sinar bulan sabit Desa Sukamaju, dua pahlawan ronda pulang dengan dompet tipis tapi langkah tetap gaya."),
        ],
    },
    {
        "scene": 4,
        "shot": 2,
        "shot_id": "s04_02",
        "plate": "s04_jalan_desa_pulang",
        "camera": "CU Eye Level",
        "pad_before": 0.3,
        "pad_after": 0.45,
        "ambience": "night_ext",
        "sfx": [],
        "lines": [
            ("Bang Jago", "Doel, hidup memang keras ya. Gaya udah kayak konglomerat, tapi utang seribu perak masih menghantui masa depan."),
        ],
    },
    {
        "scene": 4,
        "shot": 3,
        "shot_id": "s04_03",
        "plate": "s04_jalan_desa_pulang",
        "camera": "MS Eye Level",
        "pad_before": 0.25,
        "pad_after": 0.45,
        "ambience": "night_ext",
        "sfx": [],
        "lines": [
            ("Doel", "Santai aja, Bang. Yang penting rambut tetep klimis, hati tetep adem. Besok kita ronda lagi sambil ngutang gorengan."),
        ],
    },
    {
        "scene": 4,
        "shot": 4,
        "shot_id": "s04_04",
        "plate": "s04_jalan_desa_pulang",
        "camera": "WS High Angle",
        "pad_before": 0.35,
        "pad_after": 2.1,
        "ambience": "night_ext",
        "sfx": [("horn", -1.35)],
        "lines": [
            ("Bang Jago", "Hahaha! Nah gitu dong, sahabat sejati!"),
            ("Mbak Ratna", "Bang Jago! Jangan kabur, kerupuknya belum lunas!"),
        ],
    },
]


def _ffmpeg_mp3_to_wav(mp3_path: Path, wav_path: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(mp3_path),
            "-ar",
            str(SR),
            "-ac",
            "1",
            str(wav_path),
        ],
        check=True,
    )


async def synth_line(speaker: str, text: str, tmp_dir: Path, idx: int) -> tuple[np.ndarray, list[dict[str, Any]]]:
    cfg = VOICES[speaker]
    mp3_path = tmp_dir / f"line_{idx:03d}.mp3"
    wav_path = tmp_dir / f"line_{idx:03d}.wav"

    comm = edge_tts.Communicate(
        text=text,
        voice=cfg["voice"],
        pitch=cfg["pitch"],
        rate=cfg["rate"],
    )
    word_events: list[dict[str, Any]] = []
    with mp3_path.open("wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                offset_s = float(chunk.get("offset", 0)) / 10_000_000.0
                dur_s = float(chunk.get("duration", 0)) / 10_000_000.0
                w_txt = str(chunk.get("text", "")).strip()
                if w_txt:
                    word_events.append({
                        "word": w_txt,
                        "start": offset_s,
                        "end": offset_s + max(0.06, dur_s),
                    })

    _ffmpeg_mp3_to_wav(mp3_path, wav_path)
    data, sr = sf.read(str(wav_path), dtype="float32")
    if data.ndim > 1:
        data = np.mean(data, axis=1)
    assert sr == SR

    # Trim slight leading/trailing silence while keeping natural breath
    abs_d = np.abs(data)
    thr = 0.008
    nz = np.where(abs_d > thr)[0]
    trim_lead = 0.0
    if len(nz) > 0:
        i0 = max(0, int(nz[0]) - int(0.04 * SR))
        i1 = min(len(data), int(nz[-1]) + int(0.09 * SR))
        trim_lead = i0 / SR
        data = data[i0:i1]
    dur = len(data) / SR

    # Build/normalize word timings
    tokens = [t for t in text.split() if t]
    if word_events and len(word_events) >= max(2, len(tokens) // 2):
        # Adjust by trimmed leading silence and clamp within [0, dur]
        words_out = []
        for we in word_events:
            ws = max(0.0, min(dur - 0.04, we["start"] - trim_lead))
            we_t = max(ws + 0.05, min(dur, we["end"] - trim_lead))
            words_out.append({"word": we["word"], "start": ws, "end": we_t})
    else:
        # Proportional distribution fallback based on character length
        weights = [max(2, len(t.strip(".,!?;:\"'"))) for t in tokens]
        total_w = float(sum(weights)) or 1.0
        cur = 0.0
        words_out = []
        for tok, w in zip(tokens, weights):
            wd = (w / total_w) * dur
            words_out.append({"word": tok, "start": cur, "end": cur + wd})
            cur += wd

    return data, words_out


def synth_crickets(duration_s: float) -> np.ndarray:
    """Subtle night village crickets ambience."""
    n = int(duration_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Two layered high-pitched cricket carriers with rhythmic chirp gating
    c1 = np.sin(2.0 * np.pi * 4120.0 * t) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 24.0 * t))
    gate1 = np.clip(np.sin(2.0 * np.pi * 1.35 * t) * 2.2 - 0.6, 0.0, 1.0)
    c2 = np.sin(2.0 * np.pi * 4890.0 * t) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 28.0 * t))
    gate2 = np.clip(np.sin(2.0 * np.pi * 0.92 * (t + 0.45)) * 2.4 - 0.85, 0.0, 1.0)
    sig = 0.55 * c1 * gate1 + 0.45 * c2 * gate2
    return (sig * 0.028).astype(np.float32)


def synth_horn() -> np.ndarray:
    """Classic old motorcycle double horn: 'Tiiin... tiiin...'."""
    total = int(1.15 * SR)
    out = np.zeros(total, dtype=np.float32)
    for start_s, dur_s in ((0.0, 0.34), (0.48, 0.42)):
        i0 = int(start_s * SR)
        m = int(dur_s * SR)
        t = np.arange(m, dtype=np.float32) / SR
        env = np.minimum(t / 0.015, 1.0) * np.minimum((dur_s - t) / 0.03, 1.0)
        # Reedy vintage horn harmonics (flat-ish dual tone)
        tone = (
            0.55 * np.sin(2 * np.pi * 440.0 * t)
            + 0.32 * np.sin(2 * np.pi * 554.0 * t)
            + 0.25 * np.sin(2 * np.pi * 880.0 * t)
            + 0.12 * np.sin(2 * np.pi * 1320.0 * t)
        )
        tone = np.tanh(tone * 1.45) * env * 0.32
        out[i0 : i0 + m] += tone
    return out


def synth_coffee_clink() -> np.ndarray:
    """Ceramic coffee cup clink + subtle sip."""
    m = int(0.45 * SR)
    t = np.arange(m, dtype=np.float32) / SR
    ring = (
        np.sin(2 * np.pi * 2180.0 * t) * np.exp(-t * 28.0)
        + 0.6 * np.sin(2 * np.pi * 3420.0 * t) * np.exp(-t * 36.0)
        + 0.35 * np.sin(2 * np.pi * 4850.0 * t) * np.exp(-t * 48.0)
    ) * 0.24
    # Second tiny clink
    s0 = int(0.11 * SR)
    t2 = t[: m - s0]
    ring[s0:] += np.sin(2 * np.pi * 2340.0 * t2) * np.exp(-t2 * 32.0) * 0.12
    return ring.astype(np.float32)


def synth_whip_pan() -> np.ndarray:
    """Fast swoosh/whoosh transition between scenes."""
    dur = 0.42
    m = int(dur * SR)
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(m).astype(np.float32)
    # Simple moving-average smoothing swept by envelope
    env = np.sin(np.pi * np.linspace(0.0, 1.0, m, dtype=np.float32)) ** 1.6
    # Modulated bandpass impression via cosine modulation
    t = np.arange(m, dtype=np.float32) / SR
    sweep = np.sin(2 * np.pi * (180.0 + 780.0 * np.sin(np.pi * t / dur)) * t)
    out = (noise * 0.18 + sweep * 0.16) * env
    # Light low-pass smoothing
    kernel = np.ones(11, dtype=np.float32) / 11.0
    out = np.convolve(out, kernel, mode="same")
    return (out * 0.62).astype(np.float32)


def synth_boing() -> np.ndarray:
    """Comedic pop/boing reaction SFX."""
    dur = 0.38
    m = int(dur * SR)
    t = np.arange(m, dtype=np.float32) / SR
    f = 220.0 + 460.0 * np.exp(-t * 14.0) * np.cos(2 * np.pi * 9.5 * t)
    phase = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(t / 0.008, 1.0) * np.exp(-t * 6.8)
    sig = np.sin(phase) * env * 0.34
    # Tiny pop transient
    pop = np.sin(2 * np.pi * 980.0 * t) * np.exp(-t * 85.0) * 0.25
    return (sig + pop).astype(np.float32)


def synth_comedy_bgm(duration_s: float) -> np.ndarray:
    """Light rhythmic comedy gamelan / koplo-inspired background loop."""
    n = int(duration_s * SR)
    out = np.zeros(n, dtype=np.float32)
    bpm = 112.0
    step_s = 60.0 / bpm / 2.0  # 8th-note steps
    step_n = int(step_s * SR)

    # Slendro/pelog-flavored bright comedy pentatonic frequencies (Hz)
    scale = [261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 587.33, 659.25]
    mel_pattern = [0, 2, 3, 2, 4, 3, 2, 1, 0, 3, 4, 5, 4, 3, 2, 0]
    bass_pattern = [0, -1, 0, -1, 3, -1, 2, -1, 0, -1, 0, -1, 4, -1, 3, -1]
    total_steps = math.ceil(duration_s / step_s)

    for s in range(total_steps):
        i0 = s * step_n
        if i0 >= n:
            break
        # Gamelan metallophone pluck
        note_idx = mel_pattern[s % len(mel_pattern)]
        freq = scale[note_idx]
        m = min(int(0.42 * SR), n - i0)
        t = np.arange(m, dtype=np.float32) / SR
        pluck = (
            np.sin(2 * np.pi * freq * t)
            + 0.35 * np.sin(2 * np.pi * freq * 2.01 * t)
            + 0.14 * np.sin(2 * np.pi * freq * 3.03 * t)
        ) * np.exp(-t * 8.5) * (0.14 if s % 2 == 0 else 0.09)
        out[i0 : i0 + m] += pluck

        # Light koplo kendang kick on beats
        b_idx = bass_pattern[s % len(bass_pattern)]
        if b_idx >= 0:
            mb = min(int(0.18 * SR), n - i0)
            tb = np.arange(mb, dtype=np.float32) / SR
            f_drop = 155.0 * np.exp(-tb * 28.0) + 64.0
            ph = 2 * np.pi * np.cumsum(f_drop) / SR
            kick = np.sin(ph) * np.exp(-tb * 14.0) * 0.22
            out[i0 : i0 + mb] += kick
        elif s % 4 == 3:
            # Tiny 'tak' percussive tap
            mt = min(int(0.06 * SR), n - i0)
            tt = np.arange(mt, dtype=np.float32) / SR
            tak = np.sin(2 * np.pi * 620.0 * tt) * np.exp(-tt * 55.0) * 0.09
            out[i0 : i0 + mt] += tak

    # Gentle fade in/out
    fi = min(int(1.2 * SR), n // 6)
    fo = min(int(2.2 * SR), n // 6)
    out[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    out[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    return out


def mix_add(buf: np.ndarray, clip: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    i0 = int(round(start_s * SR))
    if i0 < 0:
        clip = clip[-i0:]
        i0 = 0
    if i0 >= len(buf) or len(clip) == 0:
        return
    m = min(len(clip), len(buf) - i0)
    buf[i0 : i0 + m] += clip[:m] * gain


async def main() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="jagal_gabut_tts_"))
    vo_chunks: list[tuple[float, float, np.ndarray]] = []
    timeline_shots: list[dict[str, Any]] = []
    timeline_lines: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []

    cursor = 0.0
    line_idx = 0
    prev_scene = None

    sfx_horn = synth_horn()
    sfx_coffee = synth_coffee_clink()
    sfx_whip = synth_whip_pan()
    sfx_boing = synth_boing()

    sfx_placements: list[tuple[str, float]] = []

    for shot in SCRIPT_SHOTS:
        sc = shot["scene"]
        if prev_scene is not None and sc != prev_scene:
            # Whip-pan transition between scenes
            events.append({"type": "whip_pan", "time": round(cursor, 3)})
            sfx_placements.append(("whip", cursor - 0.16))
        prev_scene = sc

        shot_start = cursor
        cursor += float(shot.get("pad_before", 0.3))
        shot_lines: list[dict[str, Any]] = []

        for speaker, text in shot["lines"]:
            wav, words = await synth_line(speaker, text, tmp_dir, line_idx)
            line_idx += 1
            l_start = cursor
            l_end = l_start + len(wav) / SR
            vo_chunks.append((l_start, l_end, wav))
            abs_words = [
                {
                    "word": w["word"],
                    "start": round(l_start + w["start"], 3),
                    "end": round(l_start + w["end"], 3),
                }
                for w in words
            ]
            line_obj = {
                "start": round(l_start, 3),
                "end": round(l_end, 3),
                "scene": sc,
                "shot": shot["shot"],
                "shot_id": shot["shot_id"],
                "speaker": speaker,
                "text": text,
                "words": abs_words,
            }
            timeline_lines.append(line_obj)
            shot_lines.append(line_obj)
            cursor = l_end + 0.24  # crisp conversational beat between lines

        cursor += float(shot.get("pad_after", 0.4))
        shot_end = cursor

        for sfx_name, offset in shot.get("sfx", []):
            t_sfx = (shot_end + offset) if offset < 0 else (shot_start + offset)
            sfx_placements.append((sfx_name, t_sfx))
            events.append({"type": f"sfx_{sfx_name}", "time": round(t_sfx, 3)})

        if "badge" in shot:
            b = shot["badge"]
            b_t = shot_start + float(b["offset"])
            events.append({
                "type": "badge",
                "label": b["label"],
                "time": round(b_t, 3),
                "end": round(b_t + float(b["duration"]), 3),
            })

        timeline_shots.append({
            "scene": sc,
            "shot": shot["shot"],
            "shot_id": shot["shot_id"],
            "plate": shot["plate"],
            "camera": shot["camera"],
            "ambience": shot.get("ambience", "night_ext"),
            "start": round(shot_start, 3),
            "end": round(shot_end, 3),
            "duration": round(shot_end - shot_start, 3),
            "lines_count": len(shot_lines),
        })

    total_duration = cursor
    total_samples = int(math.ceil(total_duration * SR))

    vo_track = np.zeros(total_samples, dtype=np.float32)
    for l_start, _l_end, wav in vo_chunks:
        mix_add(vo_track, wav, l_start, gain=1.0)

    # Normalize VO track to clear dialog RMS
    vo_nz = vo_track[np.abs(vo_track) > 0.01]
    vo_rms = float(np.sqrt(np.mean(vo_nz ** 2))) if len(vo_nz) > 0 else 0.1
    if vo_rms > 1e-6:
        vo_track *= (0.19 / vo_rms)

    # BGM set ~ -18 dB below VO RMS
    bgm_track = synth_comedy_bgm(total_duration)
    bgm_rms = float(np.sqrt(np.mean(bgm_track ** 2))) or 0.05
    target_bgm_rms = 0.19 * (10 ** (-18.0 / 20.0))
    bgm_track *= (target_bgm_rms / bgm_rms)

    # Crickets ambience (louder outside, softer inside Pak RT house)
    amb_track = synth_crickets(total_duration)
    amb_env = np.ones(total_samples, dtype=np.float32)
    for sh in timeline_shots:
        i0 = int(sh["start"] * SR)
        i1 = min(total_samples, int(sh["end"] * SR))
        if sh["ambience"] == "interior":
            amb_env[i0:i1] = 0.25
    amb_track *= amb_env

    # SFX track
    sfx_track = np.zeros(total_samples, dtype=np.float32)
    sfx_map = {
        "horn": (sfx_horn, 0.72),
        "coffee": (sfx_coffee, 0.70),
        "whip": (sfx_whip, 0.58),
        "boing": (sfx_boing, 0.65),
    }
    for s_name, t_s in sfx_placements:
        clip, g = sfx_map[s_name]
        mix_add(sfx_track, clip, t_s, gain=g)

    # Stereo mix (subtle width on BGM & crickets, centered VO)
    left = vo_track + sfx_track + bgm_track * 0.96 + amb_track * 1.05
    right = vo_track + sfx_track + bgm_track * 1.04 + np.roll(amb_track, int(0.012 * SR)) * 0.95
    stereo = np.stack([left, right], axis=1)

    # Soft peak limiter at -1 dBFS (~0.891) without clipping
    peak = float(np.max(np.abs(stereo))) if len(stereo) else 0.0
    if peak > 0.891:
        stereo = np.tanh(stereo / peak * 1.15) * (0.891 / math.tanh(1.15))
    elif peak > 0.01:
        stereo *= (0.87 / peak)

    wav_out = AUDIO_DIR / "jagal_gabut_master.wav"
    sf.write(str(wav_out), stereo, SR, subtype="PCM_16")

    timeline = {
        "title": "Jagal Gabut — Desa Sukamaju",
        "sample_rate": SR,
        "total_duration": round(total_duration, 3),
        "total_lines": len(timeline_lines),
        "total_shots": len(timeline_shots),
        "shots": timeline_shots,
        "lines": timeline_lines,
        "events": sorted(events, key=lambda e: e["time"]),
    }
    tl_out = AUDIO_DIR / "timeline.json"
    tl_out.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"OK master WAV: {wav_out} ({total_duration:.2f}s, peak={np.max(np.abs(stereo)):.3f})")
    print(f"OK timeline:   {tl_out} ({len(timeline_shots)} shots, {len(timeline_lines)} lines)")


if __name__ == "__main__":
    asyncio.run(main())
