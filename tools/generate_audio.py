"""Generate lush, joyful fairytale music & SFX for Wolkenrace v5!
Uses pure Python DSP synthesis (harp plucks, celesta bells, warm flute lead,
marimba/pizzicato bass, soft percussion, filtered wind loops, stereo shimmer reverb)
and encodes looping music tracks to compact MP3 via ffmpeg:
  - menu_music.mp3   (Dreamy fairy title waltz in F major)
  - race_sunny.mp3   (Soaring bright C-major cloud race theme, 140 BPM)
  - race_sunset.mp3  (Warm golden-hour G-major rainbow sunset theme, 136 BPM)
  - race_starry.mp3  (Sparkling fast D-major starlight express theme, 146 BPM)
Plus 16 custom fairy SFX WAVs (star pickup, slipstream, overtake, boost-start, rings, clouds, fanfares).
"""
import math
import os
import random
import struct
import subprocess
import wave

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TOOLS_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "godot", "assets", "audio")
SR = 44100
os.makedirs(OUT_DIR, exist_ok=True)


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def save_wav_mono(filename: str, samples: list[float], peak_target: float = 0.88):
    path = os.path.join(OUT_DIR, filename)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = peak_target / peak if peak > 1e-6 else 1.0
    raw = bytearray(len(samples) * 2)
    idx = 0
    for s in samples:
        v = max(-1.0, min(1.0, s * scale))
        struct.pack_into("<h", raw, idx, int(v * 32767))
        idx += 2
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(raw)
    print(f"[WAV] {filename} ({len(samples) / SR:.2f}s)")
    return path


def save_music_mp3(filename: str, left: list[float], right: list[float], peak_target: float = 0.86):
    """Write stereo WAV then convert to compact 128kbps MP3 via ffmpeg, cleaning up temp WAV."""
    wav_tmp = os.path.join(OUT_DIR, f"_tmp_{filename}.wav")
    mp3_path = os.path.join(OUT_DIR, filename)
    n = min(len(left), len(right))
    peak = max(max((abs(s) for s in left[:n]), default=1.0), max((abs(s) for s in right[:n]), default=1.0))
    scale = peak_target / peak if peak > 1e-6 else 1.0
    raw = bytearray(n * 4)
    idx = 0
    for i in range(n):
        vl = max(-1.0, min(1.0, left[i] * scale))
        vr = max(-1.0, min(1.0, right[i] * scale))
        struct.pack_into("<hh", raw, idx, int(vl * 32767), int(vr * 32767))
        idx += 4
    with wave.open(wav_tmp, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(raw)

    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_tmp, "-b:a", "128k", mp3_path],
        check=True,
    )
    os.remove(wav_tmp)
    kb = os.path.getsize(mp3_path) // 1024
    print(f"[MP3] {filename} ({n / SR:.2f}s, {kb} KB)")


def add_stereo(buf_l: list[float], buf_r: list[float], start_sec: float, samples: list[float], pan: float = 0.0):
    """Mix mono samples into stereo buffer with wrap-around for seamless music loops!"""
    n_tot = len(buf_l)
    st = int(start_sec * SR) % n_tot
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    for i, s in enumerate(samples):
        pos = (st + i) % n_tot
        buf_l[pos] += s * gl
        buf_r[pos] += s * gr


def add_mono(buf: list[float], start_sec: float, samples: list[float]):
    st = int(start_sec * SR)
    end = min(len(buf), st + len(samples))
    for i in range(max(0, st), end):
        buf[i] += samples[i - st]


def synth_bell(freq: float, dur: float, amp: float = 0.45, brightness: float = 1.0) -> list[float]:
    """Sparkling fairy celesta / music-box bell tone."""
    n = int(SR * dur)
    out = [0.0] * n
    w = 2.0 * math.pi * freq / SR
    for i in range(n):
        t = i / SR
        att = min(1.0, t / 0.005)
        d1 = math.exp(-t * 4.2)
        d2 = math.exp(-t * 8.5)
        d3 = math.exp(-t * 14.0)
        s = (
            math.sin(w * i) * d1
            + 0.38 * brightness * math.sin(w * 2.0 * i) * d2
            + 0.18 * brightness * math.sin(w * 3.0 * i + 0.4) * d3
            + 0.08 * brightness * math.sin(w * 4.01 * i) * math.exp(-t * 18.0)
        )
        out[i] = s * att * amp
    return out


def synth_marimba(freq: float, dur: float, amp: float = 0.40) -> list[float]:
    """Warm wooden sunset marimba strike with rich fourth harmonic."""
    n = int(SR * dur)
    out = [0.0] * n
    w = 2.0 * math.pi * freq / SR
    for i in range(n):
        t = i / SR
        att = min(1.0, t / 0.004)
        s = (
            0.84 * math.sin(w * i) * math.exp(-t * 7.5)
            + 0.24 * math.sin(w * 4.0 * i) * math.exp(-t * 24.0)
            + 0.08 * math.sin(w * 2.0 * i) * math.exp(-t * 12.0)
        )
        out[i] = s * att * amp
    return out


