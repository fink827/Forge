"""Music bed and transition sound for the FORGE demo, synthesised from scratch (no samples, no
third-party audio): the output is original and needs no licence.

Usage: backend/.venv/bin/python video-production/scripts/make-audio.py <total seconds> <outro start> <end start>
Writes music/bed.wav (stereo, 48 kHz, before loudness normalisation: see the README) and
music/swish.wav.

The bed: 76 BPM, four chords that loop (Dmaj9, Bm9, Gmaj9, Asus2), two bars each. A soft pad and a
sine bass under the whole video; a felt-piano line (sine partials with a fast decay) only while the
demo plays; the title is pad alone and the end card holds the last chord. Timing and velocity of
every piano note vary a little (seeded), so it doesn't sound machine-perfect.
"""
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
BPM = 76
BEAT = 60 / BPM
rng = np.random.default_rng(1204)


def hz(note: float) -> float:  # MIDI note number -> Hz
    return 440.0 * 2 ** ((note - 69) / 12)


# MIDI notes: D=50/62, F#=66, A=57/69, B=59/71, C#=61/73, E=64/76, G=55/67
CHORDS = [
    {"root": 38, "pad": [50, 57, 61, 64, 66], "keys": [62, 66, 69, 73, 76]},  # Dmaj9
    {"root": 35, "pad": [47, 54, 57, 61, 62], "keys": [59, 62, 66, 69, 73]},  # Bm9
    {"root": 43, "pad": [43, 50, 54, 57, 59], "keys": [55, 59, 62, 66, 69]},  # Gmaj9
    {"root": 45, "pad": [45, 52, 57, 59, 64], "keys": [57, 59, 64, 69, 71]},  # Asus2
]
CHORD_LEN = 8 * BEAT


def lowpass(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def highpass(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bandpass(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def pad_voice(f, n, detune_cents):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for d in (-detune_cents, 0, detune_cents):
        fd = f * 2 ** (d / 1200)
        phase = rng.uniform(0, 2 * np.pi)
        for h in range(1, 7):  # soft triangle-ish: odd and even partials falling as 1/h^2
            out += np.sin(2 * np.pi * fd * h * t + phase * h) / h**2
    return out / 3


def env(n, attack, release):
    e = np.ones(n)
    a, r = int(attack * SR), int(release * SR)
    e[:a] = np.linspace(0, 1, a) ** 2
    e[-r:] *= np.linspace(1, 0, r) ** 2
    return e


def felt_note(f, dur, vel):
    n = int(dur * SR)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * f * t) + 0.28 * np.sin(2 * np.pi * 2 * f * t) + 0.08 * np.sin(2 * np.pi * 3 * f * t)
    hammer = bandpass(rng.standard_normal(n), 800, 3000) * np.exp(-t / 0.012) * 0.15  # felt thud
    e = np.exp(-t / 0.9) * (1 - np.exp(-t / 0.004))
    return (tone * e + hammer) * vel


def reverb(x, seconds=2.6, wet=0.28):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir_l = lowpass(rng.standard_normal(n), 3500) * np.exp(-t / (seconds / 5))
    ir_r = lowpass(rng.standard_normal(n), 3500) * np.exp(-t / (seconds / 5))
    ir_l /= np.sqrt(np.sum(ir_l**2))
    ir_r /= np.sqrt(np.sum(ir_r**2))
    left = fftconvolve(x, ir_l)[: len(x)]
    right = fftconvolve(x, ir_r)[: len(x)]
    return np.stack([x * (1 - wet) + left * wet, x * (1 - wet) + right * wet], axis=1)


def make_bed(total, keys_from, keys_to, end_start):
    n = int(total * SR)
    pad = np.zeros(n)
    bass = np.zeros(n)
    keys = np.zeros(n)
    i = 0
    t0 = 0.0
    while t0 < total:
        ch = CHORDS[i % 4]
        # the end card holds the first chord (Dmaj9) to the end
        last = t0 + CHORD_LEN >= end_start
        if last:
            ch = CHORDS[0]
        length = (total - t0) if last else CHORD_LEN
        s = int(t0 * SR)
        m = min(int((length + 2.0) * SR), n - s)  # 2 s overlap into the next chord
        for note in ch["pad"]:
            pad[s : s + m] += pad_voice(hz(note), m, 5) * env(m, 1.6, 2.2) * 0.18
        bt = np.arange(m) / SR
        bass[s : s + m] += np.sin(2 * np.pi * hz(ch["root"] + 12) * bt) * env(m, 0.4, 2.0) * 0.16
        # felt piano: one chord tone per beat, a figure that turns at the bar line
        figure = [0, 2, 1, 3, 0, 2, 4, 3]
        for b, k in enumerate(figure):
            nt = t0 + b * BEAT + rng.normal(0, 0.008)
            if keys_from <= nt < keys_to and nt + BEAT < end_start and not last:
                vel = 0.42 * (1.0 if b % 4 == 0 else 0.78) * rng.uniform(0.85, 1.12)
                note = felt_note(hz(ch["keys"][k]), 2.4, vel)
                a = int(nt * SR)
                e = min(len(note), n - a)
                keys[a : a + e] += note[:e]
        if last:
            break
        t0 += CHORD_LEN
        i += 1
    pad = lowpass(pad, 2200)
    keys = lowpass(keys, 4200)
    mono = pad + bass + keys
    mono = highpass(mono, 70, order=4)  # no rumble: laptop speakers can't play it and it eats headroom
    st = reverb(mono)
    st = np.stack([highpass(st[:, 0], 60, 4), highpass(st[:, 1], 60, 4)], axis=1)  # the reverb adds its own low end
    # fades: swell in over the title, out over the end card's last 3 s
    st[: int(2.5 * SR)] *= (np.linspace(0, 1, int(2.5 * SR)) ** 2)[:, None]
    fo = int(3.0 * SR)
    st[-fo:] *= (np.linspace(1, 0, fo) ** 1.5)[:, None]
    return st


def make_swish():
    dur = 0.55
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    # brightness rises then falls: crossfade a low band into a higher band and back
    lo = bandpass(noise, 250, 1200)
    hi = bandpass(noise, 1200, 5000)
    mix = np.clip(np.sin(np.pi * t / dur), 0, 1)
    x = lo * (1 - mix) + hi * mix * 0.7
    peak = 0.30  # loudest point, seconds in (the cut lands here)
    e = np.where(t < peak, (t / peak) ** 2.2, np.exp(-(t - peak) / 0.07))
    x *= e
    st = np.stack([x, np.roll(x, int(0.006 * SR))], axis=1)  # a 6 ms offset for a little width
    return st / np.max(np.abs(st)) * 0.25


def write(path, st):
    st = np.clip(st, -1, 1)
    data = (st * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


if __name__ == "__main__":
    total, outro_start, end_start = (float(a) for a in sys.argv[1:4])
    here = __file__.rsplit("/", 2)[0]
    bed = make_bed(total, keys_from=16.0, keys_to=outro_start, end_start=end_start)
    write(f"{here}/music/bed-raw.wav", bed / np.max(np.abs(bed)) * 0.7)
    write(f"{here}/music/swish.wav", make_swish())
    print("wrote music/bed-raw.wav and music/swish.wav")
