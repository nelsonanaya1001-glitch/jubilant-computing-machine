"""Brand explainer reels for Launchboarding — kinetic type, 1080x1920 @ 30fps.

Three reels, built only from what launchboarding.com itself says (homepage,
pricing page, FAQs) and what the cart actually computes:

  why      the reason the company exists: a launch shouldn't need five vendors
  onespot  website, brand and ads in one order, tracked in one client portal
  how      the four steps from intake form to launch

Shares brand, easing, encoding and the Instagram safe-zone rule with
render.py; every text box is asserted inside the safe band before a frame is
drawn.

    python3 scripts/reels/brand.py why out/why.mp4 out/why-cover.png
"""
import math
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from render import (
    FPS, GREY, H, INK, VIOLET, W, Checker, background, clamp, end_layer, font,
    in_cubic, out_cubic, ramp, smooth, tracked_w, with_alpha,
)

AMBER, EMERALD, ROSE = (217, 119, 6), (5, 150, 105), (251, 113, 133)
NIGHT = (9, 9, 16)
LILAC = (167, 139, 250)            # violet-400: the site's accent on dark
LOGO_VIOLET = (139, 92, 246)       # violet-500: the logo mark
SOFT_VIOLET = (243, 240, 255)
DISPLAY = "InterDisplay-ExtraBold.otf"


# ------------------------------------------------------------------ drawing
def put(frame, spr, x, y, alpha=1.0):
    """Composite a sprite at any position, clipped to the frame."""
    if alpha <= 0.003:
        return
    x, y = int(round(x)), int(round(y))
    sw, sh = spr.size
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + sw), min(H, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    if (x0, y0, x1, y1) != (x, y, x + sw, y + sh):
        spr = spr.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    frame.alpha_composite(with_alpha(spr, alpha) if alpha < 0.999 else spr, (x0, y0))


def put_scaled(frame, spr, cx, cy, k, alpha=1.0):
    """Composite a sprite scaled by k about its centre."""
    if k <= 0.01:
        return
    if abs(k - 1) > 0.004:
        spr = spr.resize((max(1, round(spr.width * k)), max(1, round(spr.height * k))), Image.BILINEAR)
    put(frame, spr, cx - spr.width / 2, cy - spr.height / 2, alpha)


_sprites = {}


def word_sprite(word, fname, size, color, track):
    key = (word, fname, size, color, track)
    if key not in _sprites:
        f = font(fname, size)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        width = tracked_w(d, word, f, track)
        im = Image.new("RGBA", (int(width) + 8, int(size * 1.34)), (0, 0, 0, 0))
        di = ImageDraw.Draw(im)
        x = 2
        for c in word:
            di.text((x, 0), c, font=f, fill=color)
            x += di.textlength(c, font=f) + track
        _sprites[key] = (im, width)
    return _sprites[key]


def tokens(line):
    """Split a line into (word, accented) pairs; text in {braces} is accented."""
    out, accent = [], False
    for part in re.split(r"([{}])", line):
        if part == "{":
            accent = True
        elif part == "}":
            accent = False
        else:
            out.extend((w, accent) for w in part.split())
    return out


class Block:
    """Centred multi-line headline, laid out once and revealed word by word."""

    def __init__(self, lines, y, size=84, color=INK, accent=VIOLET, fname=DISPLAY,
                 max_w=900, track=-1.5, lh=1.13, min_size=40, chk=None, label="text"):
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        toks = [tokens(line) for line in lines]
        while True:
            f = font(fname, size)
            space = d.textlength(" ", font=f)
            widths = [sum(tracked_w(d, w, f, track) for w, _ in t) + space * (len(t) - 1) for t in toks]
            if max(widths) <= max_w or size <= min_size:
                break
            size -= 2
        self.words, yy, i = [], y, 0
        for t, lw in zip(toks, widths):
            x = W / 2 - lw / 2
            for w, acc in t:
                spr, ww = word_sprite(w, fname, size, accent if acc else color, track)
                self.words.append((spr, x, yy, i))
                i += 1
                x += ww + space
            if chk:
                chk.add(label, W / 2 - lw / 2, yy, W / 2 + lw / 2, yy + size * 1.1)
            yy += round(size * lh)
        self.size, self.top = size, y
        self.bottom = yy - round(size * lh) + round(size * 1.1)


def show(frame, block, t, t_in, t_out=None, stagger=0.055, dur=0.5, rise=48, out_dur=0.32):
    out = smooth(ramp(t, t_out, t_out + out_dur)) if t_out is not None else 0.0
    if out >= 1 or t < t_in:
        return
    for spr, x, y, i in block.words:
        p = out_cubic(ramp(t, t_in + i * stagger, t_in + i * stagger + dur))
        if p > 0:
            put(frame, spr, x, y + rise * (1 - p) - 36 * out, p * (1 - out))


def reveal(t, t_in, t_out=None, dur=0.5, out_dur=0.32):
    """(alpha, y-offset) for a whole element entering and leaving."""
    p = out_cubic(ramp(t, t_in, t_in + dur))
    q = smooth(ramp(t, t_out, t_out + out_dur)) if t_out is not None else 0.0
    return p * (1 - q), 44 * (1 - p) - 36 * q


def panel(w, h, fill=(255, 255, 255, 255), radius=38, border=(233, 230, 245, 255),
          shadow=(40, 30, 70, 44)):
    """A card with a soft shadow. Returns (image, pad): content starts at pad."""
    pad = 60
    img = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad + 12, pad + 24, pad + w - 12, pad + h + 10],
                                             radius=radius, fill=shadow)
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
    ImageDraw.Draw(img).rounded_rectangle([pad, pad, pad + w - 1, pad + h - 1], radius=radius,
                                          fill=fill, outline=border, width=2 if border else 0)
    return img, pad