def synth_harp(freq: float, dur: float, amp: float = 0.38) -> list[float]:
    """Warm resonant fairy harp pluck."""
    n = int(SR * dur)
    out = [0.0] * n
    w = 2.0 * math.pi * freq / SR
    for i in range(n):
        t = i / SR
        att = min(1.0, t / 0.006)
        env = math.exp(-t * 3.6)
        s = (
            0.78 * math.sin(w * i)
            + 0.32 * math.sin(w * 2.0 * i) * math.exp(-t * 4.5)
            + 0.14 * math.sin(w * 3.0 * i) * math.exp(-t * 7.5)
            + 0.06 * math.sin(w * 4.0 * i) * math.exp(-t * 11.0)
        )
        out[i] = s * att * env * amp
    return out


def synth_flute(freq: float, dur: float, amp: float = 0.32) -> list[float]:
    """Airy soaring fairytale flute lead with gentle vibrato."""
    n = int(SR * dur)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / SR
        att = min(1.0, t / 0.045)
        rel = min(1.0, max(0.0, (dur - t) / 0.06))
        vib = 1.0 + 0.0065 * math.sin(2.0 * math.pi * 5.6 * t) * min(1.0, t / 0.15)
        phase += 2.0 * math.pi * freq * vib / SR
        s = 0.85 * math.sin(phase) + 0.18 * math.sin(phase * 2.0) + 0.04 * math.sin(phase * 3.0)
        out[i] = s * att * rel * amp
    return out


def synth_bass(freq: float, dur: float, amp: float = 0.42) -> list[float]:
    """Bouncy warm pizzicato/marimba bass."""
    n = int(SR * dur)
    out = [0.0] * n
    w = 2.0 * math.pi * freq / SR
    for i in range(n):
        t = i / SR
        att = min(1.0, t / 0.008)
        env = math.exp(-t * 6.5)
        s = 0.86 * math.sin(w * i) + 0.24 * math.sin(w * 2.0 * i) * math.exp(-t * 9.0)
        out[i] = s * att * env * amp
    return out


def synth_pad(freq: float, dur: float, amp: float = 0.14) -> list[float]:
    """Lush soft shimmering sky chord pad."""
    n = int(SR * dur)
    out = [0.0] * n
    w1 = 2.0 * math.pi * freq / SR
    w2 = 2.0 * math.pi * (freq * 1.003) / SR
    for i in range(n):
        t = i / SR
        att = min(1.0, t / 0.25)
        rel = min(1.0, max(0.0, (dur - t) / 0.30))
        s = 0.5 * (math.sin(w1 * i) + math.sin(w2 * i)) + 0.14 * math.sin(w1 * 2.0 * i)
        out[i] = s * att * rel * amp
    return out


def synth_shaker(dur: float = 0.055, amp: float = 0.12, seed: int = 1) -> list[float]:
    rng = random.Random(seed)
    n = int(SR * dur)
    out = [0.0] * n
    prev = 0.0
    for i in range(n):
        t = i / SR
        raw = rng.uniform(-1.0, 1.0)
        hp = raw - 0.72 * prev
        prev = raw
        env = min(1.0, t / 0.006) * math.exp(-t * 48.0)
        out[i] = hp * env * amp
    return out


def synth_kick(dur: float = 0.14, amp: float = 0.38) -> list[float]:
    n = int(SR * dur)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / SR
        f = 58.0 + 115.0 * math.exp(-t * 36.0)
        phase += 2.0 * math.pi * f / SR
        env = min(1.0, t / 0.004) * math.exp(-t * 22.0)
        out[i] = math.sin(phase) * env * amp
    return out


def apply_light_reverb_loop(left: list[float], right: list[float], wet: float = 0.20):
    """Lightweight circular multi-tap stereo shimmer reverb (seamless for loops!)."""
    n = len(left)
    taps = [(int(0.057 * SR), 0.45), (int(0.113 * SR), 0.32), (int(0.179 * SR), 0.22), (int(0.247 * SR), 0.15)]
    ol = list(left)
    or_ = list(right)
    for d, g in taps:
        w = wet * g
        for i in range(n):
            ol[i] += right[(i - d) % n] * w
            or_[i] += left[(i - d) % n] * w
    return ol, or_


# ==================== SOUND EFFECTS ====================

