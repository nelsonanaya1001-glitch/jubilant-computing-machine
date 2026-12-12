"""Website showcase reels, 1080x1920 @ 30fps, in the flyer brand.

Beats: hook (phone rises) -> header + flick-scroll through the real site in
stepped beats -> end card. Frames are piped straight into ffmpeg as raw RGB,
so nothing touches disk but the finished MP4 and a cover image.

Instagram's own UI covers roughly the top 240px, the bottom ~420px and a
column of buttons on the right. Every line of text is kept inside
x 80-1000, y 250-1480 — asserted, not eyeballed.

Usage (needs Playwright, Pillow, numpy and ffmpeg):
    node scripts/reels/capture.cjs shots/              # full-page phone captures
    python3 scripts/reels/render.py socco shots/socco.png socco.mp4 socco-cover.png

Add a site by adding it to SITES here and in capture.cjs. Reels are exported
silent with an empty audio track: add a trending sound inside Instagram,
which helps reach and avoids baking in music you don't have the rights to.
"""
import subprocess, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 16.0
FDIR = "/usr/share/fonts/opentype/inter/"
VIOLET, VIOLET_SOFT = (124, 58, 237), (139, 92, 246)
INK, GREY, WHITE = (12, 12, 20), (92, 92, 106), (255, 255, 255)
SAFE_TOP, SAFE_BOTTOM = 250, 1480

PHONE_W = 600
VIEW_W, VIEW_H = 430, 932            # css viewport the shots were taken at

SITES = {
  "launchboarding": dict(name="Launchboarding", domain="launchboarding.com",
        cat="WEBSITES · BRANDING · META ADS",
        hook=["Your business,", "online & selling."],
        end=["Your turn.", "Let's build yours."], end_sub="Sites from $399"),
  "socco": dict(name="Socco Group Inc", domain="soccogroupinc.com", cat="LANDING PAGE · WHOLESALE",
        hook=["Built for buyers who", "order by the pallet."]),
  "investinghouse": dict(name="Investing House", domain="investinghouse.net", cat="LANDING PAGE · WHOLESALE",
        hook=["A supplier site as", "serious as they are."]),
  "elbarullo": dict(name="El Barullo", domain="elbarullo.com", cat="LANDING PAGE · LOGISTICS",
        hook=["Big operation.", "Bigger first impression."]),
  "founders": dict(name="Founders Distribution", domain="foundersdistribution.com", cat="BUSINESS SITE · DISTRIBUTION",
        hook=["A complex service,", "explained in one scroll."]),
  "elevat8": dict(name="Elevat8 Sourcing", domain="elevat8sourcing.com", cat="LANDING PAGE · SOURCING",
        hook=["One page. One goal.", "Qualified leads."]),
  "voltiva": dict(name="Voltiva Wholesale", domain="voltivawholesale.com", cat="LANDING PAGE · WHOLESALE",
        hook=["Keeps out the browsers.", "Lets the buyers in."]),
  "tovexa": dict(name="Tovexa One", domain="tovexaone.com", cat="LANDING PAGE · DISTRIBUTION",
        hook=["Two clear choices.", "Zero confusion."]),
}

def font(name, size): return ImageFont.truetype(FDIR + name, size)

def tracked_w(d, text, fnt, track):
    return sum(d.textlength(c, font=fnt) for c in text) + track * (len(text) - 1)

def tracked(d, x, y, text, fnt, fill, track=0.0, centre=True):
    total = tracked_w(d, text, fnt, track)
    if centre: x -= total / 2
    x0 = x
    for c in text:
        d.text((x, y), c, font=fnt, fill=fill)
        x += d.textlength(c, font=fnt) + track
    return x0, total

def fit(d, text, name, start, stop, max_w, track=-1.5):
    for size in range(start, stop - 1, -2):
        f = font(name, size)
        if tracked_w(d, text, f, track) <= max_w: return f, size
    return font(name, stop), stop

def blob(img, c, r, col, a):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([c[0]-r, c[1]-r, c[0]+r, c[1]+r], fill=col + (a,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(r * 0.55)))

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def out_cubic(t): t = clamp(t); return 1 - (1 - t) ** 3
def in_cubic(t): t = clamp(t); return t ** 3
def ramp(t, a, b): return clamp((t - a) / (b - a))

# ---------------------------------------------------------------- layers
class Checker:
    """Collects every text box so the safe-zone rule is asserted, not hoped."""
    def __init__(self, slug): self.slug, self.boxes = slug, []
    def add(self, label, x0, y0, x1, y1): self.boxes.append((label, x0, y0, x1, y1))
    def verify(self):
        for label, x0, y0, x1, y1 in self.boxes:
            assert y0 >= SAFE_TOP and y1 <= SAFE_BOTTOM, f"{self.slug}: '{label}' outside safe band y={y0:.0f}-{y1:.0f}"
            assert x0 >= 70 and x1 <= 1010, f"{self.slug}: '{label}' too close to an edge x={x0:.0f}-{x1:.0f}"

