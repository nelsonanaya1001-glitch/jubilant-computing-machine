"""Original background music for the voiced reels, synthesised from scratch.

Every drum hit and synth note is generated here from oscillators and noise:
no samples or loops from anywhere else, so there is nothing to license and
nothing for Instagram's audio matching to flag. Each reel gets its own
style, tempo and key to sit with its look (STYLE_FOR), and bed() lays the
track under the voiceover, ducking it whenever he speaks.
"""
import math

import numpy as np
from scipy import signal

SR = 48000
KEYS = {"C": 0, "C#": 1, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}

# chord shapes, semitones from the key's root (voiced around the 4th octave)
MAJOR_POP = [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [-7, -3, 0]]                 # I  V  vi IV
MAJOR_JAZZ = [[2, 5, 9, 12], [-5, -1, 2, 5], [0, 4, 7, 11], [-3, 0, 4, 7]]   # ii7 V7 Imaj7 vi7
MINOR_EPIC = [[0, 3, 7], [-4, 0, 3], [3, 7, 10], [-2, 2, 5]]                  # i  VI III VII
MINOR_HOUSE = [[0, 3, 7, 10], [-4, 0, 3, 7], [3, 7, 10, 14], [-2, 2, 5, 9]]  # i7 VImaj7 IIImaj7 VII

STYLES = {
    # synthwave / future pop: pads, a 16th arpeggio, driving 8th bass
    "neon": dict(prog=MINOR_EPIC, kick="x...x...x...x...", snare="....x.......x...", hat="..x...x...x...x.",
                 hat16=0.35, bass="8ths", chords="pad", arp=True, pump=0.35, verb=0.22),
    # lo-fi: swung e-piano comping, boom-bap drums, vinyl crackle
    "lofi": dict(prog=MAJOR_JAZZ, kick="x......x..x.....", snare="....x.......x...", hat="x.x.x.x.x.x.x.x.",
                 swing=0.16, bass="lofi", chords="epiano", crackle=True, pump=0.0, verb=0.3, warm=7000),
    # trap: half-time clap, rolling hats, gliding 808, dark pad + bell
    "trap": dict(prog=MINOR_EPIC, kick="x......x..x.....", clap="........x.......", hat="xxxxxxxxxxxxxxxx",
                 rolls=True, bass="808", chords="darkpad", bell=True, pump=0.0, verb=0.2, half=True),
    # house: four on the floor, offbeat stabs and bass, pumping sidechain
    "house": dict(prog=MINOR_HOUSE, kick="x...x...x...x...", clap="....x.......x...", ohat="..x...x...x...x.",
                  hat16=0.3, bass="offbeat", chords="stab", pump=0.55, verb=0.2),
    # bright pop: syncopated plucked chords, plucky bass, claps and snaps
    "pop": dict(prog=MAJOR_POP, kick="x.....x.x.......", clap="....x.......x...", hat="x.x.x.x.x.x.x.x.",
                bass="pop", chords="pluck", pump=0.25, verb=0.22, snap=True),
}

STYLE_FOR = {
    "launchboarding": dict(style="neon", bpm=118, key="F"),
    "socco": dict(style="lofi", bpm=84, key="Eb"),
    "investinghouse": dict(style="lofi", bpm=90, key="F"),
    "elbarullo": dict(style="trap", bpm=140, key="C"),
    "founders": dict(style="house", bpm=122, key="A"),
    "elevat8": dict(style="neon", bpm=104, key="D"),
    "voltiva": dict(style="trap", bpm=132, key="G"),
    "tovexa": dict(style="pop", bpm=112, key="D"),
    "brand-why": dict(style="pop", bpm=108, key="C", intro_until="turn"),   # piano until the turn, then the beat
    "brand-onespot": dict(style="pop", bpm=118, key="G"),
    "brand-how": dict(style="house", bpm=124, key="E"),
}


# ------------------------------------------------------------------ dsp
def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _sos(kind, fc, order=2):
    return signal.butter(order, fc, kind, fs=SR, output="sos")


def lp(x, fc, order=2):
    return signal.sosfilt(_sos("low", fc, order), x, axis=-1)


def hp(x, fc, order=2):
    return signal.sosfilt(_sos("high", fc, order), x, axis=-1)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(_sos("band", [lo, hi], order), x, axis=-1)


def saw(f, n, cents=0.0, phase=0.0):
    """Band-limited (polyBLEP) sawtooth."""
    f = f * 2 ** (cents / 1200)
    dt = f / SR
    p = (phase + dt * np.arange(n)) % 1.0
    y = 2 * p - 1
    m = p < dt
    x = p[m] / dt
    y[m] -= x + x - x * x - 1
    m = p > 1 - dt
    x = (p[m] - 1) / dt
    y[m] -= x * x + x + x + 1
    return y