def make_sfx_all():
    # 1. Countdown tick (bright friendly bell)
    save_wav_mono("countdown_tick.wav", synth_bell(659.25, 0.26, 0.75, 1.1))

    # 2. Countdown GO! (triumphant chord + quick magical whoosh)
    dur = 0.75
    buf = [0.0] * int(SR * dur)
    for idx, m in enumerate((72, 76, 79, 84)):
        add_mono(buf, idx * 0.028, synth_bell(midi_to_hz(m), 0.58, 0.48, 1.25))
    rng = random.Random(101)
    prev = 0.0
    for i in range(len(buf)):
        t = i / SR
        p = t / dur
        prev = 0.72 * prev + 0.28 * rng.uniform(-1.0, 1.0)
        buf[i] += prev * math.sin(min(1.0, p * 2.2) * math.pi) * math.exp(-t * 3.8) * 0.22
    save_wav_mono("countdown_go.wav", buf)

    # 3. Ring Gold (sparkling upward chime + crisp speed whoosh)
    dur = 0.52
    buf = [0.0] * int(SR * dur)
    for idx, m in enumerate((76, 81, 88)):
        add_mono(buf, idx * 0.036, synth_bell(midi_to_hz(m), 0.42, 0.52, 1.35))
    rng = random.Random(202)
    prev = 0.0
    for i in range(len(buf)):
        t = i / SR
        prev = 0.68 * prev + 0.32 * rng.uniform(-1.0, 1.0)
        env = min(1.0, t / 0.025) * math.exp(-t * 7.5)
        buf[i] += prev * env * 0.32
    save_wav_mono("ring_gold.wav", buf)

    # 4. Ring Rainbow (ecstatic 6-note rainbow sparkle cascade + big turbo surge!)
    dur = 0.85
    buf = [0.0] * int(SR * dur)
    for idx, m in enumerate((72, 76, 79, 84, 88, 91, 96)):
        add_mono(buf, idx * 0.038, synth_bell(midi_to_hz(m), 0.55, 0.42, 1.5))
    rng = random.Random(303)
    prev = 0.0
    phase = 0.0
    for i in range(len(buf)):
        t = i / SR
        f = 320.0 + 720.0 * min(1.0, t / 0.42)
        phase += 2.0 * math.pi * f / SR
        prev = 0.65 * prev + 0.35 * rng.uniform(-1.0, 1.0)
        env = min(1.0, t / 0.03) * math.exp(-t * 4.2)
        buf[i] += (prev * 0.38 + math.sin(phase) * 0.22) * env
    save_wav_mono("ring_rainbow.wav", buf)

    # 5. Cloud Bounce (soft adorable springy boing + fluffy puff!)
    dur = 0.34
    n = int(SR * dur)
    buf = [0.0] * n
    phase = 0.0
    rng = random.Random(404)
    prev = 0.0
    for i in range(n):
        t = i / SR
        p = t / dur
        f = 185.0 + 340.0 * (1.0 - (1.0 - p) ** 2.2) + 28.0 * math.sin(t * 48.0)
        phase += 2.0 * math.pi * f / SR
        env = min(1.0, t / 0.01) * ((1.0 - p) ** 1.5)
        prev = 0.80 * prev + 0.20 * rng.uniform(-1.0, 1.0)
        puff = prev * math.exp(-t * 16.0) * 0.34
        buf[i] = (math.sin(phase) * 0.72 + 0.20 * math.sin(phase * 2.0)) * env + puff
    save_wav_mono("cloud_bounce.wav", buf)

    # 6. Cloud Boost (mega turbo cloud launch!)
    dur = 0.56
    buf = [0.0] * int(SR * dur)
    phase = 0.0
    rng = random.Random(505)
    prev = 0.0
    for i in range(len(buf)):
        t = i / SR
        p = t / dur
        f = 220.0 + 620.0 * (p ** 0.75)
        phase += 2.0 * math.pi * f / SR
        env = min(1.0, t / 0.012) * ((1.0 - p) ** 1.35)
        prev = 0.72 * prev + 0.28 * rng.uniform(-1.0, 1.0)
        buf[i] = (math.sin(phase) * 0.58 + prev * 0.30) * env
    for idx, m in enumerate((79, 84, 91)):
        add_mono(buf, 0.04 + idx * 0.04, synth_bell(midi_to_hz(m), 0.38, 0.40, 1.35))
    save_wav_mono("cloud_boost.wav", buf)

    # 7. Wing Flap / Boost surge
    dur = 0.28
    n = int(SR * dur)
    buf = [0.0] * n
    rng = random.Random(606)
    prev = 0.0
    phase = 0.0
    for i in range(n):
        t = i / SR
        p = t / dur
        prev = 0.70 * prev + 0.30 * rng.uniform(-1.0, 1.0)
        f = 420.0 + 380.0 * p
        phase += 2.0 * math.pi * f / SR
        env = math.sin(p * math.pi) ** 1.15
        buf[i] = (prev * 0.48 + math.sin(phase) * 0.30) * env
    add_mono(buf, 0.02, synth_bell(midi_to_hz(86), 0.22, 0.25, 1.4))
    save_wav_mono("wing_flap.wav", buf)

    # 8. Updraft rescue breeze
    dur = 0.65
    buf = [0.0] * int(SR * dur)
    for idx, m in enumerate((67, 72, 76, 79)):
        add_mono(buf, idx * 0.07, synth_harp(midi_to_hz(m), 0.45, 0.42))
    save_wav_mono("updraft.wav", buf)

    # 9. Seamless high-speed airy wind loop (2.0s)
    dur = 2.0
    n = int(SR * dur)
    rng = random.Random(707)
    raw = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    buf = list(raw)
    for _ in range(4):
        nxt = [0.0] * n
        for i in range(n):
            nxt[i] = 0.25 * buf[(i - 1) % n] + 0.50 * buf[i] + 0.25 * buf[(i + 1) % n]
        buf = nxt
    out = []
    for i in range(n):
        t = i / SR
        lfo = 0.78 + 0.22 * math.sin(2.0 * math.pi * 1.0 * t)
        whistle = 0.08 * math.sin(2.0 * math.pi * (420.0 * t + 3.0 * math.sin(2.0 * math.pi * 0.5 * t)))
        out.append((buf[i] * 0.85 + whistle) * lfo * 0.75)
    save_wav_mono("wind_loop.wav", out, peak_target=0.72)

    # 10. Victory Fanfare (triumphant fairytale trophy ceremony!)
    dur = 3.2
    buf = [0.0] * int(SR * dur)
    fanfare = [
        (0.00, 72, 0.16), (0.14, 76, 0.16), (0.28, 79, 0.18), (0.46, 84, 0.36),
        (0.84, 79, 0.18), (1.02, 84, 0.95),
    ]
    for st, m, nd in fanfare:
        add_mono(buf, st, synth_flute(midi_to_hz(m), nd + 0.12, 0.45))
        add_mono(buf, st, synth_bell(midi_to_hz(m), nd + 0.55, 0.42, 1.35))
        add_mono(buf, st, synth_harp(midi_to_hz(m - 12), nd + 0.45, 0.32))
    gliss = [72, 74, 76, 79, 81, 84, 86, 88, 91, 96]
    for idx, m in enumerate(gliss):
        add_mono(buf, 1.08 + idx * 0.065, synth_bell(midi_to_hz(m), 1.1, 0.34, 1.45))
    for m in (60, 64, 67, 72):
        add_mono(buf, 1.02, synth_pad(midi_to_hz(m), 1.95, 0.20))
    save_wav_mono("victory_fanfare.wav", buf)

    # 11. Second Place cheerful silver medal chime
    dur = 2.0
    buf = [0.0] * int(SR * dur)
    for st, m in [(0.0, 69), (0.16, 72), (0.32, 76), (0.50, 79), (0.72, 84)]:
        add_mono(buf, st, synth_harp(midi_to_hz(m), 0.75, 0.45))
        add_mono(buf, st, synth_bell(midi_to_hz(m), 0.85, 0.36, 1.2))
    save_wav_mono("second_place.wav", buf)

    # 12. UI click & Fairy Select sparkle
    save_wav_mono("ui_click.wav", synth_bell(987.77, 0.14, 0.65, 1.25))
    buf = [0.0] * int(SR * 0.48)
    for idx, m in enumerate((76, 81, 84, 88)):
        add_mono(buf, idx * 0.045, synth_bell(midi_to_hz(m), 0.32, 0.45, 1.4))
    save_wav_mono("fairy_select.wav", buf)

    # 13. Star Pickup (dedicated magical 2-note twinkle chime!)
    buf = [0.0] * int(SR * 0.38)
    add_mono(buf, 0.00, synth_bell(midi_to_hz(84), 0.26, 0.55, 1.45))
    add_mono(buf, 0.055, synth_bell(midi_to_hz(91), 0.30, 0.58, 1.55))
    add_mono(buf, 0.00, synth_harp(midi_to_hz(79), 0.24, 0.28))
    save_wav_mono("star_pickup.wav", buf)

    # 14. Slipstream Trigger (breezy ascending shimmer rush!)
    dur = 0.62
    buf = [0.0] * int(SR * dur)
    rng = random.Random(808)
    prev = 0.0
    phase = 0.0
    for i in range(len(buf)):
        t = i / SR
        p = t / dur
        prev = 0.66 * prev + 0.34 * rng.uniform(-1.0, 1.0)
        f = 360.0 + 820.0 * (p ** 0.85)
        phase += 2.0 * math.pi * f / SR
        env = min(1.0, t / 0.04) * ((1.0 - p) ** 1.1)
        buf[i] = (prev * 0.44 + math.sin(phase) * 0.26) * env
    for idx, m in enumerate((74, 79, 86)):
        add_mono(buf, 0.03 + idx * 0.045, synth_bell(midi_to_hz(m), 0.36, 0.36, 1.4))
    save_wav_mono("slipstream.wav", buf)

    # 15. Overtake 1st Place Sting (joyful bright double-sparkle!)
    buf = [0.0] * int(SR * 0.55)
    for idx, m in enumerate((79, 84, 88)):
        add_mono(buf, idx * 0.055, synth_bell(midi_to_hz(m), 0.38, 0.48, 1.35))
        add_mono(buf, idx * 0.055, synth_flute(midi_to_hz(m), 0.22, 0.25))
    save_wav_mono("overtake.wav", buf)

    # 16. Super Boost-Start (rocket-fairy burst on GO!)
    dur = 0.82
    buf = [0.0] * int(SR * dur)
    phase = 0.0
    rng = random.Random(909)
    prev = 0.0
    for i in range(len(buf)):
        t = i / SR
        p = t / dur
        f = 240.0 + 960.0 * (p ** 0.7)
        phase += 2.0 * math.pi * f / SR
        prev = 0.68 * prev + 0.32 * rng.uniform(-1.0, 1.0)
        env = min(1.0, t / 0.02) * ((1.0 - p) ** 1.25)
        buf[i] = (math.sin(phase) * 0.42 + prev * 0.36) * env
    for idx, m in enumerate((72, 79, 84, 88, 96)):
        add_mono(buf, idx * 0.04, synth_bell(midi_to_hz(m), 0.48, 0.42, 1.5))
    save_wav_mono("boost_start.wav", buf)