def pill(text, size, fg, bg, fname="Inter-SemiBold.otf", pad_x=34, pad_y=18, border=None, dot=None):
    f = font(fname, size)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = d.textlength(text, font=f)
    dot_w = size * 0.42 + 16 if dot else 0
    w, h = int(tw + dot_w + pad_x * 2), int(size * 1.2 + pad_y * 2)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    di = ImageDraw.Draw(im)
    di.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=bg, outline=border,
                         width=2 if border else 0)
    x = pad_x
    if dot:
        r = size * 0.21
        di.ellipse([x, h / 2 - r, x + 2 * r, h / 2 + r], fill=dot)
        x += dot_w
    di.text((x, h / 2), text, font=f, fill=fg, anchor="lm")
    return im


def icon(kind, color, s=100):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=28, fill=color + (30,))
    c, m = color + (255,), s / 2
    if kind == "ads":        # a target: reach the right people
        for r in (30, 18):
            d.ellipse([m - r, m - r, m + r, m + r], outline=c, width=5)
        d.ellipse([m - 6, m - 6, m + 6, m + 6], fill=c)
    elif kind == "brand":    # a diamond: the mark
        d.polygon([(m, m - 30), (m + 25, m), (m, m + 30), (m - 25, m)], outline=c, width=5)
        d.polygon([(m, m - 13), (m + 11, m), (m, m + 13), (m - 11, m)], fill=c)
    elif kind == "web":      # a browser window
        d.rounded_rectangle([m - 31, m - 25, m + 31, m + 25], radius=8, outline=c, width=5)
        d.line([m - 31, m - 10, m + 31, m - 10], fill=c, width=5)
        for k in range(3):
            d.ellipse([m - 23 + k * 10, m - 21, m - 17 + k * 10, m - 15], fill=c)
    elif kind == "file":
        d.polygon([(m - 18, m - 26), (m + 8, m - 26), (m + 20, m - 14), (m + 20, m + 26), (m - 18, m + 26)],
                  outline=c, width=4)
        d.line([(m + 8, m - 26), (m + 8, m - 14), (m + 20, m - 14)], fill=c, width=4)
    return im