def _t(seconds):
    return np.arange(int(seconds * SR)) / SR


def _release(t, dur, rate):
    return np.where(t < dur, 1.0, np.exp(-(t - dur) * rate))


class Bus:
    def __init__(self, n):
        self.x = np.zeros((2, n))

    def add(self, sig, at, gain=1.0, pan=0.0):
        i = int(round(at * SR))
        if i < 0:                                   # started before the track: keep the tail
            sig, i = sig[..., -i:], 0
        if i >= self.x.shape[1] or sig.shape[-1] == 0:
            return
        if sig.ndim == 1:
            a = (pan + 1) * math.pi / 4
            sig = np.vstack([sig * math.cos(a), sig * math.sin(a)]) * math.sqrt(2)
        m = min(sig.shape[1], self.x.shape[1] - i)
        self.x[:, i:i + m] += gain * sig[:, :m]


def reverb(x, rt=1.6, seed=3):
    t = _t(rt)
    ir = np.random.default_rng(seed).standard_normal((2, len(t))) * np.exp(-6.9 * t / rt)
    ir = lp(ir, 5500)
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    return np.vstack([signal.fftconvolve(x[c], ir[c])[:x.shape[1]] for c in range(2)])


def delay(x, seconds, feedback=0.35, taps=4):
    out = np.zeros_like(x)
    d = int(seconds * SR)
    g = 1.0
    for k in range(1, taps + 1):
        g *= feedback
        src = x[::-1] if k % 2 else x           # ping-pong: swap channels each tap
        if k * d < x.shape[1]:
            out[:, k * d:] += g * lp(src[:, :x.shape[1] - k * d], 4000)
    return out


# ------------------------------------------------------------------ drums
def kick(decay=7.0):
    t = _t(0.55)
    f = 47 + 125 * np.exp(-t * 32)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * decay)
    click = hp(np.random.default_rng(1).standard_normal(len(t)), 1500) * np.exp(-t * 400) * 0.25
    return np.tanh((body + click) * 1.7) / np.tanh(1.7)


def snare():
    t = _t(0.35)
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 28) * 0.45
    noise = bp(np.random.default_rng(2).standard_normal(len(t)), 1200, 9000) * np.exp(-t * 15)
    return tone + noise * 0.8


def clap():
    t = _t(0.45)
    n = bp(np.random.default_rng(3).standard_normal(len(t)), 900, 6000)
    e = sum((t >= ti) * np.exp(-np.maximum(t - ti, 0) * 130) for ti in (0, 0.011, 0.023)) * 0.7
    e = e + (t >= 0.03) * np.exp(-np.maximum(t - 0.03, 0) * 13) * 0.9
    return n * e


def snap():
    t = _t(0.12)
    return bp(np.random.default_rng(4).standard_normal(len(t)), 1800, 7000) * np.exp(-t * 60)


def hat(open_=False):
    t = _t(0.45 if open_ else 0.07)
    n = hp(np.random.default_rng(5 + open_).standard_normal(len(t)), 7500)
    return n * np.exp(-t * (9 if open_ else 65)) * 0.5


# ------------------------------------------------------------------ instruments
def pad(freqs, dur, cutoff=1900, attack=0.3):
    t = _t(dur + 0.7)
    L, R = np.zeros(len(t)), np.zeros(len(t))
    for i, f in enumerate(freqs):
        L += saw(f, len(t), -7, 0.1 * i) + saw(f, len(t), 5, 0.37)
        R += saw(f, len(t), 7, 0.6 + 0.1 * i) + saw(f, len(t), -5, 0.21)
    env = np.minimum(1, t / attack) * _release(t, dur, 5)
    return np.vstack([lp(L, cutoff), lp(R, cutoff)]) * env / (2 * len(freqs))


def pluck(f, dur=0.3, bright=1.0):
    t = _t(dur + 0.35)
    s = saw(f, len(t)) + 0.4 * saw(f * 2, len(t), 4)
    y = lp(s, 3800 * bright) * np.exp(-t * 15) + lp(s, 900) * np.exp(-t * 5) * 0.6
    return y * _release(t, dur, 18) * np.minimum(1, t / 0.002) * 0.45