# ==================== MUSIC TRACKS ====================

def make_menu_music():
    """Dreamy cheerful fairy title waltz/music-box in F major (8 bars at 112 BPM -> ~17.14s)."""
    bpm = 112.0
    beat = 60.0 / bpm
    beats_total = 32
    n = int(SR * beats_total * beat)
    L = [0.0] * n
    R = [0.0] * n

    chords = [
        (53, [65, 69, 72, 77]),  # F
        (55, [67, 70, 74, 79]),  # Gm7
        (57, [69, 72, 76, 81]),  # Am
        (58, [70, 74, 77, 82]),  # Bb
        (53, [65, 69, 72, 77]),  # F
        (50, [62, 65, 69, 74]),  # Dm
        (58, [70, 74, 77, 82]),  # Bb
        (60, [64, 67, 70, 76]),  # C7
    ]
    melody = [
        (0.0, 77, 1.0), (1.0, 81, 0.5), (1.5, 84, 1.0), (2.5, 81, 0.5), (3.0, 79, 1.0),
        (4.0, 79, 1.0), (5.0, 82, 0.5), (5.5, 86, 1.0), (6.5, 84, 0.5), (7.0, 81, 1.0),
        (8.0, 84, 1.5), (9.5, 81, 0.5), (10.0, 79, 1.0), (11.0, 77, 1.0),
        (12.0, 74, 1.0), (13.0, 77, 1.0), (14.0, 82, 1.5), (15.5, 81, 0.5),
        (16.0, 84, 1.0), (17.0, 86, 0.5), (17.5, 89, 1.5), (19.0, 86, 1.0),
        (20.0, 84, 1.0), (21.0, 81, 1.0), (22.0, 77, 1.5), (23.5, 79, 0.5),
        (24.0, 82, 1.0), (25.0, 81, 0.5), (25.5, 79, 0.5), (26.0, 77, 1.0), (27.0, 74, 1.0),
        (28.0, 76, 1.0), (29.0, 79, 1.0), (30.0, 81, 1.0), (31.0, 79, 1.0),
    ]

    for bar, (bass_m, arp) in enumerate(chords):
        t0 = bar * 4 * beat
        add_stereo(L, R, t0, synth_bass(midi_to_hz(bass_m), beat * 1.4, 0.36), pan=0.0)
        add_stereo(L, R, t0 + 2 * beat, synth_bass(midi_to_hz(bass_m + 7), beat * 1.2, 0.28), pan=0.0)
        for cm in arp[:3]:
            add_stereo(L, R, t0, synth_pad(midi_to_hz(cm), beat * 3.95, 0.11), pan=0.0)
        for step in range(8):
            m = arp[step % len(arp)]
            add_stereo(L, R, t0 + step * 0.5 * beat, synth_harp(midi_to_hz(m), beat * 0.9, 0.24), pan=-0.35 if step % 2 == 0 else 0.35)

    for bp, m, db in melody:
        t = bp * beat
        add_stereo(L, R, t, synth_bell(midi_to_hz(m), db * beat * 1.35, 0.34, 1.2), pan=0.18)
        add_stereo(L, R, t, synth_flute(midi_to_hz(m), db * beat * 0.92, 0.24), pan=-0.15)

    L, R = apply_light_reverb_loop(L, R, 0.24)
    save_music_mp3("menu_music.mp3", L, R)