def logo(mark=110, word_size=84, dark=False):
    """The site's lockup: violet square turned 12 degrees, launch + boarding."""
    m = Image.new("RGBA", (mark * 2, mark * 2), (0, 0, 0, 0))
    o = mark / 2
    ImageDraw.Draw(m).rounded_rectangle([o, o, o + mark, o + mark], radius=round(mark * 0.27), fill=LOGO_VIOLET)
    m = m.rotate(-12, resample=Image.BICUBIC).crop((round(o * 0.62), round(o * 0.62),
                                                     round(2 * mark - o * 0.62), round(2 * mark - o * 0.62)))
    f = font("Inter-Bold.otf", word_size)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    a, b = d.textlength("launch", font=f), d.textlength("boarding", font=f)
    gap = round(mark * 0.28)
    w, h = int(m.width + gap + a + b + 6), max(m.height, int(word_size * 1.3))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.alpha_composite(m, (0, (h - m.height) // 2))
    di = ImageDraw.Draw(im)
    x, cy = m.width + gap, h / 2 + word_size * 0.02
    di.text((x, cy), "launch", font=f, fill=(255, 255, 255) if dark else INK, anchor="lm")
    di.text((x + a, cy), "boarding", font=f, fill=LILAC if dark else VIOLET, anchor="lm")
    return im


def night():
    bg = Image.new("RGBA", (W, H), NIGHT + (255,))
    for c, r, col, a in (((540, 640), 560, (124, 58, 237), 60), ((180, 1500), 420, (192, 38, 211), 34),
                         ((960, 300), 360, (219, 39, 119), 24)):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=col + (a,))
        bg.alpha_composite(layer.filter(ImageFilter.GaussianBlur(r * 0.6)))
    return bg


def eyebrow(text, color=VIOLET, size=24, track=8):
    f = font("Inter-Bold.otf", size)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    w = tracked_w(d, text, f, track)
    im = Image.new("RGBA", (int(w) + 6, int(size * 1.4)), (0, 0, 0, 0))
    di, x = ImageDraw.Draw(im), 2
    for c in text:
        di.text((x, 0), c, font=f, fill=color)
        x += di.textlength(c, font=f) + track
    return im


def end_card(chk, lines, sub):
    return end_layer({"end": lines, "end_sub": sub}, chk)


def show_end(frame, layer, t, t_in):
    e = smooth(ramp(t, t_in, t_in + 0.6))
    if e > 0:
        put(frame, layer, 0, round(36 * (1 - e)), e)


# ------------------------------------------------------------------ reel: why
class Why:
    """Why Launchboarding exists. Dark, cluttered problem -> one bright place."""
    DUR, COVER = 21.0, 11.4

    CHIPS = [("A web designer", (356, 606), -4, (244, 114, 182)),
             ("A logo designer", (704, 738), 5, (251, 191, 36)),
             ("An ads agency", (350, 870), 3, (52, 211, 153)),
             ("A payment setup", (676, 1002), -5, (56, 189, 248)),
             ("Tech support", (420, 1130), -2, LILAC)]
    MEET = (540, 760)

    def __init__(self, chk):
        self.dark, self.light = night(), background()
        self.hook = Block(["Starting a business", "is {hard enough.}"], 650, size=100,
                          color=(255, 255, 255), accent=LILAC, chk=chk, label="hook")
        self.juggle = Block(["Then you're juggling", "{all of this.}"], 292, size=78,
                            color=(255, 255, 255), accent=LILAC, chk=chk, label="juggle")
        self.chips = []
        for text, (cx, cy), rot, dot in self.CHIPS:
            p = pill(text, 50, (255, 255, 255), (26, 26, 40, 255), border=(64, 64, 88, 255), dot=dot,
                     pad_x=40, pad_y=24)
            p = p.rotate(rot, resample=Image.BICUBIC, expand=True)
            chk.add("chip", cx - p.width / 2, cy - p.height / 2, cx + p.width / 2, cy + p.height / 2)
            self.chips.append((p, cx, cy))
        self.cost = Block(["Five vendors. Five invoices.", "{Zero coordination.}"], 1262, size=58,
                          color=(255, 255, 255), accent=ROSE, chk=chk, label="cost")

        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.dist = np.hypot(xx - self.MEET[0], yy - self.MEET[1])
        self.logo = logo()
        lx = (W - self.logo.width) / 2
        chk.add("logo", lx, self.MEET[1] - self.logo.height / 2, lx + self.logo.width,
                self.MEET[1] + self.logo.height / 2)
        self.spot = Block(["So we put it all", "{in one spot.}"], 880, size=92, chk=chk, label="spot")

        self.team = Block(["One team.", "{One launch.}"], 286, size=86, chk=chk, label="team")
        rows = [("ads", EMERALD, "Meta Ads", "Brings the right people in"),
                ("brand", AMBER, "Brand & Identity", "Makes them trust what they find"),
                ("web", VIOLET, "Website", "Turns them into customers")]
        self.pillars = []
        for i, (kind, col, title, sub) in enumerate(rows):
            card, pad = panel(880, 200)
            d = ImageDraw.Draw(card)
            card.alpha_composite(icon(kind, col, 112), (pad + 40, pad + 44))
            d.text((pad + 184, pad + 54), title, font=font("Inter-Bold.otf", 50), fill=INK)
            d.text((pad + 184, pad + 122), sub, font=font("Inter-Regular.otf", 35), fill=GREY)
            y = 528 + i * 224
            chk.add("pillar", 100, y, 980, y + 200)
            self.pillars.append((card, 100 - pad, y - pad))
        self.compound = Block(["Any one alone leaks.", "{All three together compound.}"], 1232, size=58,
                              chk=chk, label="compound")
        self.end = end_card(chk, ["Start easier.", "Grow faster."], "Websites · Branding · Meta Ads")

    def frame(self, t):
        r = 1440 * smooth(ramp(t, 8.95, 9.85))
        if r <= 0:
            frame = self.dark.copy()
        elif r >= 1440:
            frame = self.light.copy()
        else:
            mask = Image.fromarray((np.clip((r - self.dist) / 90, 0, 1) * 255).astype(np.uint8), "L")
            frame = Image.composite(self.light, self.dark, mask)

        show(frame, self.hook, t, 0.15, 2.9, stagger=0.07)

        if 3.2 <= t < 9.6:
            show(frame, self.juggle, t, 3.25, 8.45)
            gather = in_cubic(ramp(t, 8.45, 9.35))
            for i, (spr, cx, cy) in enumerate(self.chips):
                t0 = 3.95 + i * 0.32
                pop = out_cubic(ramp(t, t0, t0 + 0.38))
                if pop <= 0:
                    continue
                fy = cy + 7 * math.sin(2.1 * t + i * 1.3)
                x = cx + (self.MEET[0] - cx) * gather
                y = fy + (self.MEET[1] - fy) * gather
                scale = (0.82 + 0.18 * pop) * (1 - 0.75 * gather)
                put_scaled(frame, spr, x, y, scale, pop * (1 - smooth(ramp(t, 9.05, 9.35))))
            show(frame, self.cost, t, 6.1, 8.45)

        if 9.15 <= t < 12.6:
            p = out_cubic(ramp(t, 9.15, 9.75))
            q = smooth(ramp(t, 12.0, 12.35))
            put_scaled(frame, self.logo, self.MEET[0], self.MEET[1] - 26 * q, 0.6 + 0.4 * p, p * (1 - q))
            show(frame, self.spot, t, 9.75, 12.0)

        if 12.3 <= t < 17.7:
            show(frame, self.team, t, 12.35, 17.2)
            for i, (card, x, y) in enumerate(self.pillars):
                a, dy = reveal(t, 13.0 + i * 0.4, 17.2)
                put(frame, card, x, y + dy, a)
            show(frame, self.compound, t, 14.7, 17.2, stagger=0.05)

        show_end(frame, self.end, t, 17.45)
        return frame


# ------------------------------------------------------------------ reel: onespot
class OneSpot:
    """Everything in one place: one order with real bundle maths, one portal."""
    DUR, COVER = 21.5, 8.2

    # Straight from src/lib/catalog.ts and what the cart shows for this order:
    # Business Website + Brand Standard + Ads Starter. Bundle savings are
    # $50 (brand) + $100 (ads) + $50 (all three) = $200, so the one-time
    # project total is $399 + $149 + $349 - $200 = $697, and ads run $299/mo.
    # Deliberately no "due today" figure: with a subscription in the order,
    # what Stripe charges on day one is a checkout question, not a reel one.
    ROWS = [("Business Website", "$399", INK), ("Brand Standard", "$149", INK),
            ("Ads Starter setup", "$349", INK), ("Bundle savings", "−$200", EMERALD)]

    def __init__(self, chk):
        self.bg = background()
        self.hook = Block(["Website. Brand. Ads.", "{All in one spot.}"], 640, size=96, chk=chk, label="hook")

        self.cart_head = Block(["Build your launch", "{in one cart.}"], 286, size=78, chk=chk, label="cart-head")
        self.cx, self.cy, cw = 100, 500, 880
        self.receipt, self.rpad = panel(cw, 840)
        d = ImageDraw.Draw(self.receipt)
        p = self.rpad
        self.receipt.alpha_composite(eyebrow("YOUR ORDER"), (p + 52, p + 50))
        d.text((p + cw - 52, p + 62), "3 items", font=font("Inter-Medium.otf", 28), fill=GREY, anchor="rm")
        d.line([p + 52, p + 108, p + cw - 52, p + 108], fill=(236, 233, 246), width=2)
        chk.add("receipt", self.cx, self.cy, self.cx + cw, self.cy + 840)

        self.rows = []
        lf, af = font("Inter-Medium.otf", 38), font("Inter-SemiBold.otf", 38)
        for i, (label, amount, col) in enumerate(self.ROWS):
            r = Image.new("RGBA", (cw, 80), (0, 0, 0, 0))
            dr = ImageDraw.Draw(r)
            dr.text((52, 40), label, font=lf, fill=col, anchor="lm")
            dr.text((cw - 52, 40), amount, font=af, fill=col, anchor="rm")
            self.rows.append((r, self.cy + 132 + i * 84))
        self.rule_y = self.cy + 132 + 4 * 84 + 14
        tot = Image.new("RGBA", (cw, 96), (0, 0, 0, 0))
        dt = ImageDraw.Draw(tot)
        dt.text((52, 48), "Project total", font=font("Inter-Bold.otf", 46), fill=INK, anchor="lm")
        dt.text((cw - 52, 48), "$697", font=font(DISPLAY, 64), fill=VIOLET, anchor="rm")
        self.total = (tot, self.rule_y + 26)
        mo = Image.new("RGBA", (cw, 60), (0, 0, 0, 0))
        dm = ImageDraw.Draw(mo)
        dm.text((52, 30), "Ads management", font=font("Inter-Regular.otf", 32), fill=GREY, anchor="lm")
        dm.text((cw - 52, 30), "+ $299/mo", font=font("Inter-Medium.otf", 32), fill=GREY, anchor="rm")
        self.monthly = (mo, self.rule_y + 128)
        self.deposit = pill("Start with a 50% deposit", 36, VIOLET, SOFT_VIOLET, pad_x=40, pad_y=22)
        self.deposit_y = self.rule_y + 222

        self.portal_head = Block(["Then track it all", "{in your client portal.}"], 286, size=74,
                                 chk=chk, label="portal-head")
        self.px, self.py, pw = 100, 500, 880
        self.portal, self.ppad = panel(pw, 880)
        dp, p = ImageDraw.Draw(self.portal), self.ppad
        lg = logo(mark=44, word_size=34)
        self.portal.alpha_composite(lg, (p + 44, p + 44))
        dp.text((p + pw - 48, p + 44 + lg.height / 2), "Client portal", font=font("Inter-Medium.otf", 28),
                fill=GREY, anchor="rm")
        dp.line([p + 44, p + 122, p + pw - 44, p + 122], fill=(236, 233, 246), width=2)
        chk.add("portal", self.px, self.py, self.px + pw, self.py + 880)

        # Section names are the real portal's: Project Progress, Messages,
        # Uploaded Files. The project and message are illustrative.
        a = Image.new("RGBA", (pw, 230), (0, 0, 0, 0))
        da = ImageDraw.Draw(a)
        a.alpha_composite(eyebrow("PROJECT PROGRESS", GREY, 22, 6), (48, 0))
        da.text((48, 44), "Business Website", font=font("Inter-Bold.otf", 44), fill=INK)
        st = pill("In design", 28, VIOLET, SOFT_VIOLET, pad_x=26, pad_y=12)
        a.alpha_composite(st, (pw - 48 - st.width, 46))
        self.steps = ["Discovery", "Design", "Build", "Launch"]
        self.bar_x0, self.bar_x1, self.bar_y = 48, pw - 48, 136
        self.sec_progress = (a, self.py + 156)
        self.fill_to = 0.45

        b = Image.new("RGBA", (pw, 200), (0, 0, 0, 0))
        db = ImageDraw.Draw(b)
        b.alpha_composite(eyebrow("MESSAGES", GREY, 22, 6), (48, 0))
        db.rounded_rectangle([48, 42, pw - 48, 190], radius=26, fill=(247, 245, 255))
        db.ellipse([76, 70, 136, 130], fill=LOGO_VIOLET)
        db.text((106, 100), "L", font=font("Inter-Bold.otf", 30), fill=(255, 255, 255), anchor="mm")
        db.text((160, 74), "Launchboarding team", font=font("Inter-Bold.otf", 28), fill=INK)
        db.text((160, 118), "Your homepage draft is ready to review.", font=font("Inter-Regular.otf", 30), fill=INK)
        self.sec_messages = (b, self.py + 430)

        self.files = []
        c = Image.new("RGBA", (pw, 40), (0, 0, 0, 0))
        c.alpha_composite(eyebrow("FILES", GREY, 22, 6), (48, 0))
        self.files.append((c, self.py + 660))
        for j, name in enumerate(["logo-final.svg", "brand-guide.pdf"]):
            r = Image.new("RGBA", (pw, 70), (0, 0, 0, 0))
            dr = ImageDraw.Draw(r)
            r.alpha_composite(icon("file", VIOLET, 56), (48, 7))
            dr.text((124, 35), name, font=font("Inter-Medium.otf", 32), fill=INK, anchor="lm")
            dr.text((pw - 48, 35), "Uploaded", font=font("Inter-Regular.otf", 26), fill=GREY, anchor="rm")
            self.files.append((r, self.py + 700 + j * 68))

        self.own = Block(["Your site.", "Your logo. Your domain.", "{Yours to keep.}"], 640, size=92,
                         chk=chk, label="own")
        self.end = end_card(chk, ["Everything in", "one spot."], "Websites · Branding · Meta Ads")

    def frame(self, t):
        frame = self.bg.copy()
        show(frame, self.hook, t, 0.15, 2.75, stagger=0.07)

        if 2.9 <= t < 10.4:
            out = 9.9
            show(frame, self.cart_head, t, 3.0, out)
            a, dy = reveal(t, 3.35, out)
            put(frame, self.receipt, self.cx - self.rpad, self.cy - self.rpad + dy, a)
            for i, (r, y) in enumerate(self.rows):
                ra, rdy = reveal(t, 3.9 + i * 0.5, out, dur=0.42)
                put(frame, r, self.cx, y + rdy * 0.5 + dy, ra)
            rule = out_cubic(ramp(t, 5.95, 6.4))
            if rule > 0 and a > 0:
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(ov).line([self.cx + 52, self.rule_y + dy,
                                         self.cx + 52 + (880 - 104) * rule, self.rule_y + dy],
                                        fill=(214, 208, 236, int(255 * a)), width=3)
                frame.alpha_composite(ov)
            for spr, y, t0 in ((self.total[0], self.total[1], 6.3), (self.monthly[0], self.monthly[1], 6.75)):
                ra, rdy = reveal(t, t0, out, dur=0.45)
                put(frame, spr, self.cx, y + rdy * 0.5 + dy, ra)
            da, ddy = reveal(t, 7.25, out)
            put(frame, self.deposit, (W - self.deposit.width) / 2, self.deposit_y + ddy + dy, da)

        if 10.2 <= t < 16.6:
            out = 16.1
            show(frame, self.portal_head, t, 10.3, out)
            a, dy = reveal(t, 10.6, out)
            put(frame, self.portal, self.px - self.ppad, self.py - self.ppad + dy, a)
            sa, sdy = reveal(t, 11.0, out)
            spr, y = self.sec_progress
            put(frame, spr, self.px, y + sdy + dy, sa)
            if sa > 0:
                self._bar(frame, y + self.bar_y + sdy + dy, sa, out_cubic(ramp(t, 11.3, 12.5)))
            ma, mdy = reveal(t, 12.6, out)
            put(frame, self.sec_messages[0], self.px + 40 * (1 - out_cubic(ramp(t, 12.6, 13.1))),
                self.sec_messages[1] + dy, ma)
            for j, (spr, y) in enumerate(self.files):
                fa, fdy = reveal(t, 13.3 + j * 0.3, out, dur=0.42)
                put(frame, spr, self.px, y + fdy * 0.5 + dy, fa)

        show(frame, self.own, t, 16.35, 18.0, stagger=0.06)
        show_end(frame, self.end, t, 18.25)
        return frame

    def _bar(self, frame, y, alpha, fill):
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        x0, x1 = self.px + self.bar_x0, self.px + self.bar_x1
        al = int(255 * alpha)
        d.rounded_rectangle([x0, y - 8, x1, y + 8], radius=8, fill=(237, 233, 254, al))
        xf = x0 + (x1 - x0) * self.fill_to * fill
        if xf > x0 + 16:
            d.rounded_rectangle([x0, y - 8, xf, y + 8], radius=8, fill=VIOLET + (al,))
        lf = font("Inter-SemiBold.otf", 26)
        for k, name in enumerate(self.steps):
            pos = k / (len(self.steps) - 1)
            x = x0 + (x1 - x0) * pos
            reached = self.fill_to * fill >= pos - 1e-6
            d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(VIOLET if reached else (221, 214, 254)) + (al,),
                      outline=(255, 255, 255, al), width=4)
            anchor = "la" if k == 0 else "ra" if k == len(self.steps) - 1 else "ma"
            tx = x - 13 if k == 0 else x + 13 if k == len(self.steps) - 1 else x
            d.text((tx, y + 28), name, font=lf, fill=(VIOLET if reached else GREY) + (al,), anchor=anchor)
        frame.alpha_composite(ov)