def epiano(f, dur):
    t = _t(dur + 0.9)
    idx = 1.7 * np.exp(-t * 2.6) + 0.15
    y = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    y += 0.1 * np.sin(2 * np.pi * f * 7 * t) * np.exp(-t * 10)
    env = np.exp(-t * 0.9) * _release(t, dur, 7) * np.minimum(1, t / 0.004)
    trem = 0.12 * np.sin(2 * np.pi * 4.2 * t)
    return np.vstack([y * env * (1 + trem), y * env * (1 - trem)]) * 0.4


def stab(freqs, dur=0.2):
    t = _t(dur + 0.3)
    y = sum(saw(f, len(t), c) for f in freqs for c in (-6, 6))
    return lp(y, 2600) * np.exp(-t * 9) * _release(t, dur, 25) / (2 * len(freqs))


def bell(f, dur=0.4):
    t = _t(dur + 1.0)
    y = np.sin(2 * np.pi * f * t + 2.0 * np.exp(-t * 4) * np.sin(2 * np.pi * f * 3.5 * t))
    return y * np.exp(-t * 3.2) * np.minimum(1, t / 0.002) * 0.3


def sub(f, dur):
    t = _t(dur + 0.08)
    y = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    env = np.minimum(1, t / 0.006) * _release(t, dur, 45)
    return np.tanh(y * env * 1.4) * 0.8


def bass808(f, dur):
    t = _t(dur + 0.1)
    ff = f * (1 + 0.5 * np.exp(-t * 30))
    y = np.sin(2 * np.pi * np.cumsum(ff) / SR)
    env = np.minimum(1, t / 0.003) * np.exp(-t * 1.0) * _release(t, dur, 25)
    return np.tanh(y * env * 2.2) / np.tanh(2.2) * 0.9


def pbass(f, dur):
    t = _t(dur + 0.08)
    s = saw(f, len(t))
    y = lp(s, 520) * np.exp(-t * 3.5) + lp(s, 1500) * np.exp(-t * 14) * 0.35
    return y * _release(t, dur, 40) * np.minimum(1, t / 0.003) * 0.9