def make_race_sunny():
    """Exhilarating bright Nintendo-style soaring cloud-race theme in C major (140 BPM, 16 bars)."""
    bpm = 140.0
    beat = 60.0 / bpm
    beats_total = 64
    n = int(SR * beats_total * beat)
    L = [0.0] * n
    R = [0.0] * n

    chords = [
        (48, [60, 64, 67, 72]), (55, [62, 67, 71, 74]), (57, [60, 64, 69, 72]), (53, [60, 65, 69, 72]),
        (48, [60, 64, 67, 72]), (53, [60, 65, 69, 72]), (50, [62, 65, 69, 74]), (55, [62, 67, 71, 74]),
        (53, [60, 65, 69, 72]), (55, [62, 67, 71, 74]), (52, [64, 67, 71, 76]), (57, [64, 69, 72, 76]),
        (53, [60, 65, 69, 72]), (50, [62, 65, 69, 74]), (55, [62, 67, 71, 74]), (55, [65, 67, 71, 74]),
    ]

    melody = [
        (0.0, 76, 0.75), (0.75, 79, 0.75), (1.5, 84, 1.0), (2.5, 83, 0.5), (3.0, 79, 1.0),
        (4.0, 79, 0.75), (4.75, 83, 0.75), (5.5, 86, 1.0), (6.5, 83, 0.5), (7.0, 79, 1.0),
        (8.0, 81, 0.75), (8.75, 84, 0.75), (9.5, 88, 1.0), (10.5, 84, 0.5), (11.0, 81, 1.0),
        (12.0, 81, 1.0), (13.0, 79, 0.5), (13.5, 77, 0.5), (14.0, 76, 1.0), (15.0, 72, 1.0),
        (16.0, 76, 0.75), (16.75, 79, 0.75), (17.5, 84, 1.0), (18.5, 86, 0.5), (19.0, 88, 1.0),
        (20.0, 89, 1.0), (21.0, 88, 0.5), (21.5, 86, 0.5), (22.0, 84, 1.0), (23.0, 81, 1.0),
        (24.0, 86, 1.0), (25.0, 84, 0.5), (25.5, 81, 0.5), (26.0, 79, 1.0), (27.0, 77, 1.0),
        (28.0, 79, 1.5), (29.5, 83, 0.5), (30.0, 86, 1.5), (31.5, 83, 0.5),
        (32.0, 89, 1.0), (33.0, 88, 0.5), (33.5, 86, 0.5), (34.0, 84, 1.0), (35.0, 81, 1.0),
        (36.0, 86, 1.0), (37.0, 84, 0.5), (37.5, 83, 0.5), (38.0, 79, 1.5), (39.5, 83, 0.5),
        (40.0, 88, 1.0), (41.0, 86, 0.5), (41.5, 84, 0.5), (42.0, 83, 1.0), (43.0, 79, 1.0),
        (44.0, 84, 1.0), (45.0, 88, 1.0), (46.0, 91, 1.5), (47.5, 88, 0.5),
        (48.0, 89, 0.75), (48.75, 88, 0.75), (49.5, 86, 0.5), (50.0, 84, 1.0), (51.0, 81, 1.0),
        (52.0, 86, 0.75), (52.75, 84, 0.75), (53.5, 81, 0.5), (54.0, 79, 1.0), (55.0, 77, 1.0),
        (56.0, 79, 0.5), (56.5, 83, 0.5), (57.0, 86, 0.5), (57.5, 88, 0.5), (58.0, 91, 1.5), (59.5, 88, 0.5),
        (60.0, 86, 1.0), (61.0, 83, 1.0), (62.0, 79, 1.0), (63.0, 83, 1.0),
    ]

    for bar, (bass_m, arp) in enumerate(chords):
        t0 = bar * 4 * beat
        for b in range(4):
            tb = t0 + b * beat
            bm = bass_m if b % 2 == 0 else bass_m + 12
            add_stereo(L, R, tb, synth_bass(midi_to_hz(bm), beat * 0.65, 0.36), pan=0.0)
            if b % 2 == 0:
                add_stereo(L, R, tb, synth_kick(0.13, 0.30), pan=0.0)
            add_stereo(L, R, tb + 0.5 * beat, synth_shaker(0.048, 0.11, seed=bar * 10 + b), pan=0.25 if b % 2 == 0 else -0.25)
        for cm in arp[:3]:
            add_stereo(L, R, t0, synth_pad(midi_to_hz(cm), beat * 3.9, 0.085), pan=0.0)
        for step in range(8):
            m = arp[step % len(arp)] + (12 if step >= 4 else 0)
            add_stereo(L, R, t0 + step * 0.5 * beat, synth_harp(midi_to_hz(m), beat * 0.55, 0.21), pan=-0.42 if step % 2 == 0 else 0.42)

    for bp, m, db in melody:
        t = bp * beat
        add_stereo(L, R, t, synth_flute(midi_to_hz(m), db * beat * 0.92, 0.31), pan=-0.12)
        add_stereo(L, R, t, synth_bell(midi_to_hz(m), db * beat * 1.15, 0.26, 1.3), pan=0.18)

    L, R = apply_light_reverb_loop(L, R, 0.18)
    save_music_mp3("race_sunny.mp3", L, R)


