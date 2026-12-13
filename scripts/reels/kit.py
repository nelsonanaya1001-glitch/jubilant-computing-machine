"""Shared kit for the reels: fonts, text, motion, devices, voice and encoding.

Every reel is 1080x1920 @ 30fps. Instagram's own UI covers the top ~240px,
the bottom ~420px and a column of buttons on the right, so every piece of
text is registered with a Checker and asserted inside x 70-1010,
y 250-1480 before a single frame is drawn.

Timing comes from the voiceover. Each spoken line is synthesised first and
measured; visuals cue off those start/end times, so on-screen words land
when they are said. The silent cut uses the identical timeline.
"""
import hashlib
import math
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = Path(__file__).resolve().parent
FONT_DIR = HERE / "fonts"
SAFE_TOP, SAFE_BOTTOM, SAFE_L, SAFE_R = 250, 1480, 70, 1010
PAD = 6   # transparent margin around every text sprite


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ramp(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= b)


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def in_cubic(x):
    return clamp(x) ** 3


def out_back(x, s=1.7):
    x = clamp(x) - 1
    return 1 + x * x * ((s + 1) * x + s)


def lerp(a, b, k):
    return a + (b - a) * k


# ------------------------------------------------------------------ compositing
def with_alpha(img, a):
    if a >= 0.999:
        return img
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return out


