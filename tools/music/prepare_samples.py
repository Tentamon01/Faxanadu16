"""Turns the recorded notes into small looped mono samples for the SNES sound path.

    python tools/music/prepare_samples.py   ->  audio/samples/snes/s01.json

Source: VSCO 2 CE (CC0), expected in audio/samples/master/vsco2ce/. See docs/music/SAMPLE_SOURCES.md.
"""
import json
import pathlib
import math
import wave

ROOT = pathlib.Path(__file__).resolve().parents[2]
MASTER = ROOT / "audio" / "samples" / "master" / "vsco2ce"
OUT = ROOT / "audio" / "samples" / "snes"


def read(name):
    """Mono floats from a PCM WAV of 16, 24 or 32 bits (standard library only)."""
    with wave.open(str(MASTER / name), "rb") as w:
        rate, channels, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(min(w.getnframes(), rate * 4))
    full = float(1 << (8 * width - 1))
    step = width * channels
    mono = []
    for at in range(0, len(raw) - step + 1, step):
        total = 0
        for c in range(channels):
            total += int.from_bytes(raw[at + c * width:at + (c + 1) * width], "little", signed=True)
        mono.append(total / channels / full)
    return mono, rate


def trim(x):
    limit = 0.04 * max(abs(v) for v in x)
    start = next(i for i, v in enumerate(x) if abs(v) > limit)
    return x[max(0, start - 32):]


def pitch(x, rate, low, high, at):
    """Fundamental from the autocorrelation: the first strong peak, to avoid picking an octave below."""
    first, last = int(rate / high), int(rate / low) + 2
    seg = x[int(at * rate):int(at * rate) + 3000 + last]
    mean = sum(seg) / len(seg)
    seg = [v - mean for v in seg]
    corr = [sum(a * b for a, b in zip(seg[:3000], seg[lag:lag + 3000])) for lag in range(first, last)]
    peaks = [i for i in range(1, len(corr) - 1) if corr[i] >= corr[i - 1] and corr[i] > corr[i + 1]]
    best = max(corr[i] for i in peaks)
    i = next(i for i in peaks if corr[i] > 0.85 * best)
    a, b, c = corr[i - 1], corr[i], corr[i + 1]
    return rate / (first + i + 0.5 * (a - c) / (a - 2 * b + c))


def resample(x, step, count):
    """`count` samples read every `step` input samples, with a windowed-sinc low-pass against aliasing."""
    cut = min(1.0, 0.92 / step)
    half = int(8 / cut)
    out = []
    for n in range(count):
        centre = n * step
        total = weight = 0.0
        for k in range(max(0, int(centre) - half), min(len(x), int(centre) + half + 1)):
            d = k - centre
            if abs(d) > half:
                continue
            t = math.pi * cut * d
            g = (1.0 if t == 0 else math.sin(t) / t) * (0.54 + 0.46 * math.cos(math.pi * d / half))
            total += x[k] * g
            weight += g
        out.append(total / weight if weight else 0.0)
    return out


def rms(x):
    return math.sqrt(sum(v * v for v in x) / len(x)) + 1e-9


def looped(name, low, high, rate, head, loop, at=0.5, f0=None):
    x, source_rate = read(name)
    x = trim(x)
    f0 = f0 or pitch(x, source_rate, low, high, at)
    cycles = max(1, round(loop * f0 / rate))
    period = loop / cycles                       # samples per cycle after resampling: the loop is whole cycles
    y = resample(x, source_rate / (f0 * period), head + loop)
    # Even out the level across the loop so it does not pulse each time it repeats.
    window = min(loop // 4, max(64, int(period * 4)))
    start_level = rms(y[head - window // 2:head + window // 2])
    end_level = rms(y[-window:])
    gain = start_level / end_level
    for k in range(loop):
        y[head + k] *= 1 + (gain - 1) * k / (loop - 1)
    # Crossfade the end of the loop into what led up to its start.
    fade = min(loop // 2, head, 2048)
    for k in range(fade):
        t = k / (fade - 1)
        y[-fade + k] = y[-fade + k] * (1 - t) + y[head - fade + k] * t
    return y, head, period, f0


def one_shot(name, low, high, rate, length, at, f0=None):
    x, source_rate = read(name)
    x = trim(x)
    f0 = f0 or pitch(x, source_rate, low, high, at)
    y = resample(x, source_rate / rate, length)
    fade = length // 4
    for k in range(fade):
        y[-fade + k] *= 1 - k / (fade - 1)
    return y, -1, rate / f0, f0


# Sample lengths are all multiples of 16, as BRR requires. Two pitches are given by hand, read from the spectrum:
# autocorrelation is misled by the glockenspiel's inharmonic partials (a semitone flat) and the timpani's.
SET = {
    "strings": looped("VlnEns_susVib_D3_v1.wav", 100, 700, 16000, 4000, 8000, at=1.0),
    "bass": looped("BKCtbss_SusVib_C#2_v1_rr1.wav", 40, 160, 8000, 1600, 1600, at=0.8),
    "horn": looped("MOHorn_sus_F4_v1_1.wav", 150, 800, 16000, 2400, 5600, at=0.8),
    "oboe": looped("Oboe_Vib_D5_v1_Main.wav", 300, 1400, 16000, 2400, 5600, at=0.8),
    "harp": looped("KSHarp_D4_mf.wav", 150, 700, 16000, 8000, 1600, at=0.1),
    "bell": looped("glock_medium_G5.wav", 500, 3500, 16000, 3200, 1600, at=0.05, f0=1580.4),
    "timpani": one_shot("Timpani3_Hit_v3_rr1_Sum.wav", 55, 220, 12000, 6400, at=0.1, f0=71.25),
}

OUT.mkdir(parents=True, exist_ok=True)
result = {}
for key, (y, loop_start, period, f0) in SET.items():
    scale = 19000 / max(abs(v) for v in y)
    data = [round(v * scale) for v in y]
    assert len(data) % 16 == 0, (key, len(data))
    result[key] = {"loop": loop_start, "period": period, "data": data}
    print(f"{key:8} pitch {f0:7.1f} Hz, {len(data):5} samples = {len(data) * 9 // 16} B")
(OUT / "s01.json").write_text(json.dumps(result))