def make_race_sunset():
    """Warm golden-hour Rainbow Evening race theme in G major (136 BPM, 16 bars, marimba + soaring flute + harp!)."""
    bpm = 136.0
    beat = 60.0 / bpm
    beats_total = 64
    n = int(SR * beats_total * beat)
    L = [0.0] * n
    R = [0.0] * n

    chords = [
        (55, [67, 71, 74, 79]),  # G
        (52, [64, 67, 71, 76]),  # Em7
        (48, [64, 67, 72, 76]),  # Cmaj7
        (50, [66, 69, 74, 78]),  # D
        (55, [67, 71, 74, 79]),  # G
        (59, [66, 71, 74, 78]),  # Bm7
        (48, [64, 67, 72, 76]),  # C
        (50, [66, 69, 72, 78]),  # D7
        (48, [64, 67, 72, 76]),  # C
        (50, [66, 69, 74, 78]),  # D
        (59, [66, 71, 74, 78]),  # Bm
        (52, [64, 67, 71, 76]),  # Em
        (57, [64, 69, 72, 76]),  # Am7
        (50, [66, 69, 74, 78]),  # D
        (55, [67, 71, 74, 79]),  # G
        (50, [67, 69, 72, 78]),  # D7sus
    ]

    melody = [
        (0.0, 79, 1.0), (1.0, 83, 0.5), (1.5, 86, 1.0), (2.5, 83, 0.5), (3.0, 81, 1.0),
        (4.0, 79, 1.0), (5.0, 76, 0.5), (5.5, 79, 1.0), (6.5, 83, 0.5), (7.0, 81, 1.0),
        (8.0, 79, 0.75), (8.75, 81, 0.75), (9.5, 83, 1.0), (10.5, 86, 0.5), (11.0, 88, 1.0),
        (12.0, 86, 1.5), (13.5, 83, 0.5), (14.0, 81, 1.5), (15.5, 79, 0.5),
        (16.0, 79, 1.0), (17.0, 83, 0.5), (17.5, 86, 1.0), (18.5, 88, 0.5), (19.0, 91, 1.0),
        (20.0, 90, 1.0), (21.0, 86, 1.0), (22.0, 83, 1.5), (23.5, 86, 0.5),
        (24.0, 88, 1.0), (25.0, 86, 0.5), (25.5, 83, 0.5), (26.0, 81, 1.0), (27.0, 79, 1.0),
        (28.0, 81, 1.5), (29.5, 83, 0.5), (30.0, 86, 1.5), (31.5, 83, 0.5),
        (32.0, 88, 1.0), (33.0, 86, 0.5), (33.5, 84, 0.5), (34.0, 83, 1.0), (35.0, 79, 1.0),
        (36.0, 86, 1.0), (37.0, 84, 0.5), (37.5, 81, 0.5), (38.0, 78, 1.5), (39.5, 81, 0.5),
        (40.0, 83, 0.75), (40.75, 86, 0.75), (41.5, 90, 1.0), (42.5, 86, 0.5), (43.0, 83, 1.0),
        (44.0, 88, 1.0), (45.0, 86, 0.5), (45.5, 83, 0.5), (46.0, 79, 1.5), (47.5, 83, 0.5),
        (48.0, 84, 1.0), (49.0, 83, 0.5), (49.5, 81, 0.5), (50.0, 79, 1.0), (51.0, 76, 1.0),
        (52.0, 81, 0.75), (52.75, 83, 0.75), (53.5, 86, 1.0), (54.5, 88, 0.5), (55.0, 90, 1.0),
        (56.0, 91, 1.5), (57.5, 88, 0.5), (58.0, 86, 1.0), (59.0, 83, 1.0),
        (60.0, 86, 1.0), (61.0, 84, 0.5), (61.5, 81, 0.5), (62.0, 79, 1.0), (63.0, 81, 1.0),
    ]

    for bar, (bass_m, arp) in enumerate(chords):
        t0 = bar * 4 * beat
        for b in range(4):
            tb = t0 + b * beat
            bm = bass_m if b % 2 == 0 else bass_m + 7
            add_stereo(L, R, tb, synth_bass(midi_to_hz(bm), beat * 0.70, 0.35), pan=0.0)
            if b % 2 == 0:
                add_stereo(L, R, tb, synth_kick(0.13, 0.28), pan=0.0)
            add_stereo(L, R, tb + 0.5 * beat, synth_shaker(0.050, 0.10, seed=bar * 17 + b), pan=-0.28 if b % 2 == 0 else 0.28)
        for cm in arp[:3]:
            add_stereo(L, R, t0, synth_pad(midi_to_hz(cm), beat * 3.9, 0.095), pan=0.0)
        # Warm syncopated sunset marimba + harp shimmer!
        for step in range(8):
            m = arp[step % len(arp)]
            add_stereo(L, R, t0 + step * 0.5 * beat, synth_marimba(midi_to_hz(m), beat * 0.48, 0.24), pan=0.38 if step % 2 == 0 else -0.38)
            if step % 2 == 0:
                add_stereo(L, R, t0 + step * 0.5 * beat, synth_harp(midi_to_hz(m + 12), beat * 0.75, 0.16), pan=-0.32 if step % 4 == 0 else 0.32)

    for bp, m, db in melody:
        t = bp * beat
        add_stereo(L, R, t, synth_flute(midi_to_hz(m), db * beat * 0.94, 0.33), pan=-0.10)
        add_stereo(L, R, t, synth_bell(midi_to_hz(m), db * beat * 1.12, 0.22, 1.15), pan=0.20)

    L, R = apply_light_reverb_loop(L, R, 0.22)
    save_music_mp3("race_sunset.mp3", L, R)