def background():
    bg = Image.new("RGBA", (W, H), WHITE + (255,))
    blob(bg, (120, 260), 520, VIOLET_SOFT, 50)
    blob(bg, (1000, 760), 420, (236, 72, 153), 28)
    blob(bg, (160, 1640), 460, VIOLET_SOFT, 34)
    return bg

def hook_layer(site, chk):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    widest = max(site["hook"], key=len)
    f, size = fit(d, widest, "InterDisplay-ExtraBold.otf", 84, 56, 900)
    y = 276
    for i, line in enumerate(site["hook"]):
        col = VIOLET if i == len(site["hook"]) - 1 else INK
        x0, w = tracked(d, W / 2, y, line, f, col, track=-1.5)
        chk.add("hook", x0, y, x0 + w, y + size * 1.1)
        y += round(size * 1.14)
    return L, y

def header_layer(site, chk):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    eb = font("Inter-Bold.otf", 25); dot = 7
    lw = tracked_w(d, site["cat"], eb, 6)
    sx = (W - (lw + dot * 2 + 18)) / 2
    d.ellipse([sx, 284, sx + dot * 2, 284 + dot * 2], fill=VIOLET)
    tracked(d, sx + dot * 2 + 18, 278, site["cat"], eb, VIOLET, track=6, centre=False)
    chk.add("eyebrow", sx, 278, sx + lw + dot * 2 + 18, 306)

    f, size = fit(d, site["name"], "InterDisplay-ExtraBold.otf", 88, 52, 900)
    x0, w = tracked(d, W / 2, 322, site["name"], f, INK, track=-1.5)
    chk.add("name", x0, 322, x0 + w, 322 + size * 1.1)
    y = 322 + round(size * 1.18)

    df = font("Inter-SemiBold.otf", 29)
    dw = d.textlength(site["domain"], font=df) + 48
    d.rounded_rectangle([(W - dw) / 2, y, (W + dw) / 2, y + 54], radius=27, fill=(243, 240, 255, 255))
    d.text((W / 2, y + 27), site["domain"], font=df, fill=VIOLET, anchor="mm")
    chk.add("domain", (W - dw) / 2, y, (W + dw) / 2, y + 54)
    return L, y + 54

def end_layer(site, chk):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    lines = site.get("end", ["Want one", "like this?"])
    eb = font("Inter-Bold.otf", 26)
    y = 560
    x0, w = tracked(d, W / 2, y, "LAUNCHBOARDING", eb, VIOLET, track=9)
    chk.add("end-eyebrow", x0, y, x0 + w, y + 30)
    y += 74
    f, size = fit(d, max(lines, key=len), "InterDisplay-ExtraBold.otf", 124, 70, 900, track=-2)
    for i, line in enumerate(lines):
        x0, w = tracked(d, W / 2, y, line, f, VIOLET if i == len(lines) - 1 else INK, track=-2)
        chk.add("end-head", x0, y, x0 + w, y + size * 1.1)
        y += round(size * 1.1)
    y += 26
    sub = font("Inter-Medium.otf", 36)
    text = site.get("end_sub", "Websites · Branding · Meta Ads")
    d.text((W / 2, y), text, font=sub, fill=GREY, anchor="ma")
    tw = d.textlength(text, font=sub); chk.add("end-sub", (W - tw) / 2, y, (W + tw) / 2, y + 44)
    y += 92
    pf = font("Inter-Bold.otf", 44)
    pw = d.textlength("launchboarding.com", font=pf) + 96
    d.rounded_rectangle([(W - pw) / 2, y, (W + pw) / 2, y + 96], radius=48, fill=VIOLET)
    d.text((W / 2, y + 48), "launchboarding.com", font=pf, fill=WHITE, anchor="mm")
    chk.add("end-pill", (W - pw) / 2, y, (W + pw) / 2, y + 96)
    y += 136
    cf = font("Inter-SemiBold.otf", 34)
    cta = "DM me “SITE” to get started"
    d.text((W / 2, y), cta, font=cf, fill=INK, anchor="ma")
    tw = d.textlength(cta, font=cf); chk.add("end-cta", (W - tw) / 2, y, (W + tw) / 2, y + 42)
    return L

def with_alpha(layer, a):
    if a >= 0.999: return layer
    out = layer.copy()
    out.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return out