# ------------------------------------------------------------------ reel: how
class How:
    """The four steps, as the homepage and FAQ describe them."""
    DUR, COVER = 20.2, 13.6

    STEPS = [("Fill out the intake", "About 10 minutes. Tell us about your business and goals."),
             ("Hear back in a day", "We reply within one business day."),
             ("We design & build", "Custom design, not a template, tested on every device."),
             ("Launch", "Landing pages and business sites typically go live in 3–5 business days.")]
    TOP, PITCH = 476, 250
    T0, EVERY = 3.3, 2.75

    def __init__(self, chk):
        self.bg = background()
        self.hook = Block(["From idea to", "{open for business.}"], 650, size=100, chk=chk, label="hook")
        self.eyebrow = eyebrow("HOW IT WORKS")
        chk.add("eyebrow", (W - self.eyebrow.width) / 2, 284, (W + self.eyebrow.width) / 2, 318)
        self.head = Block(["Four steps. {One team.}"], 330, size=74, chk=chk, label="head")
        self.rows = []
        tf, sf = font("Inter-Bold.otf", 56), font("Inter-Regular.otf", 36)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        for i, (title, sub) in enumerate(self.STEPS):
            lines, cur = [], ""
            for w in sub.split():
                trial = f"{cur} {w}".strip()
                if d.textlength(trial, font=sf) <= 720:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = w
            lines.append(cur)
            r = Image.new("RGBA", (780, 78 + 50 * len(lines)), (0, 0, 0, 0))
            dr = ImageDraw.Draw(r)
            dr.text((0, 0), title, font=tf, fill=INK)
            for j, line in enumerate(lines):
                dr.text((0, 78 + j * 50), line, font=sf, fill=GREY)
            y = self.TOP + i * self.PITCH
            chk.add("step", 230, y - 6, 230 + max(d.textlength(title, font=tf),
                                                   *(d.textlength(l, font=sf) for l in lines)), y + r.height)
            self.rows.append((r, y))
        self.end = end_card(chk, ["Ready to", "build?"], "The intake takes about 10 minutes")

    def frame(self, t):
        frame = self.bg.copy()
        show(frame, self.hook, t, 0.15, 2.6, stagger=0.07)

        if 2.7 <= t < 15.6:
            out = 15.1
            a, dy = reveal(t, 2.8, out)
            put(frame, self.eyebrow, (W - self.eyebrow.width) / 2, 284 + dy, a)
            show(frame, self.head, t, 2.9, out)
            q = smooth(ramp(t, out, out + 0.32))

            # The soft highlight eases from the previous step to the current one
            # as each step begins -- never ahead of the step it marks.
            raw = max(0.0, (t - self.T0) / self.EVERY)
            whole = min(int(raw), len(self.STEPS) - 1)
            glide = max(0.0, whole - 1 + smooth(ramp(raw - whole, 0.0, 0.22)))
            hl_a = smooth(ramp(t, self.T0 - 0.1, self.T0 + 0.3)) * (1 - q)
            if hl_a > 0:
                hy = self.TOP + glide * self.PITCH - 34
                hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(hl).rounded_rectangle([84, hy, 996, hy + 222], radius=34,
                                                     fill=(246, 243, 255, int(255 * hl_a)))
                frame.alpha_composite(hl)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            rows = []
            cx = 152
            for i, (row, y) in enumerate(self.rows):
                t_i = self.T0 + i * self.EVERY
                ra = out_cubic(ramp(t, t_i - 0.25, t_i + 0.3)) * (1 - q)
                if ra <= 0:
                    continue
                cy = y + 30
                if i < len(self.rows) - 1:     # connector draws down to the next step
                    grow = smooth(ramp(t, t_i + self.EVERY - 0.75, t_i + self.EVERY - 0.25))
                    if grow > 0:
                        d.line([cx, cy + 40, cx, cy + 40 + (self.PITCH - 80) * grow],
                               fill=(196, 181, 253, int(255 * (1 - q))), width=4)
                filled = out_cubic(ramp(t, t_i, t_i + 0.3))
                d.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=(255, 255, 255, int(255 * ra)),
                          outline=VIOLET + (int(255 * ra),), width=4)
                if filled > 0:
                    r = 38 * filled
                    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=VIOLET + (int(255 * ra),))
                d.text((cx, cy), f"0{i + 1}", font=font("Inter-Bold.otf", 30),
                       fill=((255, 255, 255) if filled > 0.5 else VIOLET) + (int(255 * ra),), anchor="mm")
                slide = 40 * (1 - out_cubic(ramp(t, t_i - 0.25, t_i + 0.35)))
                rows.append((row, 230 + slide, y - 6 - 36 * q, ra))
            frame.alpha_composite(ov)
            for row, x, y, ra in rows:
                put(frame, row, x, y, ra)

        show_end(frame, self.end, t, 15.4)
        return frame


# ------------------------------------------------------------------ encode
REELS = {"why": Why, "onespot": OneSpot, "how": How}


def encode(reel, out_mp4, cover_png):
    ff = subprocess.Popen([
        "ffmpeg", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-shortest", "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level", "4.1",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_mp4,
    ], stdin=subprocess.PIPE)
    cover_f = int(round(reel.COVER * FPS))
    for f in range(int(round(reel.DUR * FPS))):
        rgb = reel.frame(f / FPS).convert("RGB")
        if f == cover_f:
            rgb.save(cover_png)
        ff.stdin.write(rgb.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg failed")


def main(name, out_mp4, cover_png):
    chk = Checker(name)
    reel = REELS[name](chk)
    chk.verify()
    encode(reel, out_mp4, cover_png)
    print(f"ok  {name:<8} {reel.DUR:.1f}s")


if __name__ == "__main__":
    main(*sys.argv[1:4])