def make_race_starry():
    """Sparkling fast Starlight Express race theme in D major (146 BPM, 16 bars)."""
    bpm = 146.0
    beat = 60.0 / bpm
    beats_total = 64
    n = int(SR * beats_total * beat)
    L = [0.0] * n
    R = [0.0] * n

    chords = [
        (50, [62, 66, 69, 74]), (57, [64, 69, 73, 76]), (59, [62, 66, 71, 74]), (54, [61, 66, 69, 73]),
        (55, [62, 67, 71, 74]), (50, [62, 66, 69, 74]), (52, [64, 67, 71, 76]), (57, [64, 69, 73, 76]),
        (55, [62, 67, 71, 74]), (57, [64, 69, 73, 76]), (59, [62, 66, 71, 74]), (57, [64, 69, 73, 76]),
        (55, [62, 67, 71, 74]), (52, [64, 67, 71, 76]), (57, [64, 69, 73, 76]), (57, [67, 69, 73, 76]),
    ]

    melody = [
        (0.0, 78, 0.5), (0.5, 81, 0.5), (1.0, 86, 1.0), (2.0, 85, 0.5), (2.5, 81, 0.5), (3.0, 78, 1.0),
        (4.0, 81, 0.5), (4.5, 85, 0.5), (5.0, 88, 1.0), (6.0, 85, 0.5), (6.5, 81, 0.5), (7.0, 76, 1.0),
        (8.0, 83, 0.75), (8.75, 86, 0.75), (9.5, 90, 1.0), (10.5, 86, 0.5), (11.0, 83, 1.0),
        (12.0, 81, 1.0), (13.0, 78, 1.0), (14.0, 76, 1.5), (15.5, 78, 0.5),
        (16.0, 79, 0.75), (16.75, 83, 0.75), (17.5, 86, 1.0), (18.5, 88, 0.5), (19.0, 90, 1.0),
        (20.0, 86, 1.0), (21.0, 81, 1.0), (22.0, 78, 1.5), (23.5, 81, 0.5),
        (24.0, 83, 0.75), (24.75, 86, 0.75), (25.5, 88, 1.0), (26.5, 86, 0.5), (27.0, 83, 1.0),
        (28.0, 85, 1.5), (29.5, 88, 0.5), (30.0, 93, 1.5), (31.5, 88, 0.5),
        (32.0, 91, 1.0), (33.0, 90, 0.5), (33.5, 88, 0.5), (34.0, 86, 1.0), (35.0, 83, 1.0),
        (36.0, 88, 1.0), (37.0, 86, 0.5), (37.5, 85, 0.5), (38.0, 81, 1.5), (39.5, 85, 0.5),
        (40.0, 90, 1.0), (41.0, 88, 0.5), (41.5, 86, 0.5), (42.0, 83, 1.0), (43.0, 86, 1.0),
        (44.0, 88, 1.5), (45.5, 85, 0.5), (46.0, 81, 1.5), (47.5, 85, 0.5),
        (48.0, 91, 0.75), (48.75, 90, 0.75), (49.5, 88, 0.5), (50.0, 86, 1.0), (51.0, 83, 1.0),
        (52.0, 88, 0.75), (52.75, 86, 0.75), (53.5, 83, 0.5), (54.0, 79, 1.0), (55.0, 83, 1.0),
        (56.0, 85, 0.5), (56.5, 88, 0.5), (57.0, 91, 0.5), (57.5, 93, 0.5), (58.0, 97, 1.5), (59.5, 93, 0.5),
        (60.0, 90, 1.0), (61.0, 88, 1.0), (62.0, 85, 1.0), (63.0, 81, 1.0),
    ]

    for bar, (bass_m, arp) in enumerate(chords):
        t0 = bar * 4 * beat
        for b in range(4):
            tb = t0 + b * beat
            bm = bass_m if b % 2 == 0 else bass_m + 12
            add_stereo(L, R, tb, synth_bass(midi_to_hz(bm), beat * 0.62, 0.34), pan=0.0)
            if b % 2 == 0:
                add_stereo(L, R, tb, synth_kick(0.12, 0.28), pan=0.0)
            add_stereo(L, R, tb + 0.5 * beat, synth_shaker(0.044, 0.11, seed=bar * 13 + b), pan=-0.25 if b % 2 == 0 else 0.25)
        for cm in arp[:3]:
            add_stereo(L, R, t0, synth_pad(midi_to_hz(cm), beat * 3.9, 0.095), pan=0.0)
        for step in range(8):
            m = arp[step % len(arp)] + 12
            add_stereo(L, R, t0 + step * 0.5 * beat, synth_bell(midi_to_hz(m), beat * 0.55, 0.17, 1.45), pan=-0.48 if step % 2 == 0 else 0.48)

    for bp, m, db in melody:
        t = bp * beat
        add_stereo(L, R, t, synth_bell(midi_to_hz(m), db * beat * 1.25, 0.32, 1.45), pan=0.14)
        add_stereo(L, R, t, synth_flute(midi_to_hz(m), db * beat * 0.88, 0.25), pan=-0.16)

    L, R = apply_light_reverb_loop(L, R, 0.22)
    save_music_mp3("race_starry.mp3", L, R)


if __name__ == "__main__":
    make_sfx_all()
    make_menu_music()
    make_race_sunny()
    make_race_sunset()
    make_race_starry()
    print("[AUDIO DONE]")
