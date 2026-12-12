"""The three Launchboarding brand reels -- why we exist, one spot, how it works.

Same contract as looks_sites: VOICE lines, sprites built once in __init__
from the measured voice timeline, frame(t) draws. Every claim spoken here is
taken from the site's own copy (intake ~10 minutes, 50% deposit with the
balance at handover, 3-5 business days for business sites, the client
portal, brand files that are yours to keep) and every price from
src/lib/catalog.ts.
"""
import math

from PIL import Image, ImageDraw

from kit import (
    H, PAD, W, Lines, Style, clamp, grain, glow, in_cubic, inout, lerp, out_back, out_cubic, pill, pop,
    put, put_scaled, ramp, rise, rrect, shadowed, slam, smooth, solid, text_sprite, type_on, mono_lines, wrap,
)
from looks_sites import Reel, lockup, logo_mark


def stamp(im, text, font, size, color, x, base, align="left", track=0.0):
    """Draw text onto a sprite with its baseline at `base`; returns the width."""
    spr, w, asc = text_sprite(text, font, size, color, track)
    x0 = x if align == "left" else x - w if align == "right" else x - w / 2
    put(im, spr, x0 - PAD, base - asc - PAD)
    return w


class Label:
    """One line of static text at a fixed spot, registered with the checker."""

    def __init__(self, text, font, size, color, x, base, align="left", track=0.0, chk=None, label="label"):
        self.spr, self.w, self.asc = text_sprite(text, font, size, color, track)
        self.x0 = x if align == "left" else x - self.w if align == "right" else x - self.w / 2
        self.base = base
        if chk:
            chk.add(label, self.x0, base - self.asc * 0.8, self.x0 + self.w, base + size * 0.22)

    def draw(self, fr, alpha=1.0, dx=0.0, dy=0.0):
        if alpha > 0:
            put(fr, self.spr, self.x0 - PAD + dx, self.base - self.asc - PAD + dy, alpha)


def dashed(d, x0, x1, y, color, dash=14, gap=10, width=3):
    x = x0
    while x < x1:
        d.line([x, y, min(x1, x + dash), y], fill=color, width=width)
        x += dash + gap