# ------------------------------------------------------------------ arrangement
def render(style, dur, bpm, key, minor_root=None, intro_until=None, seed=11):
    """A stereo track of `dur` seconds. intro_until: seconds of drumless
    e-piano before the beat drops (with a riser into it)."""
    S = STYLES[style]
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    step = beat / 4
    bar = 4 * beat
    n = int((dur + 1.0) * SR)
    drums, music, bass_bus, send = Bus(n), Bus(n), Bus(n), Bus(n)
    root = 60 + KEYS[key] - (12 if KEYS[key] > 6 else 0)        # chord register around middle C
    K, SN, CL, SP, HC, HO = kick(9 if style == "house" else 7), snare(), clap(), snap(), hat(), hat(True)
    drop = intro_until or 0.0
    origin = drop - math.ceil(drop / bar) * bar     # shift the grid so a bar starts exactly on the drop
    swing = S.get("swing", 0.0)
    kicks = []

    def at(b, s):
        return origin + b * bar + s * step + (swing * step if s % 2 else 0.0)

    for b in range(int(math.ceil((dur + 1 - origin) / bar))):
        chord = [root + c for c in S["prog"][b % len(S["prog"])]]
        bass_note = root - 24 + S["prog"][b % len(S["prog"])][0]
        while bass_note < 31:
            bass_note += 12
        intro = origin + b * bar < drop - 1e-6
        if intro:                                            # drumless intro: soft e-piano + pad
            for i, m in enumerate(chord):
                music.add(epiano(hz(m), bar * 0.95), at(b, 0) + i * 0.012, 0.55)
            music.add(pad([hz(m) for m in chord], bar, 1400), at(b, 0), 0.35)
            if abs(origin + (b + 1) * bar - drop) < 1e-6:    # riser into the drop
                t = _t(bar)
                noise = np.random.default_rng(b).standard_normal(len(t))
                chunks = np.array_split(noise, 16)
                rise = np.concatenate([hp(c, 400 + 7000 * (j / 16) ** 2) for j, c in enumerate(chunks)])
                music.add(rise * (t / bar) ** 2 * 0.35, at(b, 0))
            continue
        # drums
        for s in range(16):
            tt = at(b, s)
            if S.get("kick", "")[s:s + 1] == "x":
                drums.add(K, tt, 0.7)
                kicks.append(tt)
            if S.get("snare", "")[s:s + 1] == "x":
                drums.add(SN, tt, 0.55)
            if S.get("clap", "")[s:s + 1] == "x":
                drums.add(CL, tt, 0.6)
                if S.get("snap"):
                    drums.add(SP, tt + 0.008, 0.25, 0.3)
            if S.get("hat", "")[s:s + 1] == "x":
                drums.add(HC, tt, 0.32 * (1.0 if s % 4 == 2 else 0.7) * (0.8 + 0.4 * rng.random()), 0.25)
            if S.get("ohat", "")[s:s + 1] == "x":
                drums.add(HO, tt, 0.3, -0.2)
            if S.get("hat16") and S.get("hat", "")[s:s + 1] != "x":
                drums.add(HC, tt, S["hat16"] * 0.35 * (0.7 + 0.5 * rng.random()), -0.3)
        if S.get("rolls") and b % 2 == 1:                     # trap hat roll on the last beat
            for j in range(6):
                drums.add(HC, at(b, 12) + j * step * 4 / 6, 0.22 + 0.05 * j, 0.25)
        if b % 4 == 3 and style in ("pop", "neon", "house"):  # small fill into the next phrase
            for j, s in enumerate((13, 14, 15)):
                drums.add(SN if style != "house" else CL, at(b, s), 0.25 + 0.1 * j)
        # chords
        kind = S["chords"]
        if kind == "pad":
            music.add(pad([hz(m) for m in chord], bar), at(b, 0), 0.5)
        elif kind == "darkpad":
            music.add(pad([hz(m - 12) for m in chord], bar, 1100, 0.6), at(b, 0), 0.45)
        elif kind == "epiano":
            for s, length in ((0, 6), (10, 5)):
                for i, m in enumerate(chord):
                    music.add(epiano(hz(m), length * step), at(b, s) + i * 0.01, 0.42)
        elif kind == "stab":
            for s in (2, 6, 10, 14):
                music.add(stab([hz(m) for m in chord], step * 1.3), at(b, s), 0.55)
        elif kind == "pluck":
            music.add(pad([hz(m) for m in chord], bar, 1200), at(b, 0), 0.22)
            for s in (0, 3, 6, 10, 13):
                for i, m in enumerate(chord):
                    music.add(pluck(hz(m + 12), step * 1.6), at(b, s) + i * 0.004, 0.3, (i - 1) * 0.35)
        if S.get("arp"):
            tones = [m + 12 for m in chord] + [chord[0] + 24]
            for s in range(16):
                m = tones[[0, 1, 2, 3, 2, 1, 0, 1][s % 8] % len(tones)]
                music.add(pluck(hz(m), step * 0.8, 1.2), at(b, s), 0.16, 0.4 if s % 2 else -0.4)
        if S.get("bell"):
            scale = [0, 3, 5, 7, 10, 12]
            for s in (0, 3, 6, 8, 11, 14):
                if rng.random() < 0.75:
                    m = root + 12 + scale[int(rng.integers(len(scale)))]
                    music.add(bell(hz(m), step * 2), at(b, s), 0.32, 0.3)
        # bass
        bk = S["bass"]
        if bk == "8ths":
            for s in range(0, 16, 2):
                bass_bus.add(sub(hz(bass_note + (12 if s % 4 == 2 else 0)), step * 1.7), at(b, s), 0.35)
        elif bk == "lofi":
            for s, length, iv in ((0, 6, 0), (7, 2, 7), (10, 5, 0)):
                bass_bus.add(sub(hz(bass_note + iv), length * step), at(b, s), 0.38)
        elif bk == "808":
            for s, length, iv in ((0, 6, 0), (7, 3, 0), (10, 6, 7 if b % 2 else 0)):
                bass_bus.add(bass808(hz(bass_note + iv), length * step), at(b, s), 0.45)
        elif bk == "offbeat":
            for s in (2, 6, 10, 14):
                bass_bus.add(pbass(hz(bass_note + 12), step * 1.6), at(b, s), 0.45)
        elif bk == "pop":
            for s in (0, 3, 6, 10, 13):
                bass_bus.add(pbass(hz(bass_note + 12), step * 2.2), at(b, s), 0.45)

    if intro_until:                                          # impact on the drop
        t = _t(1.6)
        boom = np.sin(2 * np.pi * np.cumsum(40 + 60 * np.exp(-t * 8)) / SR) * np.exp(-t * 2.5)
        hit = bp(np.random.default_rng(9).standard_normal(len(t)), 200, 4000) * np.exp(-t * 6) * 0.4
        music.add(np.tanh((boom + hit) * 1.5) * 0.7, drop)

    # sidechain pump from the kicks
    pump = np.ones(n)
    if S.get("pump") and kicks:
        tt = np.arange(n) / SR
        last = np.full(n, -10.0)
        for k in kicks:
            last[int(k * SR):] = k
        pump = 1 - S["pump"] * np.exp(-(tt - last) * 9)
    music.x *= pump
    bass_bus.x *= 1 - 0.6 * (1 - pump)

    wet = reverb(music.x + 0.25 * drums.x, 1.8 if style == "lofi" else 1.5) * S.get("verb", 0.2)
    mix = drums.x + music.x + bass_bus.x + wet
    if S.get("arp"):
        mix += delay(music.x * 0.25, 3 * step, 0.4)
    if S.get("crackle"):
        cr = np.zeros(n)
        idx = rng.integers(0, n, int(dur * 40))
        cr[idx] = rng.standard_normal(len(idx)) * 0.4
        mix += np.vstack([hp(lp(cr, 6000), 800), hp(lp(cr[::-1], 6000), 800)]) * 0.5
        mix += hp(lp(rng.standard_normal((2, n)) * 0.004, 5000), 300)
    if S.get("warm"):
        mix = lp(mix, S["warm"])
    mix = hp(mix, 28)
    mix = np.tanh(mix * 1.2) / 1.2
    mix = mix[:, :int(dur * SR)]
    fade = np.ones(mix.shape[1])
    fl = int(1.6 * SR)
    fade[-fl:] = np.linspace(1, 0, fl) ** 1.5
    fade[:int(0.02 * SR)] = np.linspace(0, 1, int(0.02 * SR))
    mix *= fade
    return (mix / (np.abs(mix).max() + 1e-9) * 0.89).astype(np.float32)