def put(frame, spr, x, y, alpha=1.0):
    """Composite a sprite at any position, clipped to the frame."""
    if alpha <= 0.003 or spr is None:
        return
    x, y = int(round(x)), int(round(y))
    sw, sh = spr.size
    x0, y0, x1, y1 = max(0, x), max(0, y), min(frame.width, x + sw), min(frame.height, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    if (x0, y0, x1, y1) != (x, y, x + sw, y + sh):
        spr = spr.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    frame.alpha_composite(with_alpha(spr, alpha), (x0, y0))


def put_scaled(frame, spr, cx, cy, k=1.0, alpha=1.0, angle=0.0):
    """Composite a sprite scaled by k and turned by angle (degrees, clockwise) about its centre."""
    if k <= 0.01 or alpha <= 0.003:
        return
    if abs(k - 1) > 0.003:
        spr = spr.resize((max(1, round(spr.width * k)), max(1, round(spr.height * k))), Image.BILINEAR)
    if abs(angle) > 0.05:
        spr = spr.rotate(-angle, resample=Image.BICUBIC, expand=True)
    put(frame, spr, cx - spr.width / 2, cy - spr.height / 2, alpha)


def layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


# ------------------------------------------------------------------ fonts & text
_fonts = {}


def F(name, size):
    key = (name, int(size))
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(str(FONT_DIR / name), int(size))
    return _fonts[key]


_scratch = ImageDraw.Draw(Image.new("RGBA", (1, 1)))


def text_w(text, font, size, track=0.0):
    f = F(font, size)
    if not track:
        return _scratch.textlength(text, font=f)
    return sum(_scratch.textlength(c, font=f) for c in text) + track * (len(text) - 1)


_sprites = {}


def text_sprite(text, font, size, color, track=0.0, gradient=None):
    """One run of text as a sprite. Returns (image, advance width, ascent).

    The text sits PAD px in from the sprite's left and top edges; place the
    sprite at (x - PAD, baseline - ascent - PAD).
    """
    key = (text, font, int(size), color, track, gradient)
    if key in _sprites:
        return _sprites[key]
    f = F(font, size)
    asc, desc = f.getmetrics()
    w = text_w(text, font, size, track)
    im = Image.new("RGBA", (int(math.ceil(w)) + PAD * 2 + int(size * 0.25), asc + desc + PAD * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = color if gradient is None else (255, 255, 255, 255)
    if not track:
        d.text((PAD, PAD), text, font=f, fill=fill)
    else:
        x = PAD
        for c in text:
            d.text((x, PAD), c, font=f, fill=fill)
            x += d.textlength(c, font=f) + track
    if gradient is not None:
        im = gradient_fill(im, *gradient)
    _sprites[key] = (im, w, asc)
    return _sprites[key]


def gradient_fill(spr, c1, c2):
    """Recolour a sprite with a left-to-right gradient, keeping its alpha."""
    g = np.linspace(0, 1, spr.width, dtype=np.float32)[None, :, None]
    a, b = np.array(c1[:3], np.float32), np.array(c2[:3], np.float32)
    rgb = (a + (b - a) * g).repeat(spr.height, axis=0)
    out = Image.fromarray(rgb.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(spr.getchannel("A"))
    return out


def tokens(line):
    """(word, accented) pairs; text in {braces} takes the accent style."""
    out, accent = [], False
    for part in re.split(r"([{}])", line):
        if part == "{":
            accent = True
        elif part == "}":
            accent = False
        else:
            out.extend((w, accent) for w in part.split())
    return out


class Style:
    def __init__(self, font, size, color, track=0.0, upper=False, gradient=None):
        self.font, self.size, self.color = font, size, color
        self.track, self.upper, self.gradient = track, upper, gradient

    def scaled(self, k):
        return Style(self.font, round(self.size * k), self.color, self.track * k, self.upper, self.gradient)

    def merged(self, **kw):
        d = dict(font=self.font, size=self.size, color=self.color, track=self.track,
                 upper=self.upper, gradient=self.gradient)
        d.update(kw)
        return Style(**d)


class Lines:
    """Multi-line text laid out once, animated word by word.

    Words in {braces} use the accent style. Baselines are shared per line, so
    an accent in a different face (an italic serif, say) still sits on the
    line. Shrinks uniformly until the widest line fits max_w.
    """

    def __init__(self, lines, x, y, style, accent=None, align="center", max_w=900, lh=1.08,
                 chk=None, label="text", min_k=0.45):
        accent = accent or style
        toks = [tokens(l) for l in lines]
        k = 1.0
        while True:
            s, a = style.scaled(k), accent.scaled(k)
            widths = [self._line_w(t, s, a) for t in toks]
            if max(widths) <= max_w or k <= min_k:
                break
            k -= 0.02
        self.style, self.accent, self.k = s, a, k
        self.words, self.line_boxes = [], []
        lead = s.size * lh
        asc_line = max(F(s.font, s.size).getmetrics()[0], F(a.font, a.size).getmetrics()[0])
        i = 0
        for n, (t, lw) in enumerate(zip(toks, widths)):
            base = y + n * lead + asc_line
            x0 = x - lw / 2 if align == "center" else x - lw if align == "right" else x
            cx = x0
            space = text_w(" ", s.font, s.size)
            for word, acc in t:
                st = a if acc else s
                txt = word.upper() if st.upper else word
                spr, ww, asc = text_sprite(txt, st.font, st.size, st.color, st.track, st.gradient)
                self.words.append(dict(spr=spr, x=cx - PAD, y=base - asc - PAD, i=i, line=n, acc=acc,
                                       w=ww, left=cx, base=base, asc=asc))
                i += 1
                cx += ww + space
            top = base - asc_line * 0.78
            self.line_boxes.append((x0, top, x0 + lw, base + s.size * 0.22))
            if chk:
                chk.add(label, x0, top, x0 + lw, base + s.size * 0.22)
        self.n = i
        self.top = self.line_boxes[0][1]
        self.bottom = self.line_boxes[-1][3]
        self.lead = lead

    @staticmethod
    def _line_w(t, s, a):
        space = text_w(" ", s.font, s.size)
        total = 0.0
        for word, acc in t:
            st = a if acc else s
            total += text_w(word.upper() if st.upper else word, st.font, st.size, st.track)
        return total + space * (len(t) - 1)


def inout(t, t_in, t_out=None, din=0.45, dout=0.3, dist=44):
    """(alpha, y-offset) for an element entering at t_in and leaving at t_out."""
    p = out_cubic(ramp(t, t_in, t_in + din))
    q = smooth(ramp(t, t_out, t_out + dout)) if t_out is not None else 0.0
    return p * (1 - q), dist * (1 - p) - 34 * q


def _exit(t, t_out, dur=0.32):
    return smooth(ramp(t, t_out, t_out + dur)) if t_out is not None else 0.0


def rise(frame, L, t, t_in, t_out=None, stagger=0.05, dur=0.5, dist=50, dy=0.0):
    """Words drift up into place, one after another."""
    q = _exit(t, t_out)
    if q >= 1 or t < t_in:
        return
    for w in L.words:
        p = out_cubic(ramp(t, t_in + w["i"] * stagger, t_in + w["i"] * stagger + dur))
        if p > 0:
            put(frame, w["spr"], w["x"], w["y"] + dist * (1 - p) - 34 * q + dy, p * (1 - q))


def pop(frame, L, t, t_in, t_out=None, stagger=0.07, dur=0.42, dy=0.0):
    """Words spring in from small, slightly overshooting."""
    q = _exit(t, t_out)
    if q >= 1 or t < t_in:
        return
    for w in L.words:
        p = ramp(t, t_in + w["i"] * stagger, t_in + w["i"] * stagger + dur)
        if p > 0:
            k = 0.4 + 0.6 * out_back(p)
            put_scaled(frame, w["spr"], w["x"] + w["spr"].width / 2, w["y"] + w["spr"].height / 2 - 30 * q + dy,
                       k, min(1, p * 2.5) * (1 - q))


def slam(frame, L, t, t_in, t_out=None, stagger=0.12, dur=0.22, dy=0.0, times=None):
    """Words punch down from oversize -- poster energy. times: per-word start."""
    q = _exit(t, t_out, 0.2)
    if q >= 1:
        return
    for w in L.words:
        t0 = times[w["i"]] if times else t_in + w["i"] * stagger
        p = ramp(t, t0, t0 + dur)
        if p > 0:
            k = 1 + 0.9 * (1 - out_cubic(p))
            put_scaled(frame, w["spr"], w["x"] + w["spr"].width / 2, w["y"] + w["spr"].height / 2 + dy,
                       k, min(1, p * 3) * (1 - q))


def wipe(frame, L, t, t_in, t_out=None, stagger=0.12, dur=0.6, dy=0.0):
    """Each line slides up from behind its own baseline, editorial style."""
    q = _exit(t, t_out)
    if q >= 1 or t < t_in:
        return
    for w in L.words:
        x0, top, x1, bottom = L.line_boxes[w["line"]]
        p = out_cubic(ramp(t, t_in + w["line"] * stagger, t_in + w["line"] * stagger + dur))
        if p <= 0:
            continue
        lift = (1 - p) * (bottom - top + 30)
        y = w["y"] + lift + dy - 30 * q
        spr = w["spr"]
        cut = int(bottom + 14 + dy - 30 * q - y)       # hide anything below the line
        if cut <= 0:
            continue
        if cut < spr.height:
            spr = spr.crop((0, 0, spr.width, cut))
        put(frame, spr, w["x"], y, 1 - q)


def type_on(frame, L, t, t_in, t_out=None, cps=26, cursor=None):
    """Characters appear at cps, with an optional block cursor (colour)."""
    q = _exit(t, t_out)
    if q >= 1 or t < t_in:
        return
    shown = int((t - t_in) * cps)
    used, last = 0, None
    for w in L.words:
        text = w.get("text")
        if text is None:
            break
        k = clamp(shown - used, 0, len(text))
        used += len(text) + 1
        if k <= 0:
            break
        part = text[:k]
        width = text_w(part, L.style.font, L.style.size, L.style.track)
        spr = w["spr"].crop((0, 0, int(PAD + width + 2), w["spr"].height))
        put(frame, spr, w["x"], w["y"], 1 - q)
        last = (w["x"] + PAD + width, w["y"], w["spr"].height)
    if cursor and last and (int(t * 2.2) % 2 == 0 or shown < used):
        x, y, h = last
        blk = Image.new("RGBA", (int(L.style.size * 0.5), int(L.style.size * 0.9)), cursor)
        put(frame, blk, x + 6, y + PAD + L.style.size * 0.12, 1 - q)


def mono_lines(lines, x, y, style, align="left", chk=None, label="mono", lh=1.25):
    """Lines for type_on: keeps each word's raw text so it can be revealed by character."""
    L = Lines(lines, x, y, style, align=align, chk=chk, label=label, lh=lh, max_w=940)
    flat = [w for line in lines for w, _ in tokens(line)]
    for w, txt in zip(L.words, flat):
        w["text"] = txt.upper() if style.upper else txt
    return L


class Checker:
    """Every text box is registered here and asserted inside the safe band."""

    def __init__(self, name):
        self.name, self.boxes = name, []

    def add(self, label, x0, y0, x1, y1):
        self.boxes.append((label, x0, y0, x1, y1))

    def verify(self):
        for label, x0, y0, x1, y1 in self.boxes:
            assert y0 >= SAFE_TOP - 1 and y1 <= SAFE_BOTTOM + 1, \
                f"{self.name}: '{label}' outside the safe band y={y0:.0f}-{y1:.0f}"
            assert x0 >= SAFE_L - 1 and x1 <= SAFE_R + 1, \
                f"{self.name}: '{label}' too close to an edge x={x0:.0f}-{x1:.0f}"


# ------------------------------------------------------------------ shapes
def rrect(w, h, r, fill, outline=None, width=0):
    im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, int(w) - 1, int(h) - 1], radius=r, fill=fill,
                                         outline=outline, width=width)
    return im


def shadowed(spr, blur=26, dy=18, color=(20, 10, 40, 70), spread=0):
    pad = blur * 2 + abs(dy)
    out = Image.new("RGBA", (spr.width + pad * 2, spr.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    mask = spr.getchannel("A")
    solid = Image.new("RGBA", spr.size, color)
    sh.paste(solid, (pad, pad + dy), mask)
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(spr, (pad, pad))
    return out, pad


def pill(text, font, size, fg, bg, pad_x=34, pad_y=18, border=None, bw=2, dot=None, radius=None, track=0.0):
    tw = text_w(text, font, size, track)
    asc, desc = F(font, size).getmetrics()
    dot_w = size * 0.42 + 16 if dot else 0
    w, h = int(tw + dot_w + pad_x * 2), int(asc + desc * 0.4 + pad_y * 2)
    im = rrect(w, h, h // 2 if radius is None else radius, bg, border, bw if border else 0)
    x = pad_x
    if dot:
        r = size * 0.21
        ImageDraw.Draw(im).ellipse([x, h / 2 - r, x + 2 * r, h / 2 + r], fill=dot)
        x += dot_w
    spr, _, sasc = text_sprite(text, font, size, fg, track)
    im.alpha_composite(spr, (int(x - PAD), int(h / 2 - (asc + desc * 0.4) / 2 + asc - sasc - PAD)))
    return im


def wrap(text, font, size, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if text_w(trial, font, size) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def glow(bg, cx, cy, r, color, alpha):
    l = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    ImageDraw.Draw(l).ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(color[:3]) + (alpha,))
    bg.alpha_composite(l.filter(ImageFilter.GaussianBlur(r * 0.6)))
    return bg


def solid(color):
    return Image.new("RGBA", (W, H), tuple(color[:3]) + (255,))


def grid(bg, step, color, alpha, width=1, dots=False):
    l = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(l)
    c = tuple(color[:3]) + (alpha,)
    if dots:
        for y in range(step // 2, bg.height, step):
            for x in range(step // 2, bg.width, step):
                d.ellipse([x - width, y - width, x + width, y + width], fill=c)
    else:
        for x in range(0, bg.width, step):
            d.line([x, 0, x, bg.height], fill=c, width=width)
        for y in range(0, bg.height, step):
            d.line([0, y, bg.width, y], fill=c, width=width)
    bg.alpha_composite(l)
    return bg


def grain(bg, amount=10, seed=7):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, amount, (bg.height, bg.width, 1)).astype(np.float32)
    a = np.asarray(bg.convert("RGB"), np.float32) + n
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return out


# ------------------------------------------------------------------ devices
class Phone:
    """An iPhone-style frame around a full-page capture, scrolled by offset.

    Status bar is tinted from the page's top row each frame (as Safari does),
    so the camera island never sits on a site's logo. Fast scrolls get a
    velocity-length vertical blur rather than ghosted copies.
    """

    def __init__(self, shot, width=600, body=(16, 16, 24), view=(430, 932), dsf=2, ring=None):
        self.w = width
        self.bezel = max(9, round(width * 0.022))
        self.sw = width - 2 * self.bezel
        self.sh = round(self.sw * view[1] / view[0])
        self.h = self.sh + 2 * self.bezel
        full = Image.open(shot).convert("RGB")
        if full.width > view[0] * dsf:        # horizontal overflow: show the viewport
            full = full.crop((0, 0, view[0] * dsf, full.height))
        scaled_h = round(full.height * self.sw / full.width)
        self.page = full.resize((self.sw, scaled_h), Image.LANCZOS)
        self.status_h = round(self.sh * 54 / view[1])
        self.view_h = self.sh - self.status_h
        self.max_off = max(0, scaled_h - self.view_h)
        rad = round(width * 0.107)
        self.body = rrect(width, self.h, rad, tuple(body) + (255,),
                          tuple(ring) + (255,) if ring else None, 3 if ring else 0)
        self.mask = Image.new("L", (self.sw, self.sh), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle([0, 0, self.sw - 1, self.sh - 1],
                                                    radius=round(width * 0.085), fill=255)
        iw, ih = width * 0.23, width * 0.063
        self.island = (width / 2 - iw / 2, self.bezel + width * 0.026, width / 2 + iw / 2,
                       self.bezel + width * 0.026 + ih)
        self.glyphs = {tone: self._glyphs(tone) for tone in ("light", "dark")}

    def _glyphs(self, tone):
        ink = (255, 255, 255, 255) if tone == "light" else (10, 10, 14, 255)
        g = Image.new("RGBA", (self.sw, self.status_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(g)
        s = self.sw / 574
        cy = self.status_h // 2 + 3 * s
        d.text((52 * s, cy), "9:41", font=F("Manrope_700Bold.ttf", round(24 * s)), fill=ink, anchor="lm")
        bx = self.sw - 92 * s
        d.rounded_rectangle([bx, cy - 10 * s, bx + 40 * s, cy + 10 * s], radius=5 * s, outline=ink, width=max(1, round(2 * s)))
        d.rounded_rectangle([bx + 4 * s, cy - 6 * s, bx + 30 * s, cy + 6 * s], radius=3 * s, fill=ink)
        for i, hgt in enumerate((7, 11, 15, 19)):
            x = bx - 46 * s + i * 8 * s
            d.rounded_rectangle([x, cy + (9 - hgt) * s, x + 5 * s, cy + 9 * s], radius=1, fill=ink)
        return g

    def _screen(self, off, vel):
        o = int(round(clamp(off, 0, self.max_off)))
        L = min(30, int(abs(vel) / (3 * FPS)))     # capped: fast cuts would smear the page
        if L < 3:
            return self.page.crop((0, o, self.sw, o + self.view_h))
        top, bot = max(0, o - L), min(self.page.height, o + self.view_h + L)
        a = np.asarray(self.page.crop((0, top, self.sw, bot)), dtype=np.float32)
        c = np.cumsum(np.pad(a, ((1, 0), (0, 0), (0, 0))), axis=0)
        rows = np.arange(o - top, o - top + self.view_h)
        lo = np.clip(rows - L // 2, 0, a.shape[0])
        hi = np.clip(rows - L // 2 + L, 0, a.shape[0])
        return Image.fromarray(((c[hi] - c[lo]) / (hi - lo)[:, None, None]).clip(0, 255).astype(np.uint8))

    def render(self, off, vel=0.0):
        screen = self._screen(off, vel)
        top_row = np.asarray(screen.crop((0, 0, self.sw, 6)), dtype=np.float32).reshape(-1, 3)
        band = tuple(int(v) for v in np.median(top_row, axis=0))
        lum = 0.2126 * band[0] + 0.7152 * band[1] + 0.0722 * band[2]
        full = Image.new("RGB", (self.sw, self.sh), band)
        full.paste(screen, (0, self.status_h))
        g = self.glyphs["light" if lum < 140 else "dark"]
        full.paste(g, (0, 0), g)
        dev = self.body.copy()
        dev.paste(full, (self.bezel, self.bezel), self.mask)
        ImageDraw.Draw(dev).rounded_rectangle(self.island, radius=(self.island[3] - self.island[1]) / 2,
                                              fill=(8, 8, 12, 255))
        return dev


class Browser:
    """A desktop browser window around a full-page desktop capture."""

    def __init__(self, shot, width=920, view_h=560, url="", dark=False):
        self.w = width
        self.bar = 52
        self.view_h = view_h
        full = Image.open(shot).convert("RGB")
        self.page = full.resize((width, round(full.height * width / full.width)), Image.LANCZOS)
        self.max_off = max(0, self.page.height - view_h)
        self.h = self.bar + view_h
        chrome = (34, 36, 40) if dark else (241, 242, 245)
        self.frame = rrect(width, self.h, 22, chrome + (255,))
        d = ImageDraw.Draw(self.frame)
        for i, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
            d.ellipse([22 + i * 24, 19, 36 + i * 24, 33], fill=c)
        uw = width * 0.46
        d.rounded_rectangle([width / 2 - uw / 2, 12, width / 2 + uw / 2, 40], radius=14,
                            fill=(255, 255, 255) if not dark else (52, 54, 60))
        d.text((width / 2, 26), url, font=F("Manrope_500Medium.ttf", 17),
               fill=(90, 92, 100) if not dark else (200, 200, 210), anchor="mm")
        self.mask = Image.new("L", (width, view_h), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle([0, -30, width - 1, view_h - 1], radius=22, fill=255)

    def render(self, off, vel=0.0):
        o = int(round(clamp(off, 0, self.max_off)))
        out = self.frame.copy()
        out.paste(self.page.crop((0, o, self.w, o + self.view_h)), (0, self.bar), self.mask)
        return out


class Track:
    """Scroll positions over time: (time, fraction 0-1) keyframes; each move
    eases in and out and finishes at its keyframe time."""

    def __init__(self, keys, move=0.9):
        self.keys, self.move = sorted(keys), move

    def at(self, t, span):
        pos, vel = self.keys[0][1], 0.0
        for (t0, p0), (t1, p1) in zip(self.keys, self.keys[1:]):
            if t <= t1:
                a = max(t0, t1 - self.move)
                u = ramp(t, a, t1)
                pos = lerp(p0, p1, smooth(u))
                vel = (p1 - p0) * 6 * u * (1 - u) / max(1e-6, t1 - a) if 0 < u < 1 else 0.0
                return pos * span, vel * span
            pos = p1
        return pos * span, 0.0


# ------------------------------------------------------------------ voice
MODEL_DIR = Path(os.environ.get("REELS_TTS_DIR", Path.home() / ".cache" / "launchboarding-reels"))
HF = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main"
VOICES = ["am_fenrir", "am_eric", "am_michael"]
# The narrator: a blend of two of Kokoro's American male voices. Fenrir is the
# liveliest (widest pitch movement); a share of Eric lifts him younger. Measured
# against the old narrator (Michael at 0.92): ~+3.5 semitones, ~30% more pitch
# movement, still transcribed word for word.
NARRATOR = (("am_fenrir", 0.7), ("am_eric", 0.3))
NARRATOR_SPEED = 1.06


def _tts():
    """Kokoro (open weights, runs locally: scripts never leave the machine)."""
    from kokoro_onnx import Kokoro
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model, voices = MODEL_DIR / "model.onnx", MODEL_DIR / "voices.npz"
    if not model.exists():
        print("downloading voice model (325 MB)...", file=sys.stderr)
        urllib.request.urlretrieve(f"{HF}/onnx/model.onnx", model)
    if not voices.exists() or not set(VOICES) <= set(np.load(voices).files):
        packs = {}
        for v in VOICES:
            p = MODEL_DIR / f"{v}.bin"
            if not p.exists():
                urllib.request.urlretrieve(f"{HF}/voices/{v}.bin", p)
            packs[v] = np.fromfile(p, dtype=np.float32).reshape(-1, 1, 256)
        np.savez(voices, **packs)
    return Kokoro(str(model), str(voices))


_engine = None


class Voice:
    """Synthesises a reel's lines, then lays them out on a timeline.

    items: dicts with key, say (spoken text, spelled phonetically where the
    voice needs help), and optional gap (silence after) and hold (minimum
    seconds before the next line may start, for visuals that need longer
    than the words).
    """
    SR = 24000

    def __init__(self, items, voice=NARRATOR, speed=NARRATOR_SPEED, lead=0.45, gap=0.3, tail=2.4):
        global _engine
        cache = MODEL_DIR / "lines"
        cache.mkdir(parents=True, exist_ok=True)
        self.at, self.clips, t = {}, [], lead
        for it in items:
            h = hashlib.sha1(f"{voice}|{speed}|{it['say']}".encode()).hexdigest()[:16]
            p = cache / f"{h}.npy"
            if p.exists():
                audio = np.load(p)
            else:
                if _engine is None:
                    _engine = _tts()
                style = voice if isinstance(voice, str) else \
                    sum(_engine.get_voice_style(name) * w for name, w in voice)
                audio, sr = _engine.create(it["say"], voice=style, speed=speed, lang="en-us")
                audio = self._trim(np.asarray(audio, np.float32))
                np.save(p, audio)
            d = len(audio) / self.SR
            self.at[it["key"]] = (t, t + d)
            self.clips.append((t, audio, it))
            nxt = t + d + it.get("gap", gap)
            if "hold" in it:
                nxt = max(nxt, t + it["hold"])
            t = nxt
        last_end = max(e for _, e in self.at.values())
        self.dur = round((last_end + tail) * FPS) / FPS

    @staticmethod
    def _trim(a, thresh=0.008):
        idx = np.where(np.abs(a) > thresh)[0]
        if len(idx) == 0:
            return a
        s, e = max(0, idx[0] - 240), min(len(a), idx[-1] + 2400)
        return a[s:e]

    def __getitem__(self, key):
        return self.at[key]

    def cue(self, key, phrase):
        """Roughly when `phrase` is spoken inside line `key`: speech runs close
        to linear in characters, which is plenty to land a caption on a word."""
        for t, audio, it in self.clips:
            if it["key"] == key:
                i = it["say"].lower().find(phrase.lower())
                assert i >= 0, f"'{phrase}' not in line '{key}'"
                return t + (len(audio) / self.SR) * i / len(it["say"])
        raise KeyError(key)

    pace = 1.0          # how much faster than the spoken timeline (Pace overrides)

    def paced(self, target):
        """The same beats squeezed into `target` seconds, for a music-only cut."""
        return Pace(self, target)

    def track(self):
        """The whole voiceover as one mono array at SR."""
        track = np.zeros(int(self.dur * self.SR) + 1, np.float32)
        for t, audio, _ in self.clips:
            i = int(t * self.SR)
            track[i:i + len(audio)] += audio[:len(track) - i]
        return track

    def write(self, path):
        import soundfile as sf
        sf.write(path, self.track(), self.SR)


class Pace:
    """A Voice's timeline compressed for the silent cut: every line keeps its
    order and its cues land at the same fraction of the line, but lines run
    at a common faster rate (never under min_line, or the line's own "beat"
    for moments that need the screen time), gaps shrink (plus a line's own
    "after", for captions cued late in their line) and
    the end card holds for `tail`. Same interface the reels read from Voice."""

    def __init__(self, vo, target, lead=0.25, gap=0.12, tail=1.9, min_line=1.0):
        items = [it for _, _, it in vo.clips]
        spoken = [len(a) / vo.SR for _, a, _ in vo.clips]

        def lay(k):
            at, t = {}, lead
            for it, d in zip(items, spoken):
                d2 = max(it.get("beat", min_line), d * k)
                at[it["key"]] = (t, t + d2)
                nxt = t + d2 + min(gap, it.get("gap", gap)) + it.get("after", 0.0)
                if "hold" in it:
                    nxt = max(nxt, t + max(min_line, it["hold"] * k))
                t = nxt
            return at, max(e for _, e in at.values()) + tail

        lo, hi = 0.05, 1.0
        for _ in range(40):
            k = (lo + hi) / 2
            lo, hi = (k, hi) if lay(k)[1] < target else (lo, k)
        self.at, end = lay(lo)
        self.items = {it["key"]: it for it in items}
        self.dur = round(end * FPS) / FPS
        self.pace = 1 / lo

    def __getitem__(self, key):
        return self.at[key]

    def cue(self, key, phrase):
        say = self.items[key]["say"]
        i = say.lower().find(phrase.lower())
        assert i >= 0, f"'{phrase}' not in line '{key}'"
        t0, t1 = self.at[key]
        return t0 + (t1 - t0) * i / len(say)


# ------------------------------------------------------------------ encode
def encode(frame_fn, dur, out_mp4, covers=()):
    """Render frames into an H.264 MP4 with a silent AAC track (Instagram
    is happier with an audio stream present). covers: (time, path) pairs."""
    ff = subprocess.Popen([
        "ffmpeg", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-shortest", "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_mp4,
    ], stdin=subprocess.PIPE)
    cover_at = {int(round(t * FPS)): p for t, p in covers}
    for f in range(int(round(dur * FPS))):
        rgb = frame_fn(f / FPS).convert("RGB")
        if f in cover_at:
            rgb.save(cover_at[f])
        ff.stdin.write(rgb.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {out_mp4}")


def mux_voice(silent_mp4, wav, out_mp4):
    """Same picture, the soundtrack (voiceover, or voiceover over music, already
    high-passed) in place of the silent track, loudness-normalised to -14 LUFS
    (what Instagram and most social players target). Two passes: measure,
    then one fixed gain -- single-pass loudnorm rides the gain and can swallow
    the first word while it settles."""
    import json
    target = "I=-14:TP=-1.5:LRA=11"
    probe = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", wav, "-af",
                            f"loudnorm={target}:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, check=True).stderr
    m = json.loads(probe[probe.rindex("{"):probe.rindex("}") + 1])
    second = (f"loudnorm={target}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y", "-i", silent_mp4, "-i", wav,
        "-map", "0:v", "-map", "1:a", "-c:v", "copy",
        "-af", f"{second},aresample=48000",
        "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", "-movflags", "+faststart", out_mp4,
    ], check=True)