def icon(kind, size, ink, accent):
    """Small flat glyphs for the bento tiles."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = size / 72
    lw = max(3, round(5 * s))
    if kind == "web":
        d.rounded_rectangle([4 * s, 10 * s, 68 * s, 62 * s], radius=9 * s, outline=ink, width=lw)
        d.line([4 * s, 24 * s, 68 * s, 24 * s], fill=ink, width=lw)
        for i in range(3):
            d.ellipse([(12 + i * 9) * s, 15 * s, (16 + i * 9) * s, 19 * s], fill=ink)
    elif kind == "logo":
        m = logo_mark(round(52 * s), accent)
        im.alpha_composite(m, ((size - m.width) // 2, (size - m.height) // 2))
    elif kind == "ads":
        for r in (32, 21, 10):
            d.ellipse([36 * s - r * s, 36 * s - r * s, 36 * s + r * s, 36 * s + r * s], outline=ink, width=lw)
        d.ellipse([32 * s, 32 * s, 40 * s, 40 * s], fill=accent)
    elif kind == "pay":
        d.rounded_rectangle([4 * s, 14 * s, 68 * s, 58 * s], radius=8 * s, outline=ink, width=lw)
        d.rectangle([4 * s, 24 * s, 68 * s, 32 * s], fill=ink)
        d.line([14 * s, 47 * s, 32 * s, 47 * s], fill=ink, width=lw)
    elif kind == "portal":
        for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):
            x, y = 6 + i * 33, 6 + j * 33
            d.rounded_rectangle([x * s, y * s, (x + 27) * s, (y + 27) * s], radius=6 * s,
                                fill=accent if (i, j) == (1, 0) else None, outline=ink, width=lw)
    elif kind == "help":
        d.rounded_rectangle([4 * s, 8 * s, 68 * s, 50 * s], radius=14 * s, outline=ink, width=lw)
        d.polygon([(18 * s, 48 * s), (30 * s, 48 * s), (16 * s, 64 * s)], fill=ink)
        for i in range(3):
            d.ellipse([(22 + i * 12) * s, 26 * s, (28 + i * 12) * s, 32 * s], fill=ink)
    return im


# ====================================================================== why
class BrandWhy(Reel):
    """Why Launchboarding exists -- plum chaos, an ivory burst, one calm answer."""
    NAME = "brand-why"
    VOICE = [
        dict(key="hook", say="Starting a business is hard enough.", gap=0.25),
        dict(key="p1", say="You shouldn't need a web designer, a logo designer, and an ads agency,", gap=0.12),
        dict(key="p2", say="plus somewhere to pay them all, and someone to call when it breaks.", gap=0.45),
        dict(key="turn", say="That's why we built Launchboarding.", gap=0.35, beat=1.8),
        dict(key="s1", say="Your website, your brand, and your ads, built by one team.", gap=0.35),
        dict(key="s2", say="One checkout. One portal. One place to ask for help."),
        dict(key="close", say="Launchboarding. Start easier."),
    ]
    PLUM, IVORY, INK = (21, 11, 32), (251, 246, 238), (36, 20, 52)
    LILAC, ROSE, VIOLET, MUTE = (216, 180, 254), (244, 114, 182), (124, 58, 237), (118, 100, 130)
    GRAD = ((124, 58, 237), (219, 39, 119))

    def __init__(self, vo, chk, shots):
        self.vo = vo
        self.plum = grain(glow(solid(self.PLUM), 540, 260, 520, (124, 58, 237), 55), 4)
        self.ivory = grain(solid(self.IVORY), 5)
        FR = Style("Fraunces_600SemiBold.ttf", 150, self.IVORY, track=-1)
        FI = Style("Fraunces_600SemiBold_Italic.ttf", 150, self.ROSE, track=-1)
        self.hook = Lines(["Starting a", "business is", "{hard enough.}"], 540, 560, FR, accent=FI, lh=1.02,
                          max_w=940, chk=chk, label="hook")

        # the usual way: five vendors piling up
        self.need = Lines(["You shouldn't need…"], 540, 280, FI.merged(size=88, color=self.LILAC), chk=chk,
                          label="need")
        self.chips = []
        for text, side, cy, ang, dot, t0 in [
                ("Web designer", "L", 500, -6, self.ROSE, vo.cue("p1", "web designer")),
                ("Logo designer", "R", 690, 5, (251, 191, 36), vo.cue("p1", "logo designer")),
                ("Ads agency", "L", 880, 4, (96, 165, 250), vo.cue("p1", "ads agency")),
                ("Payments", "R", 1070, -5, (52, 211, 153), vo.cue("p2", "pay")),
                ("Tech support", "L", 1260, -3, (248, 113, 113), vo.cue("p2", "call"))]:
            p = pill(text, "DMSans_700Bold.ttf", 64, self.IVORY, (44, 26, 64, 255), pad_x=44, pad_y=28,
                     border=(216, 180, 254, 110), bw=2, dot=dot)
            sp, _ = shadowed(p, 24, 16, (0, 0, 0, 150))
            cx = 100 + p.width / 2 if side == "L" else 980 - p.width / 2
            chk.add("chip", cx - p.width / 2 - 8, cy - p.height / 2 - 30, cx + p.width / 2 + 8, cy + p.height / 2 + 30)
            self.chips.append((sp, cx, cy, ang, t0))
        self.tally = Label("5 vendors. 5 bills. 5 logins.", "DMSans_700Bold.ttf", 46, self.ROSE, 540, 1430, "center",
                           chk=chk, label="tally")

        # the turn: ivory burst + the wordmark
        self.why = Label("That's why we built", "DMSans_500Medium.ttf", 54, self.MUTE, 540, 830, "center", chk=chk,
                         label="why")
        self.logo = lockup("DMSans_700Bold.ttf", 92, self.INK, (0, 0, 0), mark_color=self.VIOLET, gradient=self.GRAD)
        chk.add("logo", 540 - self.logo.width / 2, 900, 540 + self.logo.width / 2, 900 + self.logo.height)

        # one team: three cards
        FD = Style("Fraunces_600SemiBold.ttf", 118, self.INK, track=-1)
        FDI = Style("Fraunces_600SemiBold_Italic.ttf", 118, self.VIOLET, track=-1)
        self.team = Lines(["One team.", "{All of it.}"], 540, 300, FD, accent=FDI, lh=1.02, chk=chk, label="team")
        self.cards = []
        for i, (num, title, sub, fill, cue) in enumerate([
                ("01", "Website", "Built to turn visitors into customers", (237, 228, 255), "website"),
                ("02", "Brand", "Logo, colours, fonts and a brand guide", (255, 228, 239), "brand"),
                ("03", "Ads", "Meta campaigns that find customers", (255, 235, 214), "ads")]):
            card = rrect(940, 210, 40, fill + (255,))
            stamp(card, num, "Fraunces_600SemiBold_Italic.ttf", 86, self.VIOLET, 44, 136)
            stamp(card, title, "DMSans_700Bold.ttf", 70, self.INK, 190, 104)
            stamp(card, sub, "DMSans_500Medium.ttf", 37, self.MUTE, 190, 162)
            sp, pad = shadowed(card, 26, 16, (60, 30, 80, 46))
            y = 620 + i * 240
            chk.add("card", 70, y, 1010, y + 210)
            self.cards.append((sp, pad, y, vo.cue("s1", cue)))

        # one checkout / portal / place
        FB, FBI = FD.merged(size=140), FDI.merged(size=140)
        self.ones = [(Lines(["One {checkout.}"], 540, 470, FB, accent=FBI, chk=chk, label="one"), vo.cue("s2", "checkout")),
                     (Lines(["One {portal.}"], 540, 660, FB, accent=FBI, chk=chk, label="one"), vo.cue("s2", "portal")),
                     (Lines(["One {place}", "for help."], 540, 850, FB, accent=FBI, lh=1.0, chk=chk, label="one"),
                      vo.cue("s2", "place"))]

        # close
        self.end_logo = lockup("DMSans_700Bold.ttf", 80, self.INK, (0, 0, 0), mark_color=self.VIOLET, gradient=self.GRAD)
        chk.add("endlogo", 540 - self.end_logo.width / 2, 560, 540 + self.end_logo.width / 2, 560 + self.end_logo.height)
        self.end = Lines(["Start {easier.}"], 540, 740, FD.merged(size=168), accent=FDI.merged(size=168), chk=chk,
                         label="end")
        self.url = pill("launchboarding.com", "DMSans_700Bold.ttf", 48, self.IVORY, self.PLUM + (255,), 50, 28)
        self.url_y = self.end.bottom + 90
        chk.add("url", 540 - self.url.width / 2, self.url_y, 540 + self.url.width / 2, self.url_y + self.url.height)
        self.sub = Lines(["Websites · Branding · Meta Ads"], 540, self.url_y + self.url.height + 50,
                         Style("DMSans_500Medium.ttf", 36, self.MUTE), chk=chk, label="sub")

    def covers(self):
        return [(self.vo.cue("p2", "breaks") + 0.7, "cover")]

    def _plum(self, t):
        vo, fr = self.vo, self.plum.copy()
        p1, turn = vo["p1"][0], vo["turn"][0]
        rise(fr, self.hook, t, 0.15, p1 - 0.3, stagger=0.1, dur=0.6)
        if t >= p1 - 0.3:
            rise(fr, self.need, t, p1 - 0.15, stagger=0.06)
            landed = sum(1 for *_, t0 in self.chips if t >= t0 + 0.2)
            shake = 1.4 * landed / len(self.chips)
            for i, (sp, cx, cy, ang, t0) in enumerate(self.chips):
                p = ramp(t, t0 - 0.12, t0 + 0.3)
                if p <= 0:
                    continue
                y = cy - 260 * (1 - out_back(p))
                k = 1.15 - 0.15 * out_cubic(p)
                a = ang + shake * math.sin(t * 9 + i * 1.7)
                put_scaled(fr, sp, cx, y, k, min(1, p * 3), a)
            tb = vo.cue("p2", "breaks")
            al2, dy2 = inout(t, tb - 0.1)
            self.tally.draw(fr, al2, dy=dy2)
        return fr

    def _ivory(self, t):
        vo, fr = self.vo, self.ivory.copy()
        turn, s1, s2, close = vo["turn"][0], vo["s1"][0], vo["s2"][0], vo["close"][0]
        if t < s1 - 0.05:
            al, dy = inout(t, turn - 0.05, s1 - 0.35)
            self.why.draw(fr, al, dy=dy)
            p = ramp(t, turn + 0.2, turn + 0.65)
            q = smooth(ramp(t, s1 - 0.35, s1 - 0.05))
            if p > 0:
                put_scaled(fr, self.logo, 540, 900 + self.logo.height / 2, (0.7 + 0.3 * out_back(p)) * (1 - 0.1 * q),
                           min(1, p * 2) * (1 - q))
        if s1 - 0.3 <= t < s2 + 0.2:
            rise(fr, self.team, t, s1 - 0.1, s2 - 0.3, stagger=0.08)
            for i, (sp, pad, y, t0) in enumerate(self.cards):
                p = ramp(t, t0 - 0.15, t0 + 0.45)
                if p <= 0:
                    continue
                e = in_cubic(ramp(t, s2 - 0.35 + i * 0.06, s2 + 0.05 + i * 0.06))
                dx = (1 - out_cubic(p)) * 900 - e * 1100
                put(fr, sp, 70 - pad + dx, y - pad, min(1, p * 2) * (1 - e))
        if s2 - 0.2 <= t < close + 0.2:
            for L, t0 in self.ones:
                rise(fr, L, t, t0 - 0.15, close - 0.3, stagger=0.08)
        if t >= close - 0.05:
            p = ramp(t, close, close + 0.45)
            put_scaled(fr, self.end_logo, 540, 560 + self.end_logo.height / 2, 0.7 + 0.3 * out_back(p), min(1, p * 2))
            rise(fr, self.end, t, vo.cue("close", "start") - 0.1, stagger=0.1)
            al, dy = inout(t, vo.cue("close", "start") + 0.35)
            put(fr, self.url, 540 - self.url.width / 2, self.url_y + dy, al)
            rise(fr, self.sub, t, vo.cue("close", "start") + 0.6)
        return fr

    def frame(self, t):
        t0 = self.vo["turn"][0] - 0.2
        r = out_cubic(ramp(t, t0, t0 + 0.6)) * 1150
        if r <= 0:
            return self._plum(t)
        if r >= 1150:
            return self._ivory(t)
        fr, top = self._plum(t), self._ivory(t)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse([540 - r, 960 - r, 540 + r, 960 + r], fill=255)
        fr.paste(top, (0, 0), mask)
        return fr


# ====================================================================== one spot
class BrandOneSpot(Reel):
    """Everything in one spot -- pastel bento on lavender, a real receipt, the portal."""
    NAME = "brand-onespot"
    VOICE = [
        dict(key="hook", say="Everything your business needs, in one spot.", gap=0.35),
        dict(key="a", say="Pick a website, add a logo, add Meta ads.", gap=0.3, beat=1.8),
        dict(key="b", say="Bundle them, and the price drops. This one saves two hundred dollars.", gap=0.3),
        dict(key="c", say="Pay half to start, and the rest at handover.", gap=0.4, beat=1.7),
        dict(key="d", say="Then track your project, and message us, right from your portal.", gap=0.35),
        dict(key="e", say="Your logo files are yours to keep, and your ad account stays in your name.", gap=0.3,
             beat=2.6, after=1.3),
        dict(key="close", say="Everything in one spot. Launchboarding dot com."),
    ]
    LAV, INK, VIOLET, GREEN, MUTE = (238, 233, 255), (28, 20, 64), (124, 58, 237), (22, 140, 74), (110, 100, 140)
    TILES = [("Website", "web", (70, 620, 600, 300), (204, 245, 225)),
             ("Logo", "logo", (688, 620, 322, 300), (255, 224, 204)),
             ("Meta Ads", "ads", (70, 938, 322, 250), (208, 228, 255)),
             ("One checkout", "pay", (410, 938, 600, 250), (255, 243, 184)),
             ("Portal", "portal", (70, 1206, 600, 254), (221, 208, 255)),
             ("Support", "help", (688, 1206, 322, 254), (255, 214, 232))]

    def __init__(self, vo, chk, shots):
        self.vo = vo
        self.bg = grain(glow(solid(self.LAV), 900, 260, 420, (255, 255, 255), 120), 3)
        B = Style("BricolageGrotesque_800ExtraBold.ttf", 118, self.INK, track=-2)
        BA = B.merged(color=self.VIOLET)
        self.hook = Lines(["Everything,", "in {one spot.}"], 540, 300, B, accent=BA, lh=1.0, chk=chk, label="hook")

        self.tiles = []
        for name, kind, (x, y, w, h), fill in self.TILES:
            tile = rrect(w, h, 40, fill + (255,))
            tile.alpha_composite(icon(kind, 76, self.INK, self.VIOLET), (32, 30))
            stamp(tile, name, "BricolageGrotesque_800ExtraBold.ttf", 52, self.INK, 32, h - 40)
            chk.add("tile", x + 32, y + h - 90, x + w - 20, y + h - 28)
            self.tiles.append((shadowed(tile, 22, 12, (60, 40, 120, 36)), x, y, w, h))

        heads = [("a", ["Pick what", "{you need.}"]), ("b", ["Bundle it.", "{Save $200.}"]),
                 ("c", ["Half now.", "{Half at handover.}"]), ("d", ["Track it all", "in {your portal.}"])]
        self.heads = {k: Lines(l, 540, 300, B.merged(size=110), accent=BA.merged(size=110), lh=1.0, chk=chk,
                               label="head") for k, l in heads}

        # the receipt -- numbers straight from the catalog
        self.RX, self.RY, self.RW, self.RH = 110, 600, 860, 856
        RX, RY, RW = self.RX, self.RY, self.RW
        card = rrect(RW, self.RH, 40, (255, 255, 255, 255))
        d = ImageDraw.Draw(card)
        dashed(d, 50, RW - 50, 412, (200, 194, 220))
        dashed(d, 50, RW - 50, 608, (200, 194, 220))
        stamp(card, "Your cart", "DMSans_700Bold.ttf", 38, self.MUTE, 50, 84)
        self.receipt = shadowed(card, 34, 22, (60, 40, 120, 60))
        chk.add("receipt", RX + 50, RY + 50, RX + 330, RY + 92)
        D, BR = "DMSans_500Medium.ttf", "BricolageGrotesque_800ExtraBold.ttf"
        R = RX + RW - 50

        def row(left, right, base, color=self.INK, size=40):
            return (Label(left, D, size, color, RX + 50, base, chk=chk, label="row"),
                    Label(right, BR, size + 4, color, R, base, "right", chk=chk, label="price"))
        self.rows = [(row("Business Website", "$399", RY + 216), vo.cue("a", "website")),
                     (row("Brand Standard", "$149", RY + 292), vo.cue("a", "logo")),
                     (row("Ads Starter setup", "$349", RY + 368), vo.cue("a", "meta")),
                     (row("Subtotal", "$897", RY + 484, self.MUTE), vo.cue("b", "bundle")),
                     (row("Bundle savings", "−$200", RY + 560, self.GREEN), vo.cue("b", "price drops"))]
        tt = vo.cue("b", "saves")
        self.total = [(Label("One-time", "DMSans_700Bold.ttf", 42, self.INK, RX + 50, RY + 712, chk=chk, label="tot"), tt),
                      (Label("$697", BR, 118, self.VIOLET, R, RY + 724, "right", track=-2, chk=chk, label="tot"), tt),
                      (Label("+ $299/mo for Ads Starter", D, 34, self.MUTE, R, RY + 780, "right", chk=chk, label="tot"),
                       tt + 0.4)]
        self.balance = Label("50% deposit to start · balance at handover", D, 31, self.MUTE, RX + RW / 2, RY + 828,
                             "center", chk=chk, label="bal")
        st = Image.new("RGBA", (420, 110), (0, 0, 0, 0))
        ImageDraw.Draw(st).rounded_rectangle([3, 3, 416, 106], radius=18, outline=self.VIOLET, width=7)
        stamp(st, "50% TO START", BR, 50, self.VIOLET, 210, 74, "center", track=1)
        self.stamp = st
        chk.add("stamp", 610, 590, 990, 745)

        # the portal
        self.ptiles = []
        status = rrect(940, 250, 40, (204, 245, 225, 255))
        stamp(status, "Project status", "DMSans_700Bold.ttf", 38, self.INK, 36, 70)
        for i, s in enumerate(["Intake", "Design", "Build", "Launch"]):
            stamp(status, s, D, 30, self.INK if i < 2 else self.MUTE, [36, 330, 610, 904][i], 210,
                  "right" if i == 3 else "left")
        chip = pill("In design", "DMSans_700Bold.ttf", 30, (255, 255, 255), self.INK + (255,), 24, 12)
        status.alpha_composite(chip, (940 - 36 - chip.width, 34))
        msgs = rrect(600, 592, 40, (208, 228, 255, 255))
        stamp(msgs, "Messages", "DMSans_700Bold.ttf", 38, self.INK, 36, 70)
        bar = rrect(536, 84, 42, (255, 255, 255, 255))
        stamp(bar, "Write a message…", D, 30, self.MUTE, 32, 54)
        ImageDraw.Draw(bar).ellipse([536 - 70, 12, 536 - 12, 72], fill=self.VIOLET)
        ImageDraw.Draw(bar).polygon([(536 - 52, 30), (536 - 52, 54), (536 - 28, 42)], fill=(255, 255, 255))
        msgs.alpha_composite(bar, (32, 592 - 84 - 32))
        files = rrect(322, 592, 40, (255, 224, 204, 255))
        stamp(files, "Files", "DMSans_700Bold.ttf", 38, self.INK, 30, 70)
        for spr, x, y in ((status, 70, 600), (msgs, 70, 868), (files, 688, 868)):
            self.ptiles.append((shadowed(spr, 22, 12, (60, 40, 120, 36)), x, y))
        chk.add("ptile", 106, 630, 1000, 830)
        self.bubbles = []
        for text, mine, y, t0 in [("Can we try a darker blue?", True, 980, vo.cue("d", "message")),
                                  ("Done! New version is up.", False, 1150, vo.cue("d", "portal") + 0.2)]:
            lines = wrap(text, D, 34, 360)
            b = rrect(420, 56 + 44 * len(lines), 30, (self.VIOLET if mine else (255, 255, 255)) + (255,))
            for j, ln in enumerate(lines):
                stamp(b, ln, D, 34, (255, 255, 255) if mine else self.INK, 28, 62 + j * 44)
            x = 70 + 600 - 30 - b.width if mine else 100
            chk.add("bubble", x, y, x + b.width, y + b.height)
            self.bubbles.append((b, x, y, t0))
        self.fchips = []
        for j, name in enumerate(["logo.svg", "brand-guide.pdf", "favicon.png"]):
            c = rrect(274, 70, 20, (255, 255, 255, 255))
            stamp(c, name, D, 27, self.INK, 22, 46)
            chk.add("file", 712, 980 + j * 90, 986, 1050 + j * 90)
            self.fchips.append((c, 712, 980 + j * 90, vo.cue("d", "track") + 0.3 + j * 0.25))

        # ownership
        BO, BOA = B.merged(size=104), BA.merged(size=104)
        self.own = [(Lines(["Your logo files:"], 540, 470, BO, chk=chk, label="own"), vo.cue("e", "logo files") - 0.2),
                    (Lines(["{yours to keep.}"], 540, 600, BOA, accent=BOA, chk=chk, label="own"), vo.cue("e", "yours")),
                    (Lines(["Your ad account:"], 540, 860, BO, chk=chk, label="own"), vo.cue("e", "ad account") - 0.2),
                    (Lines(["{in your name.}"], 540, 990, BOA, accent=BOA, chk=chk, label="own"), vo.cue("e", "your name"))]

        # close
        self.end = Lines(["Everything", "in {one spot.}"], 540, 480, B.merged(size=130), accent=BA.merged(size=130),
                         lh=1.0, chk=chk, label="end")
        self.url = pill("launchboarding.com", BR, 48, (255, 255, 255), self.VIOLET + (255,), 50, 28)
        self.url_y = self.end.bottom + 80
        chk.add("url", 540 - self.url.width / 2, self.url_y, 540 + self.url.width / 2, self.url_y + self.url.height)
        self.sub = Lines(["Websites · Branding · Meta Ads"], 540, self.url_y + self.url.height + 50,
                         Style(D, 36, self.MUTE), chk=chk, label="sub")
        self.minis = []
        for j, (name, kind, _, fill) in enumerate(self.TILES):
            m = rrect(120, 120, 30, fill + (255,))
            m.alpha_composite(icon(kind, 64, self.INK, self.VIOLET), (28, 28))
            self.minis.append(m)
        self.mini_y = self.sub.bottom + 80

    def covers(self):
        return [(self.vo.cue("c", "half") + 0.9, "cover")]

    def frame(self, t):
        vo, fr = self.vo, self.bg.copy()
        a, b, c, d, e, close = (vo[k][0] for k in ("a", "b", "c", "d", "e", "close"))

        # hook: headline + bento
        if t < a + 0.3:
            pop(fr, self.hook, t, 0.1, a - 0.35, stagger=0.09)
            for i, ((sp, pad), x, y, w, h) in enumerate(self.tiles):
                p = ramp(t, 0.45 + i * 0.09, 0.85 + i * 0.09)
                q = smooth(ramp(t, a - 0.4 + i * 0.03, a - 0.1 + i * 0.03))
                if p > 0 and q < 1:
                    k = (0.8 + 0.2 * out_back(p)) * (1 - 0.3 * q)
                    put_scaled(fr, sp, x + w / 2, y + h / 2, k, min(1, p * 2) * (1 - q))

        # headlines per beat
        for key, t_in, t_out in (("a", a - 0.1, b - 0.3), ("b", b - 0.05, c - 0.3), ("c", c - 0.05, d - 0.3),
                                 ("d", d - 0.1, e - 0.3)):
            if t_in - 0.1 <= t < t_out + 0.4:
                rise(fr, self.heads[key], t, t_in, t_out, stagger=0.07)

        # receipt
        if a - 0.3 <= t < d + 0.2:
            up = out_cubic(ramp(t, a - 0.3, a + 0.35))
            dn = in_cubic(ramp(t, d - 0.35, d + 0.1))
            oy = (1 - up) * 1300 + dn * 1300
            sp, pad = self.receipt
            put(fr, sp, self.RX - pad, self.RY - pad + oy)
            for (left, right), t0 in self.rows:
                al, dy = inout(t, t0 - 0.1, din=0.35, dist=22)
                left.draw(fr, al, dy=dy + oy)
                right.draw(fr, al, dy=dy + oy)
            for L, t0 in self.total:
                p = ramp(t, t0 - 0.1, t0 + 0.3)
                if p > 0:
                    L.draw(fr, min(1, p * 2), dy=(1 - out_back(p)) * 30 + oy)
            al, dy = inout(t, vo.cue("c", "rest") - 0.1, dist=20)
            self.balance.draw(fr, al, dy=dy + oy)
            p = ramp(t, vo.cue("c", "half") - 0.1, vo.cue("c", "half") + 0.15)
            if p > 0:
                put_scaled(fr, self.stamp, 800, 668 + oy, 0.85 + 0.7 * (1 - out_cubic(p)), min(1, p * 3), 9)

        # portal
        if d - 0.3 <= t < e + 0.2:
            q = smooth(ramp(t, e - 0.35, e - 0.05))
            for i, ((sp, pad), x, y) in enumerate(self.ptiles):
                p = out_cubic(ramp(t, d - 0.2 + i * 0.1, d + 0.4 + i * 0.1))
                put(fr, sp, x - pad, y - pad + (1 - p) * 1100 + q * 60, p * (1 - q))
            # progress bar in the status tile
            g = out_cubic(ramp(t, d + 0.4, d + 1.8))
            if g > 0:
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                od = ImageDraw.Draw(ov)
                od.rounded_rectangle([106, 720, 974, 744], radius=12, fill=self.INK + (int(30 * (1 - q)),))
                od.rounded_rectangle([106, 720, 106 + 868 * 0.42 * g, 744], radius=12,
                                     fill=self.VIOLET + (int(255 * (1 - q)),))
                fr.alpha_composite(ov)
            for bspr, x, y, t0 in self.bubbles:
                p = ramp(t, t0 - 0.1, t0 + 0.3)
                if p > 0:
                    put_scaled(fr, bspr, x + bspr.width / 2, y + bspr.height / 2 + q * 60, 0.8 + 0.2 * out_back(p),
                               min(1, p * 2) * (1 - q))
            for cspr, x, y, t0 in self.fchips:
                al, dy = inout(t, t0, dist=24)
                put(fr, cspr, x, y + dy + q * 60, al * (1 - q))

        # ownership
        if e - 0.3 <= t < close + 0.2:
            for L, t0 in self.own:
                rise(fr, L, t, t0 - 0.1, close - 0.3, stagger=0.07)

        # close
        if t >= close - 0.05:
            pop(fr, self.end, t, close, stagger=0.09)
            lt = vo.cue("close", "launch")
            al, dy = inout(t, lt - 0.1)
            put(fr, self.url, 540 - self.url.width / 2, self.url_y + dy, al)
            rise(fr, self.sub, t, lt + 0.3)
            x0 = 540 - (6 * 120 + 5 * 22) / 2
            for j, m in enumerate(self.minis):
                p = ramp(t, close + 0.5 + j * 0.08, close + 0.9 + j * 0.08)
                if p > 0:
                    put_scaled(fr, m, x0 + j * 142 + 60, self.mini_y + 60, 0.6 + 0.4 * out_back(p), min(1, p * 2))
        return fr


# ====================================================================== how
class BrandHow(Reel):
    """How it works -- charcoal and lime, giant step numbers, a live mock per step."""
    NAME = "brand-how"
    VOICE = [
        dict(key="hook", say="Here's how launching with us works.", gap=0.2),
        dict(key="hook2", say="Four steps.", gap=0.4),
        dict(key="s1", say="Step one. Fill out the intake. It takes about ten minutes.", gap=0.45),
        dict(key="s2", say="Step two. Pick your package, and check out.", gap=0.45, beat=1.8),
        dict(key="s3", say="Step three. We design and build it, and you track every step in your portal.", gap=0.45),
        dict(key="s4", say="Step four. You review it, and we launch. Business sites typically take three to five "
                           "business days.", gap=0.4),
        dict(key="close", say="Ready to build? Launchboarding dot com."),
    ]
    CHAR, LIME, WHITE, GREY, CARD, LINE = (15, 17, 16), (198, 255, 61), (240, 242, 236), (138, 146, 136), \
        (28, 31, 29), (58, 64, 60)
    G7, G5, M4, M7 = "SpaceGrotesk_700Bold.ttf", "SpaceGrotesk_500Medium.ttf", "SpaceMono_400Regular.ttf", \
        "SpaceMono_700Bold.ttf"
    CX, CY, CW, CH = 70, 990, 940, 450

    def __init__(self, vo, chk, shots):
        self.vo = vo
        bg = solid(self.CHAR)
        d = ImageDraw.Draw(bg)
        for x in range(0, W, 36):          # dot grid
            for y in range(0, H, 36):
                d.point((x, y), fill=(40, 44, 41))
        self.bg = grain(bg, 3)
        G = Style(self.G7, 190, self.WHITE, track=-4)
        GL = G.merged(color=self.LIME)
        self.mono = mono_lines(["// how it works"], 540, 300, Style(self.M4, 40, self.LIME), align="center", chk=chk,
                               label="mono")
        self.hook = Lines(["How", "{launching}", "works."], 540, 400, G, accent=GL, lh=0.96, max_w=940, chk=chk,
                          label="hook")
        self.steps = [vo["s1"][0], vo["s2"][0], vo["s3"][0], vo["s4"][0]]
        self.seg_labels = [Label(f"0{i + 1}", self.M7, 34, self.GREY, 70 + i * 238 + 113, 1110, "center", chk=chk,
                                 label="seg") for i in range(4)]
        self.big_bar_y = 1140

        # per-step furniture
        self.tags = [Label(f"STEP 0{i + 1} / 04", self.M7, 30, self.LIME, 70, 332, chk=chk, label="tag")
                     for i in range(4)]
        self.nums = []
        for i in range(4):
            spr = text_sprite(f"0{i + 1}", self.G7, 330, self.LIME, -8)[0]
            bb = spr.getbbox()
            self.nums.append((spr, bb))
        self.badges = []
        for text in ["~10 MIN", "1 CART", "LIVE STATUS", "3–5 DAYS"]:
            p = pill(text, self.M7, 38, self.WHITE, self.CARD + (255,), 30, 20, border=self.LIME + (255,), bw=3)
            self.badges.append(p)
            chk.add("badge", 1010 - p.width, 520, 1010, 520 + p.height)
        T = Style(self.G7, 92, self.WHITE, track=-2)
        TL = T.merged(color=self.LIME)
        self.titles = [Lines(l, 70, 720, T, accent=TL, align="left", lh=1.0, max_w=940, chk=chk, label="title")
                       for l in (["Fill out", "the {intake.}"], ["Pick a package.", "{Check out.}"],
                                 ["We build.", "{You track it.}"], ["You review.", "{We launch.}"])]
        chk.add("card", self.CX + 30, self.CY + 30, self.CX + self.CW - 30, self.CY + self.CH - 20)
        self.card = rrect(self.CW, self.CH, 36, self.CARD + (255,), self.LINE + (255,), 2)

        # step 1: intake form
        self.fields = [("BUSINESS NAME", "Sunrise Bakery"), ("WHAT YOU SELL", "Fresh bread & cakes"),
                       ("COLOURS YOU LIKE", "Warm yellow & cream")]
        self.field_t = vo.cue("s1", "intake")
        # step 2: packages
        self.pk = []
        for j, (name, price, extra) in enumerate([("Business\nWebsite", "$399", ""), ("Brand\nStandard", "$149", ""),
                                                   ("Ads\nStarter", "$349", "+$299/mo")]):
            c = rrect(282, 250, 26, (36, 40, 37, 255), self.LINE + (255,), 2)
            for k, ln in enumerate(name.split("\n")):
                stamp(c, ln, self.G7, 34, self.WHITE, 24, 58 + k * 40)
            stamp(c, price, self.G7, 58, self.LIME, 24, 190)
            if extra:
                stamp(c, extra, self.M4, 24, self.GREY, 24, 228)
            self.pk.append(c)
        self.pk_t = vo.cue("s2", "package")
        self.btn = rrect(884, 84, 42, self.LIME + (255,))
        stamp(self.btn, "Check out  →", self.G7, 38, self.CHAR, 442, 56, "center")
        # step 3: timeline
        self.stages = ["Intake received", "Design", "Build", "Review", "Launch"]
        # step 4: launch
        self.urlbar = rrect(860, 76, 38, (40, 44, 41, 255))
        d = ImageDraw.Draw(self.urlbar)
        d.rounded_rectangle([30, 26, 50, 50], radius=4, outline=self.GREY, width=3)
        d.arc([34, 14, 46, 34], 180, 360, fill=self.GREY, width=3)
        stamp(self.urlbar, "yourbusiness.com", self.M4, 30, self.WHITE, 70, 49)
        live = rrect(330, 120, 60, self.LIME + (255,))
        ImageDraw.Draw(live).ellipse([44, 44, 76, 76], fill=self.CHAR)
        stamp(live, "LIVE", self.G7, 72, self.CHAR, 196, 86, "center", track=2)
        self.live = live
        self.days = Label("typically 3–5 business days", self.M4, 30, self.GREY, 540, self.CY + 410, "center", chk=chk,
                          label="days")

        # close
        self.end = Lines(["Ready to", "{build?}"], 540, 560, G.merged(size=200), accent=GL.merged(size=200), lh=0.96,
                         chk=chk, label="end")
        self.url = pill("launchboarding.com", self.G7, 50, self.CHAR, self.LIME + (255,), 52, 28)
        self.url_y = self.end.bottom + 90
        chk.add("url", 540 - self.url.width / 2, self.url_y, 540 + self.url.width / 2, self.url_y + self.url.height)
        self.sub = Lines(["websites · branding · meta ads"], 540, self.url_y + self.url.height + 50,
                         Style(self.M4, 32, self.GREY), chk=chk, label="sub")

    def covers(self):
        return [(self.vo.cue("s2", "check out") + 0.7, "cover")]

    # ------------------------------------------------------------------ helpers
    def _bar(self, fr, t, y, h, fade=1.0):
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        ends = self.steps[1:] + [self.vo["close"][0]]
        for i in range(4):
            x = 70 + i * 238
            d.rounded_rectangle([x, y, x + 226, y + h], radius=h / 2, fill=(52, 58, 54, int(255 * fade)))
            f = ramp(t, self.steps[i] - 0.1, ends[i] - 0.3)
            if f > 0:
                d.rounded_rectangle([x, y, x + max(h, 226 * f), y + h], radius=h / 2, fill=self.LIME + (int(255 * fade),))
        fr.alpha_composite(ov)

    def _content(self, i, t):
        """The mock inside the card for step i, drawn on a card-sized layer."""
        vo = self.vo
        L = self.card.copy()
        d = ImageDraw.Draw(L)
        if i == 0:
            for j, (lab, val) in enumerate(self.fields):
                y = 40 + j * 122
                stamp(L, lab, self.M4, 24, self.GREY, 40, y + 22)
                d.rounded_rectangle([40, y + 36, self.CW - 40, y + 98], radius=14, outline=self.LINE, width=2)
                k = self.vo.pace
                n = int(max(0.0, t - (self.field_t + (0.2 + j * 0.9) / k)) * 22 * k)
                if n > 0:
                    w = stamp(L, val[:n], self.G5, 32, self.WHITE, 62, y + 78)
                    if n < len(val) and int(t * 3) % 2 == 0:
                        d.rectangle([62 + w + 4, y + 52, 62 + w + 8, y + 84], fill=self.LIME)
            done = sum(1 for j in range(3) if t > self.field_t + (0.2 + j * 0.9) / self.vo.pace)
            stamp(L, f"{done * 4} / 12 answered",
                  self.M4, 24, self.GREY, self.CW - 40, 426, "right")
        elif i == 1:
            for j, c in enumerate(self.pk):
                x = 28 + j * 301
                L.alpha_composite(c, (x, 34))
                p = ramp(t, self.pk_t + j * 0.35, self.pk_t + j * 0.35 + 0.25)
                if p > 0:
                    d.rounded_rectangle([x, 34, x + 281, 283], radius=26, outline=self.LIME, width=4)
                    r = 20 * out_back(p)
                    cx, cy = x + 281 - 34, 34 + 34
                    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=self.LIME)
                    if p > 0.6:
                        d.line([(cx - 8, cy + 1), (cx - 2, cy + 7), (cx + 9, cy - 6)], fill=self.CHAR, width=4)
            ct = vo.cue("s2", "check out")
            press = 1 - 0.05 * math.sin(math.pi * ramp(t, ct, ct + 0.3))
            al = ramp(t, self.pk_t + 0.6, self.pk_t + 1.0)
            if al > 0:
                b = self.btn.resize((round(884 * press), round(84 * press)))
                put(L, b, 470 - b.width / 2, 344 - b.height / 2 + 4, al)
        elif i == 2:
            cur = 2 if t > vo.cue("s3", "build") else 1
            for j, s in enumerate(self.stages):
                y = 62 + j * 78
                cx = 64
                if j < len(self.stages) - 1:
                    d.line([cx, y + 18, cx, y + 60], fill=self.LIME if j < cur else self.LINE, width=3)
                if j < cur:
                    d.ellipse([cx - 16, y - 16, cx + 16, y + 16], fill=self.LIME)
                    d.line([(cx - 7, y + 1), (cx - 2, y + 6), (cx + 8, y - 5)], fill=self.CHAR, width=4)
                elif j == cur:
                    pr = 16 + 6 * (0.5 + 0.5 * math.sin(t * 6))
                    d.ellipse([cx - pr, y - pr, cx + pr, y + pr], outline=self.LIME, width=3)
                    d.ellipse([cx - 9, y - 9, cx + 9, y + 9], fill=self.LIME)
                else:
                    d.ellipse([cx - 14, y - 14, cx + 14, y + 14], outline=self.LINE, width=3)
                stamp(L, s, self.G5, 36, self.WHITE if j <= cur else self.GREY, 110, y + 13)
                if j == cur:
                    stamp(L, "in progress", self.M4, 26, self.LIME, self.CW - 40, y + 10, "right")
        else:
            L.alpha_composite(self.urlbar, (40, 36))
            lt = vo.cue("s4", "launch")
            p = ramp(t, lt - 0.1, lt + 0.15)
            if p > 0:
                put_scaled(L, self.live, self.CW / 2, 236, 1 + 0.7 * (1 - out_cubic(p)), min(1, p * 3))
        return L

    def frame(self, t):
        vo, fr = self.vo, self.bg.copy()
        h2, s1, close = vo["hook2"][0], self.steps[0], vo["close"][0]

        # hook
        type_on(fr, self.mono, t, 0.05, s1 - 0.4, cps=24, cursor=self.LIME + (255,))
        rise(fr, self.hook, t, 0.2, s1 - 0.4, stagger=0.12, dur=0.55)
        if h2 - 0.2 <= t < s1 + 0.6:
            m = smooth(ramp(t, s1 - 0.45, s1 + 0.15))         # big bar -> thin bar at the top
            y, hgt = lerp(self.big_bar_y, 262, m), lerp(26, 8, m)
            ap = out_cubic(ramp(t, h2 - 0.15, h2 + 0.35))
            self._bar(fr, t, y + (1 - ap) * 60, hgt, ap)
            for i, Lb in enumerate(self.seg_labels):
                al = ramp(t, h2 + i * 0.12, h2 + i * 0.12 + 0.25) * (1 - m)
                Lb.draw(fr, al, dy=(y - self.big_bar_y))
        elif s1 + 0.6 <= t:
            self._bar(fr, t, 262, 8, 1 - smooth(ramp(t, close + 0.6, close + 1.0)))

        # steps
        if s1 - 0.4 <= t < close + 0.3:
            ends = self.steps[1:] + [close]
            pos = sum(smooth(ramp(t, s - 0.3, s + 0.3)) for s in self.steps[1:])
            q = smooth(ramp(t, close - 0.35, close))
            enter = out_cubic(ramp(t, s1 - 0.35, s1 + 0.3))
            # giant number carousel, clipped to its band
            band = Image.new("RGBA", (W, 380), (0, 0, 0, 0))
            for i, (spr, bb) in enumerate(self.nums):
                rel = i - pos
                if abs(rel) > 1.2:
                    continue
                top = 20 + rel * 380 + (1 - enter) * 380
                put(band, spr, 70 - bb[0], top - bb[1], clamp(1 - abs(rel) * 1.1) * (1 - q))
            put(fr, band, 0, 330)
            for i in range(4):
                t_in, t_out = self.steps[i], ends[i] - 0.3
                al, dy = inout(t, t_in - 0.2, t_out, din=0.3)
                self.tags[i].draw(fr, al * (1 - q), dy=dy * 0.4)
                bp = ramp(t, t_in + 0.1, t_in + 0.4)
                if bp > 0 and t < t_out + 0.3:
                    qq = smooth(ramp(t, t_out, t_out + 0.3))
                    bd = self.badges[i]
                    put_scaled(fr, bd, 1010 - bd.width / 2, 520 + bd.height / 2, 0.8 + 0.2 * out_back(bp),
                               min(1, bp * 2) * (1 - qq))
                rise(fr, self.titles[i], t, t_in + 0.05, t_out, stagger=0.07)
            # the mock card
            cy = self.CY + (1 - enter) * 900 + q * 900
            cur = sum(1 for s in self.steps[1:] if t >= s - 0.25)
            swap = min(1.0, min(abs(t - (s - 0.25)) for s in self.steps[1:]) / 0.2)
            layer = self._content(cur, t)
            put(fr, layer, self.CX, cy, max(0.0, swap) if t > s1 else 1.0)
            if cur == 3:
                al, dy = inout(t, vo.cue("s4", "typically") - 0.1, dist=20)
                self.days.draw(fr, al * (1 - q), dy=dy + cy - self.CY)

        # close
        if t >= close - 0.05:
            slam(fr, self.end, t, close, times=[close, close + 0.15, vo.cue("close", "build") - 0.05], dur=0.22)
            lt = vo.cue("close", "launch")
            al, dy = inout(t, lt - 0.1)
            put(fr, self.url, 540 - self.url.width / 2, self.url_y + dy, al)
            rise(fr, self.sub, t, lt + 0.3)
        return fr


REELS = {r.NAME: r for r in (BrandWhy, BrandOneSpot, BrandHow)}
