"""The eight site showcase reels -- every one a different look and format.

Each reel declares its voiceover lines (VOICE), builds its sprites once in
__init__ from the measured voice timeline, and draws frame(t). Spoken text
is spelled for the voice ("Vohl-teeva", "Toh-vexa", "El Bah-roo-yo",
"Elevate Eight") -- on screen the real names are used.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from kit import (
    H, PAD, W, Browser, Lines, Phone, Style, Track, F, clamp, glow, grain, grid, in_cubic,
    inout, lerp, out_back, out_cubic, pill, put, put_scaled, ramp, rise, rrect, shadowed,
    slam, smooth, solid, text_sprite, text_w, type_on, mono_lines, pop, wipe, wrap,
)


def device_shadow(spr, blur=34, color=(0, 0, 0, 110), angle=0.0):
    pad = blur * 3
    base = Image.new("RGBA", (spr.width + 2 * pad, spr.height + 2 * pad), (0, 0, 0, 0))
    base.paste(Image.new("RGBA", spr.size, color), (pad, pad), spr.getchannel("A"))
    base = base.filter(ImageFilter.GaussianBlur(blur))
    return base.rotate(-angle, resample=Image.BICUBIC, expand=True) if angle else base


def orb(r, color, alpha):
    im = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
    return glow(im, r * 2, r * 2, r, color, alpha)


def logo_mark(size, color=(139, 92, 246)):
    m = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    o = size / 2
    ImageDraw.Draw(m).rounded_rectangle([o, o, o + size, o + size], radius=round(size * 0.27), fill=color)
    m = m.rotate(-12, resample=Image.BICUBIC)
    c = round(o * 0.62)
    return m.crop((c, c, 2 * size - c, 2 * size - c))


def lockup(font, size, ink, accent, mark_color=(139, 92, 246), gradient=None):
    """launch + boarding wordmark beside the turned square, as on the site."""
    mark = logo_mark(round(size * 1.25), mark_color)
    a, wa, asc = text_sprite("launch", font, size, ink)
    b, wb, _ = text_sprite("boarding", font, size, accent, gradient=gradient)
    gap = round(size * 0.35)
    h = max(mark.height, a.height)
    im = Image.new("RGBA", (mark.width + gap + int(wa + wb) + 2 * PAD + 8, h), (0, 0, 0, 0))
    im.alpha_composite(mark, (0, (h - mark.height) // 2))
    y = (h - a.height) // 2
    im.alpha_composite(a, (mark.width + gap - PAD, y))
    im.alpha_composite(b, (int(mark.width + gap + wa) - PAD, y))
    return im


class Reel:
    NAME = ""
    VOICE = []

    def covers(self):
        return []


# ====================================================================== 1
class LaunchNeon(Reel):
    """launchboarding.com -- neon dark, gradient type, floating callouts."""
    NAME = "launchboarding"
    VOICE = [
        dict(key="hook", say="Need a website, a brand, and ads?", gap=0.2),
        dict(key="hook2", say="Here's the one place that does all three."),
        dict(key="a", say="Pick a business site, a landing page, a booking site, or a full online store."),
        dict(key="b", say="Add a logo and brand kit, plus Meta ads to bring in customers."),
        dict(key="c", say="Then check out in one cart, and track it all in your own client portal."),
        dict(key="close", say="Launchboarding dot com. Let's build yours."),
    ]
    GRAD = ((167, 139, 250), (244, 114, 182))

    def __init__(self, vo, chk, shots):
        self.vo = vo
        self.bg = grid(solid((7, 7, 13)), 60, (255, 255, 255), 8)
        self.orb1, self.orb2 = orb(300, (124, 58, 237), 130), orb(260, (219, 39, 119), 90)
        U = Style("Unbounded_700Bold.ttf", 138, (255, 255, 255), track=-2)
        self.h1 = Lines(["Website.", "Brand.", "Ads."], 540, 470, U, chk=chk, label="h1", lh=1.08)
        self.h1_times = [vo.cue("hook", "website"), vo.cue("hook", "brand"), vo.cue("hook", "ads")]
        self.h2 = Lines(["{One place.}"], 540, self.h1.bottom + 70, U.merged(size=138),
                        accent=U.merged(size=138, gradient=self.GRAD), chk=chk, label="h2")
        self.h3 = Lines(["does all three."], 540, self.h2.bottom + 30,
                        Style("Manrope_700Bold.ttf", 60, (190, 186, 214)), chk=chk, label="h3")
        self.ask = pill("Need a…", "Manrope_800ExtraBold.ttf", 40, (255, 255, 255), (24, 20, 40, 238),
                        pad_x=34, pad_y=18, border=(139, 92, 246, 210), bw=3, dot=(244, 114, 182))
        chk.add("ask", 540 - self.ask.width / 2, 340, 540 + self.ask.width / 2, 340 + self.ask.height)

        self.eyebrow = text_sprite("LAUNCHBOARDING.COM", "Manrope_800ExtraBold.ttf", 30, (0, 0, 0), 8,
                                   gradient=self.GRAD)[0]
        chk.add("eyebrow", 540 - self.eyebrow.width / 2, 286, 540 + self.eyebrow.width / 2, 326)
        self.phone = Phone(shots / "launchboarding.png", width=560, body=(22, 20, 34), ring=(90, 78, 140))
        self.pshadow = device_shadow(self.phone.body, 40, (124, 58, 237, 110))
        self.px, self.py = 260, 372
        a, b, c = vo["a"][0], vo["b"][0], vo["c"][0]
        self.track = Track([(a - 0.2, 0.0), (vo.cue("a", "landing") + 0.5, 0.13), (b + 0.9, 0.44),
                            (c + 0.9, 0.62), (vo["c"][1], 0.7)], move=1.5)
        S = ("Manrope_700Bold.ttf", 40)
        self.calls = []
        for text, side, y, t0 in [("4 types of website", "L", 610, vo.cue("a", "business")),
                                  ("Logo & brand kit", "R", 800, vo.cue("b", "logo")),
                                  ("Meta Ads", "L", 990, vo.cue("b", "Meta")),
                                  ("One cart", "R", 1170, vo.cue("c", "one cart")),
                                  ("Client portal", "L", 1340, vo.cue("c", "client portal"))]:
            p = pill(text, *S, (255, 255, 255), (24, 20, 40, 238), pad_x=36, pad_y=22,
                     border=(139, 92, 246, 210), bw=3, dot=(244, 114, 182))
            sp, pad = shadowed(p, 22, 14, (0, 0, 0, 140))
            x = 70 if side == "L" else 1010 - p.width
            chk.add("callout", x, y, x + p.width, y + p.height)
            self.calls.append((sp, x - pad, y - pad, t0, side))

        self.logo = lockup("Unbounded_700Bold.ttf", 66, (255, 255, 255), (0, 0, 0), gradient=self.GRAD)
        chk.add("logo", 540 - self.logo.width / 2, 640, 540 + self.logo.width / 2, 640 + self.logo.height)
        self.tag = Lines(["Let's build {yours.}"], 540, 800, Style("Manrope_800ExtraBold.ttf", 72, (255, 255, 255)),
                         accent=Style("Manrope_800ExtraBold.ttf", 72, (0, 0, 0), gradient=self.GRAD), chk=chk, label="tag")
        self.url = pill("launchboarding.com", "Manrope_800ExtraBold.ttf", 46, (255, 255, 255), (124, 58, 237, 255),
                        pad_x=48, pad_y=26)
        self.url = shadowed(self.url, 30, 10, (124, 58, 237, 150))
        chk.add("url", 540 - self.url[0].width / 2 + self.url[1], 960, 540 + self.url[0].width / 2 - self.url[1], 1060)
        self.sub = Lines(["Websites · Branding · Meta Ads"], 540, 1120,
                         Style("Manrope_500Medium.ttf", 36, (170, 166, 196)), chk=chk, label="sub")

    def covers(self):
        return [(self.vo.cue("c", "client portal") + 0.7, "cover")]

    def frame(self, t):
        vo, fr = self.vo, self.bg.copy()
        put(fr, self.orb1, 80 + 160 * math.sin(t * 0.35) - 600, 300 + 220 * math.cos(t * 0.27) - 600)
        put(fr, self.orb2, 820 + 140 * math.cos(t * 0.31) - 520, 1400 + 200 * math.sin(t * 0.4) - 520)
        a0, close = vo["a"][0], vo["close"][0]

        out = a0 - 0.35
        if t < out + 0.4:
            al, dy = inout(t, 0.0, out, din=0.3)
            put_scaled(fr, self.ask, 540, 340 + self.ask.height / 2 + dy, 0.8 + 0.2 * out_back(ramp(t, 0, 0.35)), al)
        slam(fr, self.h1, t, 0, out, times=[x - 0.08 for x in self.h1_times])
        rise(fr, self.h2, t, vo.cue("hook2", "one place") - 0.1, out)
        rise(fr, self.h3, t, vo.cue("hook2", "does") - 0.05, out, stagger=0.06)

        if a0 - 0.4 <= t < close + 0.6:
            al, dy = inout(t, a0 - 0.3, close - 0.1)
            put(fr, self.eyebrow, 540 - self.eyebrow.width / 2 + 0, 280 + dy * 0.5, al)
            up = out_cubic(ramp(t, a0 - 0.45, a0 + 0.35))
            down = in_cubic(ramp(t, close - 0.15, close + 0.45))
            y = self.py + (1 - up) * 1500 + down * 1500 + 10 * math.sin(t * 1.3)
            off, vel = self.track.at(t, self.phone.max_off)
            put(fr, self.pshadow, self.px - 102, y - 80)
            put(fr, self.phone.render(off, vel), self.px, y)
            for sp, x, cy, t0, side in self.calls:
                p = ramp(t, t0 - 0.1, t0 + 0.35)
                q = smooth(ramp(t, close - 0.2, close + 0.15))
                if p > 0 and q < 1:
                    k = 0.55 + 0.45 * out_back(p)
                    put_scaled(fr, sp, x + sp.width / 2, cy + sp.height / 2 + 6 * math.sin(t * 1.6 + cy),
                               k, min(1, p * 2.4) * (1 - q))

        if t >= close:
            p = ramp(t, close + 0.15, close + 0.6)
            put_scaled(fr, self.logo, 540, 640 + self.logo.height / 2, 0.7 + 0.3 * out_back(p), min(1, p * 2))
            rise(fr, self.tag, t, vo.cue("close", "build") - 0.15)
            al, dy = inout(t, close + 0.7)
            u, pad = self.url
            put(fr, u, 540 - u.width / 2, 960 - pad + dy, al)
            rise(fr, self.sub, t, close + 0.95)
        return fr


# ====================================================================== 2
class SoccoEditorial(Reel):
    """Socco Group -- warm paper, big serif, magazine index, tilted phone."""
    NAME = "socco"
    VOICE = [
        dict(key="hook", say="Socco Group sells appliances by the pallet, not by the box."),
        dict(key="a", say="So their site leads with the catalogue, split by division."),
        dict(key="b", say="It walks buyers through exactly how ordering works."),
        dict(key="c", say="And there's a quote request on every single screen."),
        dict(key="close", say="Want one like this? Launchboarding dot com."),
    ]
    PAPER, INK, GOLD, MUTE = (241, 235, 224), (28, 24, 20), (168, 123, 46), (120, 110, 98)

    def __init__(self, vo, chk, shots):
        self.vo = vo
        self.bg = grain(solid(self.PAPER), 7)
        d = ImageDraw.Draw(self.bg)
        S = Style("InstrumentSerif_400Regular.ttf", 132, self.INK, track=-1)
        A = Style("InstrumentSerif_400Regular_Italic.ttf", 132, self.GOLD, track=-1)
        self.head = Lines(["Appliances", "by the {pallet,}", "not the box."], 70, 312, S, accent=A, align="left",
                          lh=0.98, max_w=900, chk=chk, label="head")
        self.mast_l = text_sprite("SOCCO GROUP INC", "DMSans_700Bold.ttf", 24, self.INK, 4)[0]
        self.mast_r = text_sprite("WHOLESALE · DORAL, FL", "DMSans_500Medium.ttf", 24, self.MUTE, 3)[0]
        chk.add("mast", 70, 256, 1010, 290)
        self.rule_y = self.head.bottom + 34
        self.phone = Phone(shots / "socco.png", width=470, body=(28, 24, 20))
        self.tilt = 3.0
        self.pshadow = device_shadow(self.phone.body, 30, (60, 40, 10, 90), self.tilt)
        self.pcx, self.pcy = 760, self.rule_y + 40 + self.phone.h / 2
        a, b, c = vo["a"][0], vo["b"][0], vo["c"][0]
        self.track = Track([(a, 0.0), (a + 1.2, 0.16), (b + 1.0, 0.62), (c + 1.0, 0.86)], move=1.1)
        self.index = []
        y = self.rule_y + 60
        for n, text, t0 in [("01", "The catalogue, split by division", vo.cue("a", "catalogue")),
                            ("02", "How ordering actually works", vo.cue("b", "ordering")),
                            ("03", "A quote request on every screen", vo.cue("c", "quote"))]:
            num = Lines([n], 70, y, Style("InstrumentSerif_400Regular_Italic.ttf", 76, self.GOLD), align="left",
                        chk=chk, label="num")
            body = Lines(wrap(text, "DMSans_500Medium.ttf", 36, 380), 70, num.bottom + 8,
                         Style("DMSans_500Medium.ttf", 36, self.INK), align="left", lh=1.22, chk=chk, label="index")
            self.index.append((num, body, t0))
            y = body.bottom + 38
        self.end1 = Lines(["Want one", "{like this?}"], 540, 520, S.merged(size=168), accent=A.merged(size=168),
                          lh=0.98, chk=chk, label="end")
        self.end_url = Lines(["launchboarding.com"], 540, self.end1.bottom + 70,
                             Style("DMSans_700Bold.ttf", 50, self.INK), chk=chk, label="url")
        self.end_sub = Lines(["WEBSITES · BRANDING · META ADS"], 540, self.end_url.bottom + 70,
                             Style("DMSans_500Medium.ttf", 26, self.MUTE, track=5), chk=chk, label="sub")

    def covers(self):
        return [(self.vo["c"][0] + 1.6, "cover")]

    def frame(self, t):
        vo, fr = self.vo, self.bg.copy()
        close = vo["close"][0]
        q = smooth(ramp(t, close - 0.3, close + 0.1))
        d = ImageDraw.Draw(fr)
        if q < 1:
            al = (1 - q) * out_cubic(ramp(t, 0.1, 0.6))
            put(fr, self.mast_l, 70 - PAD, 256 - PAD, al)
            put(fr, self.mast_r, 1010 - self.mast_r.width + PAD, 256 - PAD, al)
            rl = out_cubic(ramp(t, 0.2, 1.0)) * (1 - q)
            if rl > 0:
                ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
                od = ImageDraw.Draw(ov)
                od.line([70, 298, 70 + 940 * rl, 298], fill=self.INK + (int(255 * (1 - q)),), width=2)
                od.line([70, self.rule_y, 70 + 940 * out_cubic(ramp(t, vo["a"][0] - 0.4, vo["a"][0] + 0.4)),
                         self.rule_y], fill=self.INK + (int(160 * (1 - q)),), width=1)
                fr.alpha_composite(ov)
            wipe(fr, self.head, t, 0.25, close - 0.3, stagger=0.22, dur=0.7)

            a0 = vo["a"][0]
            up = out_cubic(ramp(t, 1.0, 2.0))
            if up > 0:
                cy = self.pcy + (1 - up) * 1200 + q * 1200
                off, vel = self.track.at(t, self.phone.max_off)
                put_scaled(fr, self.pshadow, self.pcx + 16, cy + 30, 1.0)
                put_scaled(fr, self.phone.render(off, vel), self.pcx, cy, 1.0, 1.0, self.tilt)
            for i, (num, body, t0) in enumerate(self.index):
                nxt = self.index[i + 1][2] if i + 1 < len(self.index) else None
                dim = 1 - 0.55 * smooth(ramp(t, nxt - 0.2, nxt + 0.3)) if nxt else 1.0
                if t >= t0 - 0.2:
                    fr2 = Image.new("RGBA", fr.size, (0, 0, 0, 0))
                    wipe(fr2, num, t, t0 - 0.2, close - 0.3, dur=0.5)
                    rise(fr2, body, t, t0 - 0.05, close - 0.3, stagger=0.03, dist=24)
                    put(fr, fr2, 0, 0, dim)
        if t >= close - 0.1:
            wipe(fr, self.end1, t, close + 0.05, stagger=0.2, dur=0.7)
            rise(fr, self.end_url, t, vo.cue("close", "launch") - 0.1, stagger=0)
            u = out_cubic(ramp(t, vo.cue("close", "launch") + 0.2, vo.cue("close", "launch") + 0.8))
            if u > 0:
                x0, top, x1, bot = self.end_url.line_boxes[0]
                ImageDraw.Draw(fr).line([540 - (x1 - x0) / 2 * u, bot + 8, 540 + (x1 - x0) / 2 * u, bot + 8],
                                        fill=self.GOLD, width=4)
            rise(fr, self.end_sub, t, vo.cue("close", "launch") + 0.4)
        return fr


# ====================================================================== 3
class InvestingForest(Reel):
    """Investing House -- forest green, soft serif, desktop browser + phone."""
    NAME = "investinghouse"
    VOICE = [
        dict(key="hook", say="Investing House is a nationwide wholesale supplier.", gap=0.2),
        dict(key="hook2", say="Their site had to look the part."),
        dict(key="a", say="An authority-first hero.", hold=2.2),
        dict(key="b", say="Product categories at a glance.", hold=2.4),
        dict(key="c", say="And every enquiry goes straight to their inbox."),
        dict(key="close", say="Look the part. Launchboarding dot com."),
    ]
    MINT, CREAM = (126, 226, 184), (236, 244, 238)

    def __init__(self, vo, chk, shots):
        self.vo = vo
        bg = Image.new("RGBA", (W, H))
        top, bot = (12, 46, 34), (5, 22, 15)
        for y in range(H):
            k = y / H
            ImageDraw.Draw(bg).line([0, y, W, y], fill=tuple(int(lerp(a, b, k)) for a, b in zip(top, bot)) + (255,))
        self.bg = grain(glow(bg, 900, 380, 420, (40, 160, 110), 70), 5)
        S = Style("Fraunces_600SemiBold.ttf", 96, self.CREAM, track=-1)
        A = Style("Fraunces_600SemiBold_Italic.ttf", 96, self.MINT, track=-1)
        self.hook = Lines(["Nationwide", "wholesale", "supplier."], 540, 520, S.merged(size=150), chk=chk,
                          label="hook", lh=1.0)
        self.hook2 = Lines(["{Looks the part.}"], 540, self.hook.bottom + 60, A.merged(size=120), accent=A.merged(size=120),
                           chk=chk, label="hook2")
        self.hname = text_sprite("INVESTING HOUSE", "Manrope_800ExtraBold.ttf", 34, self.MINT, 10)[0]
        chk.add("hname", 540 - self.hname.width / 2, 400, 540 + self.hname.width / 2, 444)
        self.eyebrow = text_sprite("INVESTINGHOUSE.NET", "Manrope_800ExtraBold.ttf", 28, self.MINT, 7)[0]
        chk.add("eyebrow", 90, 286, 90 + self.eyebrow.width, 324)
        self.title = Lines(["Investing House"], 90, 330, S.merged(size=84), align="left", chk=chk, label="title")
        self.browser = Browser(shots / "investinghouse-desktop.png", width=900, view_h=520, url="investinghouse.net")
        self.bshadow = device_shadow(self.browser.frame, 36, (0, 0, 0, 150))
        self.bx, self.by = 90, 500
        self.phone = Phone(shots / "investinghouse.png", width=300, body=(14, 18, 16), ring=(60, 90, 75))
        self.pshadow = device_shadow(self.phone.body, 26, (0, 0, 0, 160))
        self.px, self.py = 700, 860
        a, b, c = vo["a"][0], vo["b"][0], vo["c"][0]
        self.track = Track([(a, 0.0), (b + 0.6, 0.33), (c + 0.8, 0.86)], move=1.1)
        self.caps = []
        for lines, t0, t1 in [(["Authority-first", "{hero.}"], a, b), (["Categories", "{at a glance.}"], b, c),
                              (["Enquiries,", "{straight to inbox.}"], c, vo["close"][0])]:
            L = Lines(lines, 90, 1200, S.merged(size=62), accent=A.merged(size=62), align="left", max_w=580,
                      chk=chk, label="caption")
            self.caps.append((L, t0, t1))
        self.end = Lines(["Look", "{the part.}"], 540, 560, S.merged(size=170), accent=A.merged(size=170),
                         lh=1.0, chk=chk, label="end")
        u = pill("launchboarding.com", "Manrope_800ExtraBold.ttf", 46, (8, 30, 20), self.MINT + (255,), 48, 26)
        self.url = u
        self.url_y = self.end.bottom + 90
        chk.add("url", 540 - u.width / 2, self.url_y, 540 + u.width / 2, self.url_y + u.height)
        self.sub = Lines(["Websites · Branding · Meta Ads"], 540, self.url_y + u.height + 50,
                         Style("Manrope_500Medium.ttf", 36, (160, 196, 178)), chk=chk, label="sub")

    def covers(self):
        return [(self.vo["b"][0] + 1.4, "cover")]

    def frame(self, t):
        vo, fr = self.vo, self.bg.copy()
        a0, close = vo["a"][0], vo["close"][0]
        hal, hdy = inout(t, 0.05, a0 - 0.35, din=0.4)
        put(fr, self.hname, 540 - self.hname.width / 2, 400 - PAD + hdy * 0.5, hal)
        rise(fr, self.hook, t, 0.3, a0 - 0.35, stagger=0.14, dur=0.6)
        rise(fr, self.hook2, t, vo["hook2"][0] - 0.05, a0 - 0.35)
        if a0 - 0.5 <= t < close + 0.5:
            al, dy = inout(t, a0 - 0.3, close - 0.2)
            put(fr, self.eyebrow, 90 - PAD, 286 - PAD + dy, al)
            rise(fr, self.title, t, a0 - 0.25, close - 0.2)
            frac, vel = self.track.at(t, 1.0)
            ba, bdy = inout(t, a0 - 0.4, close - 0.25, din=0.6, dist=120)
            put(fr, self.bshadow, self.bx - 102, self.by - 84 + bdy, ba)
            put(fr, self.browser.render(frac * self.browser.max_off), self.bx, self.by + bdy, ba)
            pa, pdy = inout(t, a0 + 0.1, close - 0.25, din=0.6, dist=220)
            put(fr, self.pshadow, self.px - 78, self.py - 64 + pdy, pa)
            put(fr, self.phone.render(frac * self.phone.max_off, vel * self.phone.max_off * 0.5),
                self.px, self.py + pdy, pa)
            for L, t0, t1 in self.caps:
                rise(fr, L, t, t0 - 0.05, t1 - 0.3, stagger=0.05)
        if t >= close - 0.1:
            rise(fr, self.end, t, close, stagger=0.09)
            al, dy = inout(t, vo.cue("close", "launch") - 0.1)
            put(fr, self.url, 540 - self.url.width / 2, self.url_y + dy, al)
            rise(fr, self.sub, t, vo.cue("close", "launch") + 0.3)
        return fr


# ====================================================================== 4
class BarulloPoster(Reel):
    """El Barullo -- their red, condensed poster type, slams, tilted phone."""
    NAME = "elbarullo"
    VOICE = [
        dict(key="hook", say="Premium products. Wholesale prices. Delivered fast."),
        dict(key="a", say="El Bah-roo-yo needed one bold page to show how big their operation really is."),
        dict(key="b", say="Full-bleed imagery. The offer on the very first screen."),
        dict(key="c", say="And one clear path to contact."),
        dict(key="close", say="Big business energy. Launchboarding dot com."),
    ]
    RED, BLACK, WHITE = (215, 25, 42), (11, 11, 11), (255, 255, 255)

    def __init__(self, vo, chk, shots):
        self.vo = vo
        self.red, self.black = solid(self.RED), grain(solid(self.BLACK), 5)
        A = Style("Anton_400Regular.ttf", 250, self.WHITE, upper=True)
        self.hook = Lines(["Premium.", "Wholesale.", "{Fast.}"], 540, 330, A, accent=A.merged(color=self.BLACK),
                          lh=0.98, max_w=920, chk=chk, label="hook")
        self.hook_t = [vo.cue("hook", "premium"), vo.cue("hook", "wholesale"), vo.cue("hook", "delivered")]
        self.flips = self.hook_t[1:]
        self.name = text_sprite("EL BARULLO", "Anton_400Regular.ttf", 64, self.WHITE, 3)[0]
        chk.add("name", 540 - self.name.width / 2, 270, 540 + self.name.width / 2, 350)
        big = text_sprite("EL BARULLO", "Anton_400Regular.ttf", 400, (0, 0, 0, 0))[0]
        outline = Image.new("RGBA", big.size, (0, 0, 0, 0))
        ImageDraw.Draw(outline).text((PAD, PAD), "EL BARULLO", font=F("Anton_400Regular.ttf", 400),
                                     fill=(0, 0, 0, 0), stroke_width=3, stroke_fill=self.RED + (150,))
        self.ghost = outline.rotate(90, expand=True)
        self.phone = Phone(shots / "elbarullo.png", width=560, body=(24, 24, 24), ring=(60, 60, 60))
        self.tilt = -6.0
        self.pshadow = device_shadow(self.phone.body, 40, (215, 25, 42, 90), self.tilt)
        a, b, c = vo["a"][0], vo["b"][0], vo["c"][0]
        self.track = Track([(a + 0.4, 0.0), (vo.cue("a", "operation") + 0.4, 0.32), (b + 0.7, 0.52),
                            (vo.cue("b", "offer") + 0.5, 0.0), (c + 0.7, 0.93)], move=0.85)
        self.caps = []
        for text, t0 in [("One bold page", vo.cue("a", "bold")), ("Full-bleed imagery", b),
                         ("Offer up front", vo.cue("b", "offer")), ("One path to contact", vo.cue("c", "path"))]:
            spr = text_sprite(text.upper(), "Anton_400Regular.ttf", 78, self.WHITE, 2)[0]
            bar = rrect(spr.width + 50, spr.height + 6, 4, self.RED + (255,))
            bar.alpha_composite(spr, (25, 3))
            chk.add("caption", 540 - bar.width / 2 - 30, 1250, 540 + bar.width / 2 + 30, 1250 + bar.height + 20)
            self.caps.append((bar, t0))
        self.end = Lines(["Big business", "{energy.}"], 540, 520, A.merged(size=190), accent=A.merged(size=190, color=self.BLACK),
                         lh=0.98, max_w=920, chk=chk, label="end")
        self.url = pill("LAUNCHBOARDING.COM", "Anton_400Regular.ttf", 58, self.WHITE, self.BLACK + (255,), 50, 24, radius=8, track=2)
        self.url_y = self.end.bottom + 80
        chk.add("url", 540 - self.url.width / 2, self.url_y, 540 + self.url.width / 2, self.url_y + self.url.height)
        self.sub = Lines(["Websites · Branding · Meta Ads"], 540, self.url_y + self.url.height + 50,
                         Style("DMSans_700Bold.ttf", 36, self.WHITE), chk=chk, label="sub")

    def covers(self):
        return [(self.vo.cue("b", "offer") + 0.7, "cover")]

    def frame(self, t):
        vo = self.vo
        a0, close = vo["a"][0], vo["close"][0]
        if t < a0 - 0.1:
            fr = (self.black if self.flips[0] <= t < self.flips[1] else self.red).copy()
            slam(fr, self.hook, t, 0, a0 - 0.25, times=[x - 0.06 for x in self.hook_t], dur=0.2)
            return fr
        if t >= close - 0.05:
            fr = self.red.copy()
            slam(fr, self.end, t, close, times=[close, close + 0.18, vo.cue("close", "energy") - 0.05])
            p = ramp(t, vo.cue("close", "launch") - 0.1, vo.cue("close", "launch") + 0.2)
            put_scaled(fr, self.url, 540, self.url_y + self.url.height / 2, 1 + 0.6 * (1 - out_cubic(p)), min(1, p * 3))
            rise(fr, self.sub, t, vo.cue("close", "launch") + 0.3)
            return fr
        fr = self.black.copy()
        put(fr, self.ghost, 540 - self.ghost.width / 2, 960 - self.ghost.height / 2 - (t - a0) * 40)
        al, dy = inout(t, a0 - 0.1, close - 0.3)
        put(fr, self.name, 540 - self.name.width / 2, 270 - PAD + dy * 0.4, al)
        punch = 0.0
        for _, t0 in self.caps:
            punch = max(punch, 1 - smooth(ramp(t, t0, t0 + 0.35)) if t >= t0 else 0)
        up = out_cubic(ramp(t, a0 - 0.1, a0 + 0.45))
        cy = 1010 + (1 - up) * 1300 + 1300 * in_cubic(ramp(t, close - 0.35, close))
        off, vel = self.track.at(t, self.phone.max_off)
        put_scaled(fr, self.pshadow, 560, cy + 30, 1.0)
        put_scaled(fr, self.phone.render(off, vel), 540, cy, 1 + 0.035 * punch, 1.0, self.tilt)
        cur = None
        for bar, t0 in self.caps:
            if t >= t0 - 0.05:
                cur = (bar, t0)
        if cur and t < close - 0.3:
            bar, t0 = cur
            p = ramp(t, t0 - 0.05, t0 + 0.17)
            put_scaled(fr, bar, 540, 1250 + bar.height / 2, 1 + 0.7 * (1 - out_cubic(p)), min(1, p * 3), -3)
        return fr


# ====================================================================== 5
class FoundersBlueprint(Reel):
    """Founders Distribution -- navy blueprint, mono labels, 3-phone carousel."""
    NAME = "founders"
    VOICE = [
        dict(key="hook", say="Founders Distribution helps brands sell on Walmart dot com.", beat=3.2),
        dict(key="a", say="That's a complex service, so the site makes it simple.", hold=2.9),
        dict(key="b", say="It's written for the retail partners they're pitching,", hold=2.9),
        dict(key="c", say="with a way to get in touch at every step."),
        dict(key="close", say="Complex business? Simple site. Launchboarding dot com."),
    ]
    NAVY, CYAN, CORAL, PALE = (10, 26, 63), (94, 234, 212), (255, 122, 92), (226, 234, 255)

    def __init__(self, vo, chk, shots):
        self.vo = vo
        bg = grid(solid(self.NAVY), 54, (120, 170, 255), 18)
        bg = grid(bg, 216, (120, 170, 255), 34, 2)
        d = ImageDraw.Draw(bg)
        for x, y in ((70, 250), (1010, 250), (70, 1480), (1010, 1480)):
            d.line([x - 18, y, x + 18, y], fill=self.CYAN + (150,), width=2)
            d.line([x, y - 18, x, y + 18], fill=self.CYAN + (150,), width=2)
        self.bg = glow(bg, 540, 1000, 420, (60, 110, 255), 60)
        M = Style("SpaceMono_400Regular.ttf", 38, self.CYAN)
        G = Style("SpaceGrotesk_700Bold.ttf", 108, self.PALE, track=-2)
        C = G.merged(color=self.CORAL)
        self.prompt = mono_lines(["> founders_distribution"], 540, 400, M.merged(size=60), align="center", chk=chk,
                                 label="prompt")
        self.hook = [Lines([txt], 540, 540 + 150 * i, G.merged(size=128), accent=C.merged(size=128), chk=chk,
                           label="hook") for i, txt in enumerate(["Helps brands", "sell on", "{Walmart.com}"])]
        self.hook_t = [vo.cue("hook", "helps"), vo.cue("hook", "sell"), vo.cue("hook", "Walmart")]
        self.labels, self.heads = [], []
        a, b, c = vo["a"][0], vo["b"][0], vo["c"][0]
        for n, (lab, lines, t0, t1) in enumerate([
                ("[01] SERVICE_MODEL", ["Complex service.", "{Simple site.}"], a, b),
                ("[02] RETAIL_PARTNERS", ["Written for", "{retail partners.}"], b, c),
                ("[03] ENQUIRIES", ["Contact at", "{every step.}"], c, vo["close"][0])]):
            self.labels.append((mono_lines([lab], 540, 266, M.merged(size=32), align="center", chk=chk, label="lab"), t0, t1))
            self.heads.append((Lines(lines, 540, 322, G.merged(size=86), accent=C.merged(size=86), chk=chk, label="head"), t0, t1))
        self.phones = [Phone(shots / "founders.png", width=380, body=(16, 22, 44), ring=(94, 234, 212))
                       for _ in range(4)]
        self.offs = [0.0, 0.34, 0.6, 0.88]
        self.beats = [a, b, c]
        self.cache = {}
        self.end_p = mono_lines(["> launchboarding.com_"], 540, 520, M.merged(size=44), align="center", chk=chk, label="endp")
        self.end = Lines(["Complex business?", "{Simple site.}"], 540, 640, G.merged(size=100), accent=C.merged(size=100),
                         chk=chk, label="end")
        self.url = pill("launchboarding.com", "SpaceGrotesk_700Bold.ttf", 46, self.NAVY, self.CORAL + (255,), 48, 26)
        self.url_y = self.end.bottom + 80
        chk.add("url", 540 - self.url.width / 2, self.url_y, 540 + self.url.width / 2, self.url_y + self.url.height)
        self.sub = Lines(["websites / branding / meta_ads"], 540, self.url_y + self.url.height + 50,
                         Style("SpaceMono_400Regular.ttf", 32, (150, 170, 220)), chk=chk, label="sub")

    def covers(self):
        return [(self.vo["b"][0] + 1.2, "cover")]

    def _phone(self, i, drift):
        off = (self.offs[i] + drift) * self.phones[i].max_off
        key = (i, int(off) // 2)
        if key not in self.cache:
            self.cache = {k: v for k, v in self.cache.items() if k[0] != i}
            self.cache[key] = self.phones[i].render(off)
        return self.cache[key]

    def frame(self, t):
        vo, fr = self.vo, self.bg.copy()
        a0, close = vo["a"][0], vo["close"][0]
        type_on(fr, self.prompt, t, 0.05, a0 - 0.35, cps=24 * vo.pace, cursor=self.CYAN + (255,))
        for L, t0 in zip(self.hook, self.hook_t):
            rise(fr, L, t, t0 - 0.15, a0 - 0.35, stagger=0.06)
        if a0 - 0.5 <= t < close + 0.4:
            for L, t0, t1 in self.labels:
                type_on(fr, L, t, t0 - 0.1, t1 - 0.25, cps=40)
            for L, t0, t1 in self.heads:
                rise(fr, L, t, t0, t1 - 0.25, stagger=0.06)
            # carousel: slot positions for phone i relative to the current beat
            step = 0.0
            for k, tb in enumerate(self.beats[1:], 1):
                step += smooth(ramp(t, tb - 0.25, tb + 0.45))
            enter = out_cubic(ramp(t, a0 - 0.5, a0 + 0.3))
            leave = in_cubic(ramp(t, close - 0.3, close + 0.2))
            slots = []
            for i in range(4):
                s = i - step                       # 0 = centre, -1 left, 1 right
                if abs(s) > 1.6:
                    continue
                x = 540 + 330 * s
                k = 1.0 - 0.24 * min(1, abs(s))
                dim = 1.0 - 0.45 * min(1, abs(s))
                slots.append((abs(s), i, x, k, dim))
            for _, i, x, k, dim in sorted(slots, reverse=True):
                drift = 0.06 * ramp(t, self.beats[min(i, 2)], self.beats[min(i, 2)] + 2.5) if i < 3 else 0
                spr = self._phone(i, drift)
                y = 1040 + (1 - enter) * 1400 + leave * 1400
                put_scaled(fr, spr, x, y, k, 1.0)
                if dim < 0.99:
                    shade = Image.new("RGBA", (round(spr.width * k), round(spr.height * k)), self.NAVY + (int(255 * (1 - dim)),))
                    m = spr.getchannel("A").resize(shade.size)
                    shade.putalpha(m.point(lambda v: int(v * (1 - dim))))
                    put(fr, shade, x - shade.width / 2, y - shade.height / 2)
        if t >= close - 0.1:
            type_on(fr, self.end_p, t, close, cps=34, cursor=self.CYAN + (255,))
            rise(fr, self.end, t, close + 0.1)
            al, dy = inout(t, vo.cue("close", "launch") - 0.1)
            put(fr, self.url, 540 - self.url.width / 2, self.url_y + dy, al)
            rise(fr, self.sub, t, vo.cue("close", "launch") + 0.3)
        return fr


# ====================================================================== 6
class Elevat8Bleed(Reel):
    """Elevat8 Sourcing -- black, wide display type, full-bleed site tour."""
    NAME = "elevat8"
    VOICE = [
        dict(key="hook", say="Elevate Eight Sourcing connects businesses to top-quality products."),
        dict(key="a", say="One page. One goal.", hold=2.2),
        dict(key="b", say="Categories up front, with the imagery to sell them."),
        dict(key="c", say="And lead capture with zero clutter."),
        dict(key="close", say="One page can be all you need. Launchboarding dot com."),
    ]
    BLUE = ((96, 165, 250), (167, 139, 250))

    def __init__(self, vo, chk, shots):
        self.vo = vo
        self.bg = glow(glow(solid((4, 4, 8)), 900, 300, 420, (37, 99, 235), 80), 120, 1600, 380, (124, 58, 237), 50)
        Y = Style("Syne_800ExtraBold.ttf", 118, (255, 255, 255), track=-2)
        G = Y.merged(gradient=self.BLUE)
        self.eyebrow = text_sprite("ELEVAT8 SOURCING", "Manrope_800ExtraBold.ttf", 30, (150, 170, 210), 9)[0]
        chk.add("eyebrow", 540 - self.eyebrow.width / 2, 470, 540 + self.eyebrow.width / 2, 510)
        self.hook = Lines(["Top-quality", "{sourcing.}"], 540, 540, Y, accent=G, chk=chk, label="hook")
        self.peek_top = self.hook.bottom + 110
        self.sheet = Phone(shots / "elevat8.png", width=900, body=(20, 20, 28), ring=(60, 70, 100))
        self.card_mask = None
        a, b, c = vo["a"][0], vo["b"][0], vo["c"][0]
        self.track = Track([(a, 0.0), (a + 1.6, 0.12), (b + 1.2, 0.45), (c + 1.0, 0.9)], move=1.3)
        self.caps = []
        for n, (text, t0, t1) in enumerate([("One page. One goal.", a, b), ("Categories up front", b, c),
                                             ("Zero-clutter lead capture", c, vo["close"][0])]):
            L = Lines([text], 130, 1300, Style("Syne_700Bold.ttf", 58, (255, 255, 255)), align="left", max_w=800,
                      chk=chk, label="cap")
            num = text_sprite(f"0{n + 1} / 03", "Manrope_700Bold.ttf", 26, (150, 170, 210), 3)[0]
            self.caps.append((L, num, t0, t1))
        chk.add("capnum", 130, 1260, 300, 1292)
        self.end = Lines(["One page", "can be", "{all you need.}"], 540, 480, Y.merged(size=112), accent=G.merged(size=112),
                         lh=1.02, chk=chk, label="end")
        self.url = pill("launchboarding.com", "Manrope_800ExtraBold.ttf", 46, (255, 255, 255), (37, 99, 235, 255), 48, 26)
        self.url_y = self.end.bottom + 90
        chk.add("url", 540 - self.url.width / 2, self.url_y, 540 + self.url.width / 2, self.url_y + self.url.height)
        self.sub = Lines(["Websites · Branding · Meta Ads"], 540, self.url_y + self.url.height + 50,
                         Style("Manrope_500Medium.ttf", 36, (150, 160, 190)), chk=chk, label="sub")
        self.glass = rrect(860, 190, 30, (8, 10, 20, 205), (255, 255, 255, 30), 2)

    def covers(self):
        return [(self.vo["b"][0] + 1.5, "cover")]

    def frame(self, t):
        vo, fr = self.vo, self.bg.copy()
        a0, close = vo["a"][0], vo["close"][0]
        al, dy = inout(t, 0.1, a0 - 0.4)
        put(fr, self.eyebrow, 540 - self.eyebrow.width / 2, 470 - PAD + dy, al)
        rise(fr, self.hook, t, 0.2, a0 - 0.4, stagger=0.08)
        if 0.3 <= t < close + 0.4:
            e = out_cubic(ramp(t, 0.35, 1.35))
            p = out_cubic(ramp(t, a0 - 0.45, a0 + 0.5))
            q = in_cubic(ramp(t, close - 0.35, close + 0.15))
            off, vel = self.track.at(t, self.sheet.max_off)
            dev = self.sheet.render(off, vel)
            k = (0.86 + 0.14 * p) * (1 + 0.03 * ramp(t, a0, close)) * (1 - 0.15 * q)
            top = lerp(self.peek_top, 300, p) + (1 - e) * 900
            put_scaled(fr, dev, 540, top + dev.height / 2 * k, k, min(1, e * 1.6) * (1 - q))
            for L, num, t0, t1 in self.caps:
                ga, gdy = inout(t, t0 - 0.1, t1 - 0.25, dist=30)
                if ga > 0:
                    put(fr, self.glass, 110, 1240 + gdy, ga)
                    put(fr, num, 130 - PAD, 1262 - PAD + gdy, ga)
                    rise(fr, L, t, t0, t1 - 0.25, stagger=0.06, dist=30)
        if t >= close - 0.1:
            rise(fr, self.end, t, close, stagger=0.07)
            al, dy = inout(t, vo.cue("close", "launch") - 0.1)
            put(fr, self.url, 540 - self.url.width / 2, self.url_y + dy, al)
            rise(fr, self.sub, t, vo.cue("close", "launch") + 0.3)
        return fr


# ====================================================================== 7
class VoltivaIndustrial(Reel):
    """Voltiva Wholesale -- concrete + safety yellow, marquee band, cropped phone."""
    NAME = "voltiva"
    VOICE = [
        dict(key="hook", say="Vohl-teeva Wholesale sells electronics and toys by the pallet.", gap=0.2),
        dict(key="hook2", say="Trade accounts only."),
        dict(key="a", say="So the site filters for serious buyers."),
        dict(key="b", say="They browse the product catalog,"),
        dict(key="c", say="then request the full catalog in one tap."),
        dict(key="close", say="Built for the buyers you want. Launchboarding dot com."),
    ]
    CONC, INK, YEL = (233, 232, 228), (17, 17, 17), (255, 213, 0)

    def __init__(self, vo, chk, shots):
        self.vo = vo
        self.bg = grain(solid(self.CONC), 9)
        d = ImageDraw.Draw(self.bg)
        for i in range(-2, 30):     # hazard stripe along the very bottom
            x = i * 70
            d.polygon([(x, H), (x + 35, H), (x + 85, H - 50), (x + 50, H - 50)], fill=self.INK)
        d.rectangle([0, H - 50, W, H - 46], fill=self.INK)
        A = Style("ArchivoBlack_400Regular.ttf", 150, self.INK, upper=True, track=-2)
        self.label = pill("VOLTIVA WHOLESALE", "ArchivoBlack_400Regular.ttf", 34, self.YEL, self.INK + (255,), 26, 16,
                          radius=6, track=2)
        chk.add("label", 70, 270, 70 + self.label.width, 270 + self.label.height)
        self.kinds = text_sprite("ELECTRONICS + TOYS", "DMSans_700Bold.ttf", 34, self.INK, 3)[0]
        chk.add("kinds", 1010 - self.kinds.width, 284, 1010, 330)
        self.head = Lines(["Sold by", "the {pallet.}"], 70, 380, A, align="left", lh=0.98, chk=chk, label="head")
        pal = vo.cue("hook", "pallet")
        self.head_t = [0.4, 0.55, pal - 0.3, pal - 0.15]
        band_text = "   TRADE ACCOUNTS ONLY   /   PALLET PRICING   /   CATALOG ON REQUEST   /"
        unit = text_sprite(band_text, "ArchivoBlack_400Regular.ttf", 46, self.INK, 2)[0]
        self.band_unit = unit
        self.band_y = self.head.bottom + 70
        self.phone = Phone(shots / "voltiva.png", width=720, body=(20, 20, 20), ring=(60, 60, 60))
        self.pshadow = device_shadow(self.phone.body, 40, (0, 0, 0, 120))
        self.py = self.band_y + 170
        a, b, c = vo["a"][0], vo["b"][0], vo["c"][0]
        self.track = Track([(a, 0.0), (a + 1.3, 0.1), (b + 0.9, 0.36), (c + 0.9, 0.8)], move=1.0)
        self.tags = []
        y = self.py + 160
        for text, t0 in [("Serious buyers only", a), ("Browse the catalog", b), ("Request in one tap", vo.cue("c", "request"))]:
            p = pill(text.upper(), "ArchivoBlack_400Regular.ttf", 40, self.YEL, self.INK + (255,), 30, 20, radius=6, track=1)
            sp, pad = shadowed(p, 16, 10, (0, 0, 0, 120))
            chk.add("tag", 70, y, 70 + p.width, y + p.height)
            self.tags.append((sp, pad, y, t0))
            y += p.height + 26
        self.yellow = solid(self.YEL)
        self.end = Lines(["Built for", "{real buyers.}"], 540, 560, A.merged(size=140), accent=A.merged(size=140, color=self.YEL),
                         lh=1.05, max_w=920, chk=chk, label="end")
        self.url = pill("launchboarding.com", "ArchivoBlack_400Regular.ttf", 44, self.YEL, self.INK + (255,), 46, 26, radius=8)
        self.url_y = self.end.bottom + 90
        chk.add("url", 540 - self.url.width / 2, self.url_y, 540 + self.url.width / 2, self.url_y + self.url.height)
        self.sub = Lines(["Websites · Branding · Meta Ads"], 540, self.url_y + self.url.height + 50,
                         Style("DMSans_700Bold.ttf", 36, self.INK), chk=chk, label="sub")

    def covers(self):
        return [(self.vo["c"][0] + 1.0, "cover")]

    def _band(self, t, angle):
        off = int(t * 170) % self.band_unit.width
        strip = Image.new("RGBA", (1600, 104), self.YEL + (255,))
        x = -off
        while x < 1600:
            strip.alpha_composite(self.band_unit, (x, 104 // 2 - self.band_unit.height // 2))
            x += self.band_unit.width
        d = ImageDraw.Draw(strip)
        d.rectangle([0, 0, 1600, 5], fill=self.INK)
        d.rectangle([0, 98, 1600, 104], fill=self.INK)
        return strip.rotate(angle, resample=Image.BICUBIC, expand=True)

    def frame(self, t):
        vo = self.vo
        a0, close = vo["a"][0], vo["close"][0]
        if t >= close - 0.05:
            fr = self.yellow.copy()
            wipe_t = vo.cue("close", "buyers") - 0.2
            for w in self.end.words:          # accent words sit on a black bar
                if w["acc"] and t >= wipe_t:
                    p = out_cubic(ramp(t, wipe_t, wipe_t + 0.4))
                    x0 = w["left"] - 14
                    ImageDraw.Draw(fr).rectangle([x0, w["base"] - w["asc"] * 0.92, x0 + (w["w"] + 28) * p,
                                                  w["base"] + 18], fill=self.INK)
            slam(fr, self.end, t, close, times=[close, close + 0.15, wipe_t, wipe_t + 0.12], dur=0.2)
            al, dy = inout(t, vo.cue("close", "launch") - 0.1)
            put(fr, self.url, 540 - self.url.width / 2, self.url_y + dy, al)
            rise(fr, self.sub, t, vo.cue("close", "launch") + 0.3)
            return fr
        fr = self.bg.copy()
        q = smooth(ramp(t, close - 0.35, close))
        for w in self.head.words:
            if w["acc"]:
                p = out_cubic(ramp(t, self.head_t[3] + 0.15, self.head_t[3] + 0.55)) * (1 - q)
                if p > 0:
                    ImageDraw.Draw(fr).rectangle([w["left"] - 12, w["base"] - w["asc"] * 0.9,
                                                  w["left"] - 12 + (w["w"] + 24) * p, w["base"] + 16], fill=self.YEL)
        lp = ramp(t, 0.05, 0.3)
        put_scaled(fr, self.label, 70 + self.label.width / 2, 270 + self.label.height / 2,
                   1 + 0.5 * (1 - out_cubic(lp)), min(1, lp * 3) * (1 - q))
        kp = out_cubic(ramp(t, vo.cue("hook", "electronics") - 0.1, vo.cue("hook", "electronics") + 0.3))
        put(fr, self.kinds, 1010 - self.kinds.width + PAD + (1 - kp) * 60, 284 - PAD, kp * (1 - q))
        slam(fr, self.head, t, 0, close - 0.35, times=self.head_t, dur=0.22)
        bp = out_cubic(ramp(t, vo["hook2"][0] - 0.15, vo["hook2"][0] + 0.3))
        if bp > 0:
            band = self._band(t, 4)
            put(fr, band, 540 - band.width / 2 + (1 - bp) * 1400, self.band_y - 40, 1 - q)
        up = out_cubic(ramp(t, self.head_t[3] + 0.3, self.head_t[3] + 1.2))
        if up > 0:
            y = self.py + (1 - up) * 1100 + q * 900
            off, vel = self.track.at(t, self.phone.max_off)
            put(fr, self.pshadow, 260 - 102, y - 80)
            put(fr, self.phone.render(off, vel), 260, y)
        for sp, pad, y, t0 in self.tags:
            p = ramp(t, t0 - 0.05, t0 + 0.3)
            if p > 0:
                put(fr, sp, 70 - pad - (1 - out_back(p)) * 300, y - pad, min(1, p * 2) * (1 - q))
        return fr


# ====================================================================== 8
class TovexaChecklist(Reel):
    """Tovexa One -- white, navy and red, phone beside ticking checklist cards."""
    NAME = "tovexa"
    VOICE = [
        dict(key="hook", say="Sourced right. Delivered on time."),
        dict(key="a", say="Toh-vexa One connects retailers and online sellers to bulk inventory, plus the freight to move it."),
        dict(key="b", say="So the site puts the offer in the very first line,"),
        dict(key="c", say="builds category browsing right in, and gives you two calls to action you can't miss."),
        dict(key="close", say="Clear offer, clear wins. Launchboarding dot com."),
    ]
    NAVY, RED, BG, GREY = (14, 27, 77), (224, 38, 47), (246, 247, 251), (96, 104, 130)

    def __init__(self, vo, chk, shots):
        self.vo = vo
        self.bg = glow(solid(self.BG), 980, 300, 380, (224, 38, 47), 26)
        B = Style("BricolageGrotesque_800ExtraBold.ttf", 120, self.NAVY, track=-2)
        R = B.merged(color=self.RED)
        self.hook = Lines(["Sourced right.", "{Delivered}", "{on time.}"], 540, 560, B, accent=R, lh=1.0, chk=chk, label="hook")
        CX, CW = 620, 390
        self.CX, self.CW = CX, CW
        self.title = Lines(["Tovexa", "One"], CX, 330, B.merged(size=88), align="left", max_w=CW, lh=0.95,
                           chk=chk, label="title")
        self.blurb = Lines(wrap("Bulk inventory, plus the freight to move it.", "DMSans_500Medium.ttf", 34, CW),
                           CX, self.title.bottom + 20, Style("DMSans_500Medium.ttf", 34, self.GREY), align="left",
                           lh=1.25, chk=chk, label="blurb")
        self.phone = Phone(shots / "tovexa.png", width=520, body=(14, 27, 77), ring=(40, 56, 120))
        self.pshadow = device_shadow(self.phone.body, 34, (14, 27, 77, 90))
        self.px, self.py = 70, 330
        a, b, c = vo["a"][0], vo["b"][0], vo["c"][0]
        self.track = Track([(a + 0.6, 0.0), (vo.cue("a", "bulk") + 0.6, 0.12), (vo.cue("a", "freight") + 0.6, 0.2),
                            (b + 0.8, 0.0), (vo.cue("c", "category") + 0.7, 0.33),
                            (vo.cue("c", "two calls") + 0.7, 0.0)], move=1.0)
        self.cards = []
        y = self.blurb.bottom + 70
        for text, t0 in [("Offer in the first line", vo.cue("b", "offer")), ("Categories built in", vo.cue("c", "category")),
                         ("Two clear calls to action", vo.cue("c", "two calls"))]:
            lines = wrap(text, "BricolageGrotesque_600SemiBold.ttf", 38, CW - 120)
            h = 56 + 46 * len(lines)
            card = rrect(CW, h, 28, self.NAVY + (255,))
            d = ImageDraw.Draw(card)
            for j, line in enumerate(lines):
                d.text((96, 30 + j * 46), line, font=F("BricolageGrotesque_600SemiBold.ttf", 38), fill=(255, 255, 255))
            sp, pad = shadowed(card, 20, 12, (14, 27, 77, 80))
            chk.add("card", CX, y, CX + CW, y + h)
            self.cards.append((sp, pad, y, t0, h))
            y += h + 30
        self.navy = solid(self.NAVY)
        self.end = Lines(["Clear offer.", "{Clear wins.}"], 540, 600, B.merged(size=150, color=(255, 255, 255)),
                         accent=R.merged(size=150), lh=1.02, chk=chk, label="end")
        self.url = pill("launchboarding.com", "BricolageGrotesque_800ExtraBold.ttf", 46, self.NAVY, (255, 255, 255, 255), 48, 26)
        self.url_y = self.end.bottom + 90
        chk.add("url", 540 - self.url.width / 2, self.url_y, 540 + self.url.width / 2, self.url_y + self.url.height)
        self.sub = Lines(["Websites · Branding · Meta Ads"], 540, self.url_y + self.url.height + 50,
                         Style("DMSans_500Medium.ttf", 36, (170, 180, 215)), chk=chk, label="sub")

    def covers(self):
        return [(self.vo.cue("c", "two calls") + 1.0, "cover")]

    def frame(self, t):
        vo = self.vo
        a0, close = vo["a"][0], vo["close"][0]
        if t >= close - 0.05:
            fr = self.navy.copy()
            pop(fr, self.end, t, close, stagger=0.1)
            al, dy = inout(t, vo.cue("close", "launch") - 0.1)
            put(fr, self.url, 540 - self.url.width / 2, self.url_y + dy, al)
            rise(fr, self.sub, t, vo.cue("close", "launch") + 0.3)
            return fr
        fr = self.bg.copy()
        pop(fr, self.hook, t, 0.1, a0 - 0.35, stagger=0.12)
        q = smooth(ramp(t, close - 0.35, close))
        if a0 - 0.5 <= t:
            up = out_cubic(ramp(t, a0 - 0.45, a0 + 0.4))
            y = self.py + (1 - up) * 1500 + q * 1500
            off, vel = self.track.at(t, self.phone.max_off)
            put(fr, self.pshadow, self.px - 102, y - 80)
            put(fr, self.phone.render(off, vel), self.px, y)
            rise(fr, self.title, t, a0 - 0.1, close - 0.35)
            rise(fr, self.blurb, t, vo.cue("a", "retailers") - 0.1, close - 0.35, stagger=0.03, dist=24)
            for sp, pad, y, t0, h in self.cards:
                p = ramp(t, t0 - 0.1, t0 + 0.3)
                if p <= 0:
                    continue
                put_scaled(fr, sp, self.CX + self.CW / 2, y + h / 2, 0.85 + 0.15 * out_back(p), min(1, p * 2) * (1 - q))
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                cx, cy, r = self.CX + 50, y + 28 + 23, 24
                ck = out_cubic(ramp(t, t0 + 0.15, t0 + 0.5))
                al = int(255 * (1 - q))
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=self.RED + (al,))
                if ck > 0:
                    pts = [(cx - 11, cy + 1), (cx - 3, cy + 9), (cx + 12, cy - 8)]
                    seg1 = min(1, ck * 2)
                    p1 = (lerp(pts[0][0], pts[1][0], seg1), lerp(pts[0][1], pts[1][1], seg1))
                    d.line([pts[0], p1], fill=(255, 255, 255, al), width=5)
                    if ck > 0.5:
                        s2 = (ck - 0.5) * 2
                        d.line([pts[1], (lerp(pts[1][0], pts[2][0], s2), lerp(pts[1][1], pts[2][1], s2))],
                               fill=(255, 255, 255, al), width=5)
                fr.alpha_composite(ov)
        return fr


REELS = {r.NAME: r for r in (LaunchNeon, SoccoEditorial, InvestingForest, BarulloPoster, FoundersBlueprint,
                             Elevat8Bleed, VoltivaIndustrial, TovexaChecklist)}