# ---------------------------------------------------------------- phone
class Phone:
    def __init__(self, shot_path):
        self.bezel = 13
        self.sw = PHONE_W - 2 * self.bezel
        self.sh = round(self.sw * VIEW_H / VIEW_W)
        self.h = self.sh + 2 * self.bezel
        full = Image.open(shot_path).convert("RGB")
        # A page wider than the phone (horizontal overflow) gets captured at its
        # full scroll width. Show what a visitor's screen shows: the left
        # viewport's worth. Shots are taken at deviceScaleFactor 2.
        if full.width > VIEW_W * 2:
            full = full.crop((0, 0, VIEW_W * 2, full.height))
        scaled_h = round(full.height * self.sw / full.width)
        self.page = full.resize((self.sw, scaled_h), Image.LANCZOS)
        # A real phone has a status bar the page starts below; without it the
        # camera island sits on top of the site's logo.
        self.status_h = round(self.sh * 54 / VIEW_H)
        self.view_h = self.sh - self.status_h
        self.max_off = max(0, scaled_h - self.view_h)
        self.glyphs = {tone: self._status_glyphs(tone) for tone in ("light", "dark")}
        self.body = Image.new("RGBA", (PHONE_W, self.h), (0, 0, 0, 0))
        ImageDraw.Draw(self.body).rounded_rectangle([0, 0, PHONE_W - 1, self.h - 1], radius=58, fill=(16, 16, 24, 255))
        self.mask = Image.new("L", (self.sw, self.sh), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle([0, 0, self.sw - 1, self.sh - 1], radius=46, fill=255)
        # dynamic-island pill, drawn over the screen like the real thing
        self.island = Image.new("RGBA", (PHONE_W, self.h), (0, 0, 0, 0))
        ImageDraw.Draw(self.island).rounded_rectangle(
            [PHONE_W / 2 - 62, self.bezel + 14, PHONE_W / 2 + 62, self.bezel + 48], radius=17, fill=(8, 8, 12, 255))
        sh = Image.new("RGBA", (PHONE_W + 200, self.h + 200), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([114, 136, PHONE_W + 86, self.h + 96], radius=60, fill=(40, 30, 70, 70))
        self.shadow = sh.filter(ImageFilter.GaussianBlur(38))
        assert self.page.width == self.sw

    def _status_glyphs(self, tone):
        """Time and battery, drawn once per tone; the band colour changes per frame."""
        ink = (255, 255, 255, 255) if tone == "light" else (10, 10, 14, 255)
        g = Image.new("RGBA", (self.sw, self.status_h), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
        cy = self.status_h // 2 + 3
        d.text((52, cy), "9:41", font=font("Inter-SemiBold.otf", 24), fill=ink, anchor="lm")
        bx = self.sw - 92
        d.rounded_rectangle([bx, cy - 10, bx + 40, cy + 10], radius=5, outline=ink, width=2)
        d.rounded_rectangle([bx + 4, cy - 6, bx + 30, cy + 6], radius=3, fill=ink)
        d.rounded_rectangle([bx + 42, cy - 4, bx + 46, cy + 4], radius=2, fill=ink)
        for i, hgt in enumerate((7, 11, 15, 19)):
            x = bx - 46 + i * 8
            d.rounded_rectangle([x, cy + 9 - hgt, x + 5, cy + 9], radius=1, fill=ink)
        return g

    def crop(self, off):
        o = int(round(clamp(off, 0, self.max_off)))
        return self.page.crop((0, o, self.sw, o + self.view_h))

    def render(self, off, vel):
        # Motion blur that reads as speed, not as ghosts: a vertical box filter
        # as long as the distance the page travels while a 180-degree shutter
        # is open. Discrete sub-frame samples stack visible copies of the text.
        L = int(abs(vel) / (2 * FPS))
        if L >= 3:
            o = int(round(clamp(off, 0, self.max_off)))
            top = max(0, o - L)
            bot = min(self.page.height, o + self.view_h + L)
            a = np.asarray(self.page.crop((0, top, self.sw, bot)), dtype=np.float32)
            c = np.cumsum(np.pad(a, ((1, 0), (0, 0), (0, 0))), axis=0)
            half = L // 2
            rows = np.arange(o - top, o - top + self.view_h)
            lo = np.clip(rows - half, 0, a.shape[0])
            hi = np.clip(rows - half + L, 0, a.shape[0])
            blurred = (c[hi] - c[lo]) / (hi - lo)[:, None, None]
            screen = Image.fromarray(blurred.clip(0, 255).astype(np.uint8))
        else:
            screen = self.crop(off)
        # Status band takes the colour of whatever is at the top of the page
        # right now, the way Safari tints it as you scroll.
        top_row = np.asarray(screen.crop((0, 0, self.sw, 6)), dtype=np.float32).reshape(-1, 3)
        band = tuple(int(v) for v in np.median(top_row, axis=0))
        lum = 0.2126 * band[0] + 0.7152 * band[1] + 0.0722 * band[2]
        full = Image.new("RGB", (self.sw, self.sh), band)
        full.paste(screen, (0, self.status_h))
        g = self.glyphs["light" if lum < 140 else "dark"]
        full.paste(g, (0, 0), g)
        dev = self.body.copy()
        dev.paste(full, (self.bezel, self.bezel), self.mask)
        dev.alpha_composite(self.island)
        return dev

# ---------------------------------------------------------------- timeline
T_RISE = (0.25, 1.25)
T_HOOK_OUT = (1.55, 1.85)     # hook leaves completely ...
T_HEAD_IN = (1.85, 2.15)      # ... before the header arrives: no overlap
T_SCROLL = (2.45, 11.85)      # a crisp hold on the hero first
T_OUT = (11.95, 12.45)
T_END = (12.42, 13.00)        # starts once the phone has cleared the text
T_COVER = 2.30

def scroll_plan(phone):
    screens = phone.max_off / phone.view_h
    k = int(clamp(round(screens / 1.6), 3, 5))
    seg = (T_SCROLL[1] - T_SCROLL[0]) / k
    return k, seg, seg * 0.66

def scroll_at(phone, plan, t):
    k, seg, move = plan
    if t <= T_SCROLL[0]: return 0.0, 0.0
    i = min(k - 1, int((t - T_SCROLL[0]) // seg))
    local = t - T_SCROLL[0] - i * seg
    a, b = phone.max_off * i / k, phone.max_off * (i + 1) / k
    u = clamp(local / move)
    pos = a + (b - a) * smooth(u)
    vel = (b - a) * 6 * u * (1 - u) / move if u < 1 else 0.0
    return pos, vel

def main(slug, shot, out_mp4, cover_png):
    site = SITES[slug]
    chk = Checker(slug)
    bg = background()
    hook, hook_bottom = hook_layer(site, chk)
    head, head_bottom = header_layer(site, chk)
    end = end_layer(site, chk)
    chk.verify()

    ph = Phone(shot)
    px = (W - PHONE_W) // 2
    rest_y = head_bottom + 40
    assert rest_y + ph.h * 0.66 <= SAFE_BOTTOM + 60, f"{slug}: phone content sinks under the caption"
    assert hook_bottom <= rest_y - 30, f"{slug}: hook text runs into the phone ({hook_bottom} vs {rest_y})"
    plan = scroll_plan(ph)

    ff = subprocess.Popen([
        "ffmpeg", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-shortest", "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_mp4,
    ], stdin=subprocess.PIPE)

    n = int(DUR * FPS)
    for f in range(n):
        t = f / FPS
        frame = bg.copy()

        # text layers
        hook_a = 1 - smooth(ramp(t, *T_HOOK_OUT))
        if hook_a > 0: frame.alpha_composite(with_alpha(hook, hook_a))
        head_a = smooth(ramp(t, *T_HEAD_IN)) * (1 - smooth(ramp(t, T_OUT[0], T_OUT[0] + 0.3)))
        if head_a > 0: frame.alpha_composite(with_alpha(head, head_a))

        # phone: rises in, scrolls, drops out
        rise = out_cubic(ramp(t, *T_RISE))
        drop = smooth(ramp(t, *T_OUT))
        y = round(H + 40 + (rest_y - H - 40) * rise + (H + 60 - rest_y) * drop)
        if y < H:
            off, vel = scroll_at(ph, plan, t)
            frame.alpha_composite(ph.shadow, (px - 100, y - 100))
            frame.alpha_composite(ph.render(off, vel), (px, y))

        # end card drifts up as it fades in
        e = smooth(ramp(t, *T_END))
        if e > 0:
            lift = round(36 * (1 - e))
            layer = with_alpha(end, e)
            if lift:
                shifted = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shifted.alpha_composite(layer, (0, lift)); layer = shifted
            frame.alpha_composite(layer)

        rgb = frame.convert("RGB")
        if f == int(T_COVER * FPS): rgb.save(cover_png)
        ff.stdin.write(rgb.tobytes())

    ff.stdin.close()
    if ff.wait() != 0: sys.exit(f"ffmpeg failed for {slug}")
    print(f"ok  {slug:<15} {plan[0]} scroll beats, page {ph.max_off / ph.view_h:.1f} screens")

if __name__ == "__main__":
    main(*sys.argv[1:5])