# ------------------------------------------------------------------ mixing
def k_weight(x):
    """ITU-R BS.1770 K-weighting at 48 kHz: roughly how loud it sounds, so a
    bass-heavy track isn't judged loud by energy a phone speaker can't play."""
    x = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285],
                       [1.0, -1.69065929318241, 0.73248077421585], x, axis=-1)
    return signal.lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], x, axis=-1)


def bed(voice, vsr, music, under_db=12.0, duck_db=8.0, lookahead=0.08, hiss_db=6.0):
    """Voice over music: music sits `under_db` below the voice (loudness-
    weighted) and dips a further `duck_db` while he talks, starting
    `lookahead` s before each word so no consonant onset gets masked. The
    music's top end (hats, sizzle) dips a further `hiss_db`, since that's
    where his s, t and f sounds live. Returns stereo float32 at SR."""
    v = signal.resample_poly(voice.astype(np.float64), SR, vsr)
    v = hp(v, 70)
    n = max(len(v), music.shape[1])
    v = np.pad(v, (0, n - len(v)))
    m = np.pad(music.astype(np.float64), ((0, 0), (0, n - music.shape[1])))
    fr = int(0.05 * SR)
    vk = k_weight(v)
    rms = np.sqrt(np.mean(vk[:len(vk) // fr * fr].reshape(-1, fr) ** 2, axis=1))
    vk_rms = np.sqrt(np.mean(rms[rms > 0.01] ** 2)) if (rms > 0.01).any() else 0.1
    mk = k_weight(m.mean(axis=0))
    m *= vk_rms * 10 ** (-under_db / 20) / (np.sqrt(np.mean(mk ** 2)) + 1e-9)
    raw = np.sqrt(np.mean(v[:len(v) // fr * fr].reshape(-1, fr) ** 2, axis=1))
    v_rms = np.sqrt(np.mean(raw[raw > 0.01] ** 2)) if (raw > 0.01).any() else 0.1
    # envelope follower on the voice -> gain on the music
    env = np.abs(v)
    a_att, a_rel = math.exp(-1 / (0.015 * SR)), math.exp(-1 / (0.35 * SR))
    env = signal.lfilter([1 - a_rel], [1, -a_rel], env)                  # smooth release
    env = np.maximum(env, signal.lfilter([1 - a_att], [1, -a_att], np.abs(v)))
    k = np.clip(env / (v_rms * 0.5), 0, 1)
    g = 10 ** (-duck_db * k / 20)
    g = signal.lfilter([1 - a_att], [1, -a_att], g)
    la = int(lookahead * SR)
    g = np.minimum(g, np.concatenate([g[la:], np.full(la, g[-1])]))    # duck slightly before each word
    top = hp(m, 4000)
    k2 = np.minimum(k, np.concatenate([k[la:], np.full(la, k[-1])]) if la else k)
    out = (m - top) * g + top * g * 10 ** (-hiss_db * np.maximum(k, k2) / 20) + v[None, :]
    return (out / (np.abs(out).max() + 1e-9) * 0.89).astype(np.float32)
