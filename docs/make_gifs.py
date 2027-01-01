"""Draws the GIFs in docs/img from what the tools really print (docs/demo.py).

    pip install pillow
    python3 docs/make_gifs.py            # all of them
    python3 docs/make_gifs.py entry      # one

Only needed when a picture should change: nobody has to run this to use the skills. Fonts: Inter and DejaVu Sans Mono.
"""
import os
import random
import sys
import textwrap

from PIL import Image, ImageColor, ImageDraw, ImageFont

import demo

IMG = os.path.join(demo.ROOT, "docs", "img")
W, H, S = 960, 600, 2                                       # drawn at twice the size, then shrunk for smooth edges
X0, X1, Y0, Y1 = 32, 928, 118, 378                          # the stage between the caption and the terminal
PAPER, INK, GREY, FAINT, LINE = "#F6F7F9", "#14202B", "#5D6B78", "#AEB8C1", "#D9DFE4"
BLUE, GREEN, RED, AMBER = "#1F5FD0", "#15803D", "#C5302B", "#B45F06"
PALE = {BLUE: "#DCE7FB", GREEN: "#D8F0DF", RED: "#F9DEDC", AMBER: "#FBE8CB", GREY: "#E8ECEF"}
TERM, T_TEXT, T_DIM = "#14202B", "#DCE4EA", "#8FA0AE"
T_COLOR = {GREEN: "#6FD58C", RED: "#FF9A92", AMBER: "#F6BE62", BLUE: "#9CC1FF"}
FONTS = {"r": "Inter-Regular.otf", "m": "Inter-Medium.otf", "b": "Inter-SemiBold.otf", "mono": "DejaVuSansMono.ttf", "monob": "DejaVuSansMono-Bold.ttf"}
FOLDERS = ("/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/dejavu", os.path.expanduser("~/Library/Fonts"), "/Library/Fonts")
CACHE = {}


def font(kind, size):
    if (kind, size) not in CACHE:
        path = next((os.path.join(d, FONTS[kind]) for d in FOLDERS if os.path.exists(os.path.join(d, FONTS[kind]))), None)
        if path is None:
            raise SystemExit("font not found: " + FONTS[kind])
        CACHE[kind, size] = ImageFont.truetype(path, size * S)
    return CACHE[kind, size]


def ease(t):
    return 1 - (1 - max(0.0, min(1.0, t))) ** 3


def part(t, i, n, overlap=.5):
    """How far item i of n has come when the whole beat is at t: items start one after another."""
    step = 1.0 / (n + overlap * 2)
    return ease((t - i * step) / (step * (1 + overlap * 2)))


def palette():
    """Every colour used here and the steps between it and its background, so that no colour is swapped for a near one."""
    rgb = lambda c: ImageColor.getrgb(c)
    got = [rgb(c) for c in [PAPER, "white", LINE, TERM, "#BFE3C9", "#4CA169", "#9DB9EA"] + list(PALE.values())]
    pairs = [(c, bg) for c in (INK, GREY, FAINT, BLUE, GREEN, RED, AMBER) for bg in (PAPER, "white")]
    pairs += [(c, TERM) for c in [T_TEXT, T_DIM] + list(T_COLOR.values())] + [(c, PALE[c]) for c in PALE] + [(INK, PALE[AMBER]), (INK, PALE[GREEN]), ("white", FAINT), ("white", TERM)]
    for a, b in pairs:
        for k in (0, .25, .5, .75):
            got.append(tuple(int(round(x + (y - x) * k)) for x, y in zip(rgb(a), rgb(b))))
    got = list(dict.fromkeys(got))[:256]
    img = Image.new("P", (1, 1))
    img.putpalette([v for c in got + [got[0]] * (256 - len(got)) for v in c])
    return img


class Pen:
    """Draws in 960 x 600 units."""
    def __init__(self, img):
        self.d = ImageDraw.Draw(img)

    def box(self, x0, y0, x1, y1, fill=None, line=None, w=1.5, r=0):
        if x1 > x0 and y1 > y0:
            self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, fill, line, int(w * S) if line else 0)

    def line(self, pts, color, w=2):
        if len(pts) > 1:
            self.d.line([(x * S, y * S) for x, y in pts], color, int(w * S), "curve")

    def dash(self, x0, y, x1, color, w=1.5, on=7, off=5):
        while x0 < x1:
            self.line([(x0, y), (min(x1, x0 + on), y)], color, w)
            x0 += on + off

    def dot(self, x, y, r, fill, line=None):
        self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill, line, 2 * S if line else 0)

    def poly(self, pts, fill):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill)

    def text(self, x, y, s, size=18, color=INK, kind="r", at="lm"):
        self.d.text((x * S, y * S), s, color, font(kind, size), at)

    def width(self, s, size=18, kind="r"):
        return font(kind, size).getlength(s) / S

    def tick(self, x, y, color=GREEN, r=7):
        self.line([(x - r, y), (x - r * .25, y + r * .7), (x + r, y - r * .8)], color, 3)

    def cross(self, x, y, color=RED, r=6):
        self.line([(x - r, y - r), (x + r, y + r)], color, 3)
        self.line([(x - r, y + r), (x + r, y - r)], color, 3)

    def stamp(self, x, y, word, color, t=1.0, size=30):
        w = self.width(word, size, "b") / 2 + 18
        if t > .25:
            self.box(x - w, y - size * .85, x + w, y + size * .85, PALE[color], color, 3, 8)
            self.text(x, y, word, size, color, "b", "mm")


class Film:
    def __init__(self, name, job, note, wide=False):           # wide: smaller terminal letters, for tables
        self.size, self.chars = (14, 105) if wide else (16, 92)
        self.name, self.job, self.note, self.frames, self.term = name, job, note, [], []

    def say(self, cmd, *lines):
        """What the terminal shows from now on. Long lines are wrapped, never cut."""
        self.term = [("$ " + cmd, None)]
        for s in lines:
            pad = len(s) - len(s.lstrip())
            for i, x in enumerate(textwrap.wrap(s.strip(), self.chars, initial_indent=" " * pad, subsequent_indent=" " * (pad + 2)) or [""]):
                self.term.append((x, self.shade(s)))
        if len(self.term) > 7:
            raise SystemExit("%s: %d terminal lines do not fit" % (self.name, len(self.term)))

    def shade(self, s):
        for color, words in ((RED, ("BLOCK", "FAIL", "  NO ", "ALERT", "Not recorded", "-₹219", "out ₹1,218.60", "stop first")), (AMBER, ("WAITING", "! ", "WARNING", "SMALL TRADE", "Missing", "few", "n/a", "Left out")),
                             (GREEN, ("PASS", "TRIGGERED", "  ok ", "Recorded", "READY"))):
            if any(s.startswith(w) or (w in s and w not in ("! ",)) for w in words) or (color == AMBER and s.strip().startswith("! ")):
                return T_COLOR[color]
        return T_TEXT

    def frame(self, draw, t, caption, ms, typed=None):
        img = Image.new("RGB", (W * S, H * S), PAPER)
        g = Pen(img)
        g.text(X0, 38, self.name, 26, INK, "b")
        g.text(X1, 39, self.job, 18, GREY, "r", "rm")
        g.line([(X0, 64), (X1, 64)], LINE, 1.5)
        g.text(X0, 90, caption, 20, INK, "m")
        draw(g, t)
        g.text(X1, 394, self.note, 14, GREY, "r", "rm")
        g.box(0, 410, W, H, TERM)
        y = 434
        for s, kind in self.term[:typed]:
            g.text(X0, y, s, self.size, kind or T_DIM, "mono")
            y += 25
        self.frames.append((img.resize((W, H), Image.LANCZOS), ms))

    def beat(self, draw, caption, hold=1500, n=9, ms=60):
        for i in range(1, n):
            self.frame(draw, i / float(n), caption, ms)
        self.frame(draw, 1.0, caption, hold)

    def save(self, file):
        pal = palette()
        ims = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im, _ in self.frames]
        path = os.path.join(IMG, file + ".gif")
        ims[0].save(path, save_all=True, append_images=ims[1:], duration=[ms for _, ms in self.frames], loop=0, optimize=False, disposal=1)
        print("%-14s %3d frames  %4.1f s  %4d KB" % (file, len(ims), sum(ms for _, ms in self.frames) / 1000.0, os.path.getsize(path) // 1024))


# ---------------------------------------------------------------- shared pieces

def reliance():
    q = demo.load(os.path.join(demo.FX, "RELIANCE.json"))["chart"]["result"][0]["indicators"]["quote"][0]
    return list(zip(q["open"], q["high"], q["low"], q["close"]))


def scale(lo, hi, y0=Y0, y1=Y1 - 14):
    return lambda p: y1 - (p - lo) / (hi - lo) * (y1 - y0)


def candle(g, x, bar, y, w, grow=1.0):
    o, h, l, c = bar
    c = o + (c - o) * grow
    h, l = max(o, c) + (h - max(o, bar[3])) * grow, min(o, c) - (min(o, bar[3]) - l) * grow
    color = GREEN if c >= o else RED
    g.line([(x, y(h)), (x, y(l))], color, 2)
    a, b = sorted((y(o), y(c)))
    g.box(x - w / 2, a, x + w / 2, max(b, a + 2), color)


def tag(g, x, y, s, color, at="l"):
    w = g.width(s, 16, "b") + 20
    x = x if at == "l" else x - w
    g.box(x, y - 14, x + w, y + 14, color, r=5)
    g.text(x + 10, y, s, 16, "white", "b")


def row(out, key, *starts):
    """The lines of a real output that start with the given words, in that order."""
    lines = out[key][1].split("\n")
    got = []
    for w in starts:
        hit = [s for s in lines if s.strip().startswith(w)]
        if not hit:
            raise SystemExit("%s no longer prints %r" % (key, w))
        got.append(hit[0])
    return got


OR_HIGH, OR_LOW, ENTRY, STOP, TARGET = 1223.0, 1215.7, 1223.5, 1219.3, 1231.9
REAL = "Real prices: RELIANCE, 31 December 2026"


# ---------------------------------------------------------------- one film for each skill

def scanner(out):
    f = Film("/nse-scanner", "Finds charts that fit a rule", "24 made-up charts and one real one (RELIANCE)")
    names = ["DEMO%02d" % i for i in range(1, 25)]
    names.insert(12, "RELIANCE")
    hits = {"RELIANCE", "DEMO07", "DEMO18"}
    data = {n: demo.demo_stock(int(n[4:]), n in hits) if n != "RELIANCE" else demo.at_time("09:45") for n in names}
    data = {n: [b for b in zip(*(d["chart"]["result"][0]["indicators"]["quote"][0][k] for k in ("open", "high", "low", "close")))][:6] for n, d in data.items()}

    def grid(g, seen, sweep, chosen):
        for i, n in enumerate(names):
            x, y = X0 + (i % 5) * 181, Y0 + (i // 5) * 52
            if i >= seen:
                continue
            done, hit = i < sweep, n in hits
            bars = data[n]
            lo, hi = min(b[2] for b in bars[:3]), max(b[1] for b in bars[:3])
            a, b = min(lo, min(v[2] for v in bars)), max(hi, max(v[1] for v in bars))
            yy = scale(a, b, y + 6, y + 40)
            g.box(x, y, x + 172, y + 46, (PALE[GREEN] if hit else PAPER) if done else "white", GREEN if done and hit else LINE, 2.5 if done and hit else 1.2, 6)
            if chosen and n == "RELIANCE":
                g.box(x, y, x + 172, y + 46, GREEN, r=6)
            dim = done and not hit
            on = chosen and n == "RELIANCE"
            g.text(x + 10, y + 23, n, 13, "white" if on else FAINT if dim else INK, "b" if done and hit else "r")
            g.box(x + 92, yy(hi), x + 162, yy(lo), "#4CA169" if on else PALE[GREY] if dim or not done else "#BFE3C9")
            g.line([(x + 94 + k * 13, yy(v[3])) for k, v in enumerate(bars)], "white" if on else FAINT if dim else GREEN if done else BLUE, 2)
    f.say("scan.py orb")
    f.beat(lambda g, t: grid(g, int(25 * t + .01), 0, 0), "Read every chart on your list: about 500 stocks in real use", 900)
    f.beat(lambda g, t: grid(g, 25, int(25 * t + .01), 0), "Keep only those that closed above their first 15 minutes", 1100, 25, 70)
    f.say("scan.py orb", *row(out, "scan-orb", "3 closed", "9:45 AM  RELIANCE", "9:45 AM  DEMO18", "9:45 AM  DEMO07", "A match"))
    f.beat(lambda g, t: grid(g, 25, 25, 0), "3 of 25 match. A match is a chart, not a buy call", 2600, 2)
    f.beat(lambda g, t: grid(g, 25, 25, 1), "You pick one. The skill never picks for you", 3000, 2)
    f.save("nse-scanner")


def news(out):
    f = Film("/nse-news", "Reads what companies told the NSE", "Made-up companies and filings")
    rows = [("31 Dec 08:40", "Example Steel", "Board meeting: results on 4 January", "!"), ("31 Dec 08:20", "Example Bank", "Newspaper advertisement", ""),
            ("31 Dec 08:10", "Another Example", "Update", "not on your list"), ("30 Dec 19:30", "Example Power", "Finance chief resigns", ""), ("30 Dec 08:00", "Example Power", "Lost share certificate", "older than 24 hours")]

    def table(g, seen, cut, flag):
        for i, (when, who, what, why) in enumerate(rows):
            p = part(seen, i, 5) if seen < 1 else 1
            if p <= 0:
                continue
            y, x = Y0 + i * 52, X0 + (1 - p) * 60
            gone = len(why) > 1 and cut > .3
            hot = why == "!" and flag > .3
            g.box(x, y, X1, y + 44, PALE[AMBER] if hot else PAPER if gone else "white", AMBER if hot else LINE, 2.5 if hot else 1.2, 6)
            c = FAINT if gone else INK
            g.text(x + 16, y + 22, when, 16, c if gone else GREY)
            g.text(x + 136, y + 22, who, 18, c, "b")
            g.text(x + 310, y + 22, what, 18, c)
            if gone:
                g.line([(x + 136, y + 22), (x + 136 + 400 * ease(cut), y + 22)], GREY, 1.5)
                g.text(X1 - 16, y + 22, why, 16, GREY, "m", "rm")
            if hot:
                g.text(X1 - 16, y + 22, "Important", 16, AMBER, "b", "rm")
    f.say("news.py")
    f.beat(lambda g, t: table(g, t, 0, 0), "Companies must tell the exchange first. Read that feed", 1300, 14)
    f.beat(lambda g, t: table(g, 1, t, 0), "Drop other companies and old filings", 1600)
    lines = out["news"][1].split("\n")
    f.say("news.py", *[s for s in lines if "example.com" not in s])
    f.beat(lambda g, t: table(g, 1, 1, t), "Flag results, deals, fund raising and legal trouble with !", 2200)
    f.beat(lambda g, t: table(g, 1, 1, 1), "Results on 4 January: now you know before you hold the stock", 3000, 2)
    f.save("nse-news")


def entry_stage(g, bars, grow=1.0, band=1.0, level=True, x0=90, step=82, right=X1):
    y = scale(1214.5, 1225.5)
    if band > 0:
        g.box(x0 - 42, y(OR_HIGH), x0 - 42 + 246 * band, y(OR_LOW), PALE[BLUE])
    if level:
        g.dash(x0 - 42, y(OR_HIGH), right, BLUE, 2)
    for i, b in enumerate(bars):
        candle(g, x0 + i * step, b, y, 34, grow if i == len(bars) - 1 else 1)
        g.text(x0 + i * step, Y1 - 2, "9:%02d" % (15 + 5 * i), 14, GREY, "r", "mm")
    return y


def entry(out):
    f, bars = Film("/nse-entry", "Says the moment to get in", REAL), reliance()
    f.say("entry.py watch RELIANCE")
    for i in range(3):
        f.beat(lambda g, t, i=i: entry_stage(g, bars[:i + 1], ease(t), 0, False), "The first 15 minutes, three 5-minute bars, set a range", 250 if i < 2 else 500, 6)

    def ranged(g, t):
        y = entry_stage(g, bars[:3], 1, ease(t), t > .6)
        if t > .7:
            g.text(X1, y(OR_HIGH) - 16, "Top of the range ₹1,223.00", 16, BLUE, "b", "rm")
    f.beat(ranged, "Draw a line at the top of that range", 1300)

    def wait(g, t, n=5):
        y = entry_stage(g, bars[:n], ease(t))
        g.text(X1, y(OR_HIGH) - 16, "Top of the range ₹1,223.00", 16, BLUE, "b", "rm")
        if n == 5 and t == 1:
            g.line([(520, y(1218.2)), (520, y(OR_HIGH))], AMBER, 2)
            tag(g, 534, (y(1218.2) + y(OR_HIGH)) / 2, "Wait: ₹4.80 to go", AMBER)
    f.beat(lambda g, t: wait(g, t, 4), "Then wait, bar by bar", 250, 6)
    f.say("entry.py check RELIANCE", *row(out, "entry-wait", "Opening range", "WAITING"))
    f.beat(wait, "Then wait, bar by bar", 2000, 6)

    def hit(g, t):
        y = entry_stage(g, bars[:6], ease(t))
        g.text(X1, y(OR_HIGH) + 18, "Top of the range ₹1,223.00", 16, BLUE, "b", "rm")
        if t == 1:
            g.dot(500, y(ENTRY), 6, GREEN, "white")
            tag(g, 534, y(ENTRY) - 14, "9:45 AM, closed at ₹1,223.50", GREEN)
    f.say("entry.py check RELIANCE", *row(out, "entry-hit", "Opening range", "TRIGGERED", "Nothing was placed"))
    f.beat(hit, "The first bar to CLOSE above the line is the entry", 3800, 8)
    f.save("nse-entry")


def exit_(out):
    f, bars = Film("/nse-exit", "Decides how the trade ends, before it starts", REAL), reliance()

    def stage(g, a=0.0, b=0.0, c=0.0, d=0.0):
        y = scale(1214.5, 1233)
        right = 520
        if a:
            g.box(330, y(ENTRY), 330 + (right - 330) * ease(a), y(STOP), PALE[RED])
        if b:
            g.box(330, y(TARGET), 330 + (right - 330) * ease(b), y(ENTRY), PALE[GREEN])
        for i, v in enumerate(bars[:6]):
            candle(g, 60 + i * 50, v, y, 24)
        g.line([(310, y(ENTRY)), (right, y(ENTRY))], INK, 2)
        g.text(right - 8, y(ENTRY) - 12, "Entry ₹1,223.50", 15, INK, "b", "rm")
        if a == 1:
            g.line([(330, y(STOP)), (right, y(STOP))], RED, 2.5)
            g.text(right - 8, y(STOP) + 15, "Stop ₹1,219.30", 15, RED, "b", "rm")
        if b == 1:
            g.line([(330, y(TARGET)), (right, y(TARGET))], GREEN, 2.5)
            g.text(right - 8, y(TARGET) - 13, "Target ₹1,231.90", 15, GREEN, "b", "rm")
        if c:
            k, x = 0.5, 560
            for n, (yy, head, loss, win, ratio) in enumerate(((168, "Before charges", 256.2, 512.4, "2.00"), (290, "After ₹73.60 of charges", 329.8, 438.57, "1.33"))):
                if n and not d:
                    continue
                p = ease(c) if n == 0 else ease(d)
                g.text(x, yy - 34, head, 17, INK, "b")
                lw, ww = loss * k * .9, win * k * .9
                g.box(x, yy - 18, x + lw * p, yy + 18, RED)
                g.box(x + lw + 4, yy - 18, x + lw + 4 + ww * p, yy + 18, GREEN)
                if p == 1:
                    g.text(x + lw / 2, yy, "₹%.0f" % loss, 15, "white", "b", "mm")
                    g.text(x + lw + 4 + ww / 2, yy, "₹%.0f" % win, 15, "white", "b", "mm")
                    g.text(x, yy + 36, "You win %s for every 1 you risk" % ratio, 16, GREY)
    f.say("exit.py plan")
    f.beat(lambda g, t: stage(g), "You have an entry. Where are you wrong, and where are you done?", 1400, 2)
    f.say("exit.py plan", *row(out, "exit", "Entry", "Stop"))
    f.beat(lambda g, t: stage(g, t), "Stop: the middle of the opening range. Below it the idea has failed", 1700)
    f.say("exit.py plan", *row(out, "exit", "Entry", "Stop", "Target"))
    f.beat(lambda g, t: stage(g, 1, t), "Target: twice as far up as the stop is down", 1500)
    f.beat(lambda g, t: stage(g, 1, 1, t), "On paper that is 2 to 1", 1300)
    f.say("exit.py plan", *row(out, "exit", "Entry", "Stop", "Target", "Reward:risk", "Break-even"))
    f.beat(lambda g, t: stage(g, 1, 1, 1, t), "After brokerage and taxes it is only 1.33 to 1", 3800)
    f.save("nse-exit")


def timemachine(out):
    f = Film("/nse-timemachine", "Replays the trade 10,000 times", "Entry is real. The 45 past sessions are made-up test data")
    for p in ("nse-timemachine",):
        sys.path.insert(0, os.path.join(demo.ROOT, "skills", p))
    import datetime
    import nse
    import timemachine as tm
    s = nse.get_chart("RELIANCE", offline=os.path.join(demo.FX, "DEMO-60d.json"))
    full, _ = tm.full_sessions(tm.sessions_of(nse.day_bars(s, None, nse.parse_now("2026-12-31 09:46"))), datetime.date(2026, 12, 31))
    pool, rng, paths = tm.build_pool(full), random.Random(19), []
    for _ in range(70):
        p, path, end = ENTRY, [ENTRY], None
        for i in range(6, 70):
            h, l, c = rng.choice(pool[i])
            if p * l <= STOP:
                path.append(STOP)
                end = RED
                break
            if p * h >= TARGET:
                path.append(TARGET)
                end = GREEN
                break
            p *= c
            path.append(p)
        paths.append((path, end or GREY))
    y = scale(1217.5, 1233.5)

    def fan(g, t, bars=0.0, need=0.0):
        g.box(X0, y(TARGET), 560, Y0, PALE[GREEN])
        g.box(X0, y(STOP), 560, Y1, PALE[RED])
        n = int(64 * t)
        for path, c in paths:
            shown = path[:n + 1]
            g.line([(X0 + 4 + i * 8.1, y(v)) for i, v in enumerate(shown)], c if len(path) <= n + 1 else FAINT, 1.3)
        g.line([(X0, y(TARGET)), (560, y(TARGET))], GREEN, 2.5)
        g.line([(X0, y(STOP)), (560, y(STOP))], RED, 2.5)
        g.text(552, y(TARGET) - 12, "Target", 15, GREEN, "b", "rm")
        g.text(552, y(STOP) + 14, "Stop", 15, RED, "b", "rm")
        if bars:
            for i, (name, v, c) in enumerate((("Target first", 26.0, GREEN), ("Stop first", 71.2, RED), ("Neither", 2.8, GREY))):
                yy = Y0 + 16 + i * 52
                g.text(590, yy, name, 17, INK, "m")
                g.text(X1, yy, "%.1f%%" % (v * ease(bars)), 17, c, "b", "rm")
                g.box(590, yy + 14, X1, yy + 24, PALE[GREY], r=5)
                g.box(590, yy + 14, 590 + max(8, 338 * v / 100 * ease(bars)), yy + 24, c, r=4)
        if need:
            g.text(590, 296, "Needs to win 43% to break even", 17, INK, "m")
            g.text(590, 324, "It won 27%", 24, RED, "b")
            g.text(590, 354, "counting only replays that hit a side", 15, GREY)
    f.say("timemachine.py run")
    f.beat(lambda g, t: fan(g, t), "Play today forward with pieces of this stock's own past days", 1100, 22, 80)
    f.say("timemachine.py run", *row(out, "timemachine", "target first", "stop first", "neither"))
    f.beat(lambda g, t: fan(g, 1, t), "Count what comes first: the target or the stop", 1900, 12)
    f.say("timemachine.py run", *row(out, "timemachine", "target first", "stop first", "Average result", "Strongly"))
    f.beat(lambda g, t: fan(g, 1, 1, t), "Compare with what charges make you need", 2600, 2)
    f.say("timemachine.py run", *row(out, "timemachine", "Read this first"))
    f.beat(lambda g, t: fan(g, 1, 1, 1), "And its honest warning: these odds do not pick winners", 3600, 2)
    f.save("nse-timemachine")


def budget(out):
    f = Film("/nse-budget", "Works out how many shares", REAL)
    caps = (("Max loss", "₹1,000 if stopped", 205), ("Position cap", "75% of ₹1,00,000", 61), ("Max order", "₹80,000", 65), ("Cash", "₹90,000 usable", 73))

    def stage(g, grow, win, result):
        base, k = Y1 - 44, .9
        for i, (name, sub, v) in enumerate(caps):
            x, p = X0 + 10 + i * 148, part(grow, i, 4) if grow < 1 else 1
            small = name == "Position cap"
            g.box(x, base - v * k * p, x + 96, base, (BLUE if small else FAINT) if win else BLUE, r=3)
            if p > .9:
                g.text(x + 48, base - v * k - 15, str(v), 20, INK if small or not win else GREY, "b", "mm")
            g.text(x + 48, base + 17, name, 16, INK, "b", "mm")
            g.text(x + 48, base + 36, sub, 13, GREY, "r", "mm")
        if win:
            g.dash(X0, base - 61 * k, X0 + 570 * ease(win), BLUE, 2)
        if result > .3:
            g.box(640, 140, X1, 350, "white", LINE, 1.5, 8)
            g.text(662, 172, "61 shares", 30, INK, "b")
            g.text(662, 206, "₹74,633.50 of stock", 17, GREY)
            g.text(662, 250, "Stop hit", 16, GREY)
            g.text(X1 - 20, 250, "-₹329.80", 19, RED, "b", "rm")
            g.text(662, 284, "Target hit", 16, GREY)
            g.text(X1 - 20, 284, "+₹438.57", 19, GREEN, "b", "rm")
            g.text(662, 322, "Charges are already taken off", 15, GREY)
    f.say("size.py")
    f.beat(lambda g, t: stage(g, t, 0, 0), "Four limits you set. Each allows a number of shares", 1600, 14)
    f.say("size.py", *row(out, "budget", "max loss", "position cap", "max order", "cash"))
    f.beat(lambda g, t: stage(g, 1, t, 0), "The smallest one wins", 2000)
    f.say("size.py", *row(out, "budget", "Size:", "If the stop fills", "If the target fills"))
    f.beat(lambda g, t: stage(g, 1, 1, t), "You know the worst case in rupees before you buy", 2500, 3)
    f.say("size.py", *row(out, "budget", "SMALL TRADE"))
    f.beat(lambda g, t: stage(g, 1, 1, 1), "It also warns when charges are eating a small trade", 3400, 2)
    f.save("nse-budget")


def risk(out):
    f = Film("/nse-risk", "PASS or BLOCK, against your own limits", "Order 1 is the example trade. Order 2 is made up")
    checks = ("Has a stop", "Loss within ₹1,000", "Reward to risk", "Losses today", "Trades today", "Time of day", "Order size", "Position size", "Enough cash", "Tick size")
    bad, unknown = {0, 6, 7, 8}, {1, 2}                       # with no stop there is no loss or reward to work out

    def stage(g, t, second, verdict):
        g.box(X0, 130, 300, 366, "white", LINE, 1.5, 8)
        g.text(X0 + 20, 158, "Order %d" % (2 if second else 1), 16, GREY)
        g.text(X0 + 20, 188, "BUY RELIANCE", 21, INK, "b")
        for i, (a, b) in enumerate((("Shares", "90" if second else "61"), ("Price", "₹1,223.50"), ("Stop", "none" if second else "₹1,219.30"), ("Target", "₹1,231.90"))):
            g.text(X0 + 20, 230 + i * 32, a, 17, GREY)
            g.text(280, 230 + i * 32, b, 17, RED if b == "none" or b == "90" else INK, "b", "rm")
        for i, c in enumerate(checks):
            x, y = 336 + (i // 5) * 210, 146 + (i % 5) * 46
            done = t * 10.01 >= i + 1
            no, skip = second and i in bad, second and i in unknown
            g.dot(x + 12, y, 13, (PALE[RED] if no else PALE[GREEN]) if done and not skip else PALE[GREY])
            if done and skip:
                g.line([(x + 6, y), (x + 18, y)], GREY, 3)
            elif done:
                (g.cross if no else g.tick)(x + 12, y)
            g.text(x + 36, y, c, 17, (RED if no else INK) if done and not skip else GREY, "m")
        if verdict:
            g.stamp(838, 238, "BLOCK" if second else "PASS", RED if second else GREEN, verdict)
    f.say("check.py")
    f.beat(lambda g, t: stage(g, t, 0, 0), "Every order goes through the same checks", 500, 11, 110)
    f.say("check.py", *row(out, "risk-pass", "PASS", "loss at the stop", "reward:risk", "today before"))
    f.beat(lambda g, t: stage(g, 1, 0, t), "This one is inside every limit", 2400, 4)
    f.say("check.py")
    f.beat(lambda g, t: stage(g, t, 1, 0), "Now a bigger order with no stop", 500, 11, 110)
    f.say("check.py", *row(out, "risk-block", "BLOCK", "- size", "- position", "- stop"))
    f.beat(lambda g, t: stage(g, 1, 1, t), "Blocked, with the reasons. It cannot reach the broker", 3600, 4)
    f.save("nse-risk")


def broker(out):
    f, bars = Film("/nse-broker", "Asks for your yes, then runs the paper trade", REAL), reliance()

    def bubble(g, y, s, color):
        w = g.width(s, 18, "b") + 32
        g.box(X1 - w, y - 19, X1, y + 19, color, r=12)
        g.text(X1 - w + 16, y, s, 18, "white", "b")

    def ask(g, n, t=1.0):
        g.box(X0, 130, 470, 366, "white", LINE, 1.5, 8)
        g.text(X0 + 20, 158, "Paper order", 16, GREY)
        g.text(X0 + 20, 188, "BUY 61 RELIANCE", 22, INK, "b")
        for i, (a, b, c) in enumerate((("Price", "₹1,223.50", INK), ("Stop-loss", "₹1,219.30", RED), ("Target", "₹1,231.90", GREEN), ("Loss if stopped", "about ₹329.80", INK))):
            g.text(X0 + 20, 232 + i * 32, a, 17, GREY)
            g.text(450, 232 + i * 32, b, 17, c, "b", "rm")
        g.text(510, 148, "Place this one order?", 18, INK, "m")
        if n > 0:
            bubble(g, 186, "ok", GREY)
            g.text(510, 226, "Not recorded. Only “yes” counts.", 17, RED, "m")
        if n > 1:
            bubble(g, 276, "yes", BLUE)
            g.text(510, 318, "Recorded, for this one order.", 17, GREEN, "m")
            g.text(510, 344, "It runs out after 5 minutes.", 16, GREY)

    y = scale(1211.5, 1233.5)

    def day(g, t):
        n = 6 + int(t * 39)
        x = lambda i: X0 + 6 + i * 17
        g.line([(X0, y(TARGET)), (X1, y(TARGET))], GREEN, 2)
        g.line([(X0, y(STOP)), (X1, y(STOP))], RED, 2)
        g.text(X1, y(TARGET) - 12, "Target ₹1,231.90", 15, GREEN, "b", "rm")
        g.text(X1, y(STOP) - 12, "Stop ₹1,219.30", 15, RED, "b", "rm")
        for i, b in enumerate(bars[:n]):
            candle(g, x(i), b, y, 10)
        if n > 7:
            g.dot(x(7), y(1221.0), 6, BLUE, "white")
            tag(g, x(7) - 20, y(1227.4), "Bought ₹1,221.00", BLUE)
        if n > 28:
            g.dot(x(28), y(1218.6), 6, RED, "white")
            tag(g, x(28) - 30, y(1227.4), "Stopped at ₹1,218.60", RED)
    f.say("ticket.py show", *row(out, "ticket", "ORDER 1", "BUY 61", "loss if", "READY"))
    f.beat(lambda g, t: ask(g, 0), "One ticket, one question", 1900, 2)
    f.say('ticket.py approve --index 1 --reply "ok"', *row(out, "ticket-ok", "Not recorded"))
    f.beat(lambda g, t: ask(g, 1), "“ok” or “sure” is not enough", 2000, 2)
    f.say('ticket.py approve --index 1 --reply "yes"', *row(out, "ticket-yes", "Recorded"))
    f.beat(lambda g, t: ask(g, 2), "A clear yes starts the paper trade", 2000, 2)
    f.say("ticket.py paper-update")
    f.beat(lambda g, t: day(g, t), "It follows real prices. The stop was hit at 11:35", 500, 20, 90)
    f.say("ticket.py paper-update", *row(out, "paper-update", "#1"))
    f.beat(lambda g, t: day(g, 1), "Pretend money, real lesson: -₹219.98, a third of it charges", 3800, 2)
    f.save("nse-broker")


def alerts(out):
    f, bars = Film("/nse-alerts", "Watches the price so you do not have to", REAL), reliance()
    y = scale(1216.5, 1233.5)
    x = lambda i: X0 + 20 + (i - 6) * 31

    def bell(g, cx, cy, ring, swing=0):
        c = AMBER if ring else FAINT
        g.poly([(cx - 26 + swing, cy + 16), (cx - 17 + swing, cy + 4), (cx - 15, cy - 14), (cx - 7, cy - 24), (cx + 7, cy - 24), (cx + 15, cy - 14), (cx + 17 + swing, cy + 4), (cx + 26 + swing, cy + 16)], c)
        g.dot(cx - swing, cy + 22, 6, c)
        g.dot(cx, cy - 26, 4, c)
        if ring:
            for s in (-1, 1):
                g.line([(cx + s * 34, cy - 20), (cx + s * 42, cy - 6), (cx + s * 40, cy + 8)], AMBER, 3)

    def stage(g, n, looks=(), ring=False, swing=0):
        g.line([(X0, y(TARGET)), (760, y(TARGET))], GREEN, 2)
        g.line([(X0, y(STOP)), (760, y(STOP))], RED, 2)
        g.text(X0, y(TARGET) + 15, "Target ₹1,231.90", 15, GREEN, "b")
        g.text(X0, y(STOP) + 15, "Stop ₹1,219.30", 15, RED, "b")
        pts = [(x(i), y(bars[i][3])) for i in range(6, min(n, 28) + 1)]
        g.line(pts, INK, 2.5)
        for i in looks:
            if i <= n:
                g.dot(x(i), y(bars[i][3]), 5, "white", BLUE)
        if pts:
            g.dot(pts[-1][0], pts[-1][1], 6, RED if ring else INK)
        bell(g, 846, 220, ring, swing)
        g.text(846, 286, "Stop reached" if ring else "Quiet", 20, AMBER if ring else GREY, "b", "mm")
        g.text(846, 314, "11:42 AM" if ring else "", 16, GREY, "r", "mm")
    f.say("alerts.py add --from-plan", *row(out, "alerts-add", "Watching reliance-stop", "Watching reliance-target", "Watching reliance-flat"))
    f.beat(lambda g, t: stage(g, 6), "One command turns the plan into three alerts", 2000, 2)
    f.say("alerts.py check", *row(out, "alerts-quiet", "Nothing hit"))
    f.beat(lambda g, t: stage(g, 6 + int(21 * t), range(8, 29, 4)), "Each blue dot is a look at the price", 600, 22, 90)
    f.say("alerts.py check", *row(out, "alerts-ring", "ALERT"))
    for i in range(6):
        f.frame(lambda g, t, i=i: stage(g, 28, range(8, 29, 4), True, 4 if i % 2 else -4), 1, "It rings once. Selling is still your decision", 110)
    f.beat(lambda g, t: stage(g, 28, range(8, 29, 4), True), "It rings once. Selling is still your decision", 3400, 2)
    f.save("nse-alerts")


def analyst(out):
    f = Film("/nse-analyst", "Lines up the quarters", "Real: TCS net profit, Yahoo's copy of the filed results", True)
    q = (("Q1 FY26", 12760), ("Q2 FY26", None), ("Q3 FY26", 10657), ("Q4 FY26", 13718), ("Q1 FY27", 13349), ("Q2 FY27", 13884))

    def stage(g, t, hole=0.0, cmp_=0.0, year=0.0):
        base = Y1 - 30
        for i, (name, v) in enumerate(q):
            x, p = X0 + 20 + i * 148, part(t, i, 6) if t < 1 else 1
            last = i == 5
            if v:
                h = v * .0125 * p
                g.box(x, base - h, x + 100, base, BLUE if last or (i == 4 and cmp_) else "#9DB9EA", r=3)
                if p > .9:
                    g.text(x + 50, base - h - 15, format(v, ","), 18, INK, "b", "mm")
            elif hole:
                for yy in range(int(base - 158), int(base), 12):
                    g.line([(x, yy), (x, yy + 6)], AMBER, 2)
                    g.line([(x + 100, yy), (x + 100, yy + 6)], AMBER, 2)
                g.dash(x, base - 158, x + 100, AMBER, 2)
                g.text(x + 50, base - 100, "missing", 17, AMBER, "b", "mm")
            g.text(x + 50, base + 17, name, 16, INK if last else GREY, "b" if last else "r", "mm")
        if cmp_:
            tag(g, 668, 130, "+4.0% on last quarter", GREEN)
        if year:
            tag(g, 150, 130, "Against last year: n/a", AMBER)
    f.say("facts.py TCS")
    f.beat(lambda g, t: stage(g, t), "Net profit in crore rupees, quarter by quarter", 900, 14)
    f.say("facts.py TCS", *row(out, "analyst", "TCS, latest", "Q1 FY26", "Net profit"))
    f.beat(lambda g, t: stage(g, 1, 0, t), "The latest quarter against the one before", 1900, 2)
    f.say("facts.py TCS", *row(out, "analyst", "Q1 FY26", "Net profit", "Missing from Yahoo"))
    f.beat(lambda g, t: stage(g, 1, t, 1, 1), "One quarter is missing, so it says n/a. It never guesses", 3800, 2)
    f.save("nse-analyst")


def insider(out):
    f = Film("/nse-insider", "Shows who had to tell the exchange", "Made-up companies, people and deals")
    rows = (("BUY", "EXSTEEL", "₹26.00 cr", "Demo Trading Firm", 1), ("SELL", "EXSTEEL", "₹25.99 cr", "Demo Trading Firm", 1), ("BUY", "EXSTEEL", "₹15.20 cr", "Demo Pension Fund", 0), ("SELL", "EXPOWER", "₹7.72 cr", "Demo Family Trust", 0))

    def deals(g, t, cut=0.0):
        for i, (side, sym, cr, who, trader) in enumerate(rows):
            p = part(t, i, 4) if t < 1 else 1
            if p <= 0:
                continue
            y, gone = Y0 + 6 + i * 60, trader and cut > 0
            c = FAINT if gone else INK
            g.box(X0 + (1 - p) * 50, y, X1, y + 50, PAPER if gone else "white", LINE, 1.2, 6)
            g.text(X0 + 20, y + 25, side, 18, FAINT if gone else GREEN if side == "BUY" else RED, "b")
            g.text(X0 + 100, y + 25, sym, 18, c, "b")
            g.text(X0 + 320, y + 25, cr, 18, c, "b", "rm")
            g.text(X0 + 360, y + 25, who, 18, c)
            if gone:
                g.line([(X0 + 20, y + 25), (X0 + 20 + 510 * ease(cut), y + 25)], GREY, 1.5)
                g.text(X1 - 18, y + 25, "same firm, both sides", 16, GREY, "m", "rm")

    def filing(g, t, late=0.0):
        g.box(X0, 130, X1, 262, "white", LINE, 1.5, 8)
        for i, (a, b) in enumerate((("Who", "A director"), ("What", "Bought 70,000"), ("How much", "₹70 lakh"), ("How", "ESOP"))):
            if t * 4.01 >= i + 1:
                x = X0 + 24 + i * 222
                g.text(x, 168, a, 16, GREY)
                g.text(x, 202, b, 23, AMBER if b == "ESOP" else INK, "b")
                if b == "ESOP":
                    g.text(x, 234, "not bought on the market", 14, AMBER)
        if late:
            a, b = 180, 180 + 560 * ease(late)
            g.line([(a, 318), (b, 318)], AMBER, 4)
            g.dot(a, 318, 8, INK)
            g.text(a, 346, "29 April: trade", 16, INK, "m", "mm")
            if late == 1:
                g.dot(b, 318, 8, INK)
                g.text(b, 346, "2 May: reported", 16, INK, "m", "mm")
                g.text((a + b) / 2, 298, "3 days later", 18, AMBER, "b", "mm")
    f.say("insider.py deals")
    f.beat(lambda g, t: deals(g, t), "Big trades of the day: bulk and block deals", 1200, 12)
    f.say("insider.py deals", *row(out, "deals", "bulk  BUY", "bulk  SELL", "Left out"))
    f.beat(lambda g, t: deals(g, 1, t), "Hide firms that bought and sold the same day", 2400)
    f.say("insider.py read FILING")
    f.beat(lambda g, t: filing(g, t), "Insiders must file their trades too", 900, 9, 130)
    f.say("insider.py read FILING", out["insider-read"][1])
    f.beat(lambda g, t: filing(g, 1, t), "How they got the shares and how late you hear both matter", 3800, 12)
    f.save("nse-insider")


def events(out):
    f = Film("/nse-events", "Looks ahead before you hold a stock", "Real dates: HDFC Bank and market calendar, January 2027")
    marks = {1: ("HDFC Bank", "results", RED), 11: ("Market", "closed", GREY), 13: ("US Fed", "decision", AMBER), 17: ("Budget", "usual day", AMBER), 21: ("RBI", "decision", AMBER)}
    days = [(15 + i if 15 + i <= 31 else i - 16, (4 + i) % 7) for i in range(22)]

    def stage(g, n, hold, warn=0):
        k = (X1 - X0) / 22.0
        for i, (d, wd) in enumerate(days):
            x = X0 + i * k
            g.box(x + 2, 190, x + k - 2, 244, PALE[GREY] if wd > 4 else "white", LINE, 1.2, 4)
            g.text(x + k / 2, 208, "MTWTFSS"[wd], 13, GREY, "r", "mm")
            g.text(x + k / 2, 228, str(d), 17, GREY if wd > 4 else INK, "b", "mm")
        for j, (i, (a, b, c)) in enumerate(sorted(marks.items())):
            if j < n:
                x = X0 + (i + .5) * k
                x2 = max(x, X0 + 62) if i < 2 else min(x, X1 - 36)
                g.line([(x, 244), (x, 268)], c, 2.5)
                g.dot(x, 250, 5, c)
                g.text(x2, 284, a, 16, c, "b", "mm")
                g.text(x2, 304, b, 15, c, "r", "mm")
        g.text(X0, 172, "January", 15, GREY, "m")
        g.text(X0 + 17 * k + 4, 172, "February", 15, GREY, "m")
        if hold:
            x = X0 + k * hold
            g.box(X0 + 1, 128, x - 1, 156, RED if warn else BLUE, r=5)
            g.text(x + 10, 142, "You hold it for %s" % ("today only" if hold <= 1 else "three trading days"), 17, RED if warn else BLUE, "b")
        if warn:
            g.text(X0, 346, "The results come out on Saturday. You cannot sell before Monday.", 18, RED, "b")
    f.say("events.py market --days 30", *[s for s in out["events-market"][1].split("\n")])
    f.beat(lambda g, t: stage(g, int(5 * t + .01), 0), "Put the known dates on one calendar", 2400, 11, 120)
    f.say("events.py check HDFCBANK --days 1", *row(out, "events-1", "Holding", "HDFCBANK", "Nothing on file"))
    f.beat(lambda g, t: stage(g, 5, ease(t)), "Buy and sell on Friday: no event on file", 2400, 5)
    f.say("events.py check HDFCBANK --days 3", *row(out, "events-3", "Holding", "HDFCBANK", "! Q3"))
    f.beat(lambda g, t: stage(g, 5, 1 + 4 * ease(t), t == 1), "Hold it three days and you sit through the results", 4200, 10)
    f.save("nse-events")


def diary(out):
    f = Film("/nse-diary", "Keeps your reasons and your record", REAL)
    why, wrong = "broke the morning range on double volume", "it falls back under the middle of the range"

    def page(g, a, b, c=0, d=0):
        g.box(X0, 122, 560, 372, "white", LINE, 1.5, 8)
        g.text(X0 + 22, 148, "RELIANCE, 31 December", 17, GREY)
        g.text(X0 + 22, 184, "Why I bought", 17, BLUE, "b")
        g.text(X0 + 22, 210, why[:int(len(why) * a + .01)], 18)
        if b:
            g.text(X0 + 22, 250, "What would prove me wrong", 17, BLUE, "b")
            g.text(X0 + 22, 276, wrong[:int(len(wrong) * b + .01)], 18)
        if d:
            g.text(X0 + 22, 316, "Lesson", 17, BLUE, "b")
            g.text(X0 + 22, 342, "a third of the loss was charges", 18)
        if c:
            g.box(590, 122, X1, 372, "white", LINE, 1.5, 8)
            g.text(612, 148, "What happened", 17, GREY)
            g.text(612, 190, "-₹219.98", 32, RED, "b")
            g.text(612, 226, "after ₹73.58 of charges", 16, GREY)
            g.text(612, 276, "1 trade so far", 20, INK, "b")
            g.text(612, 304, "Under 30 is “few”:", 17, AMBER, "b")
            g.text(612, 328, "luck decides, so do not", 16, GREY)
            g.text(612, 350, "change your rules yet", 16, GREY)
    f.say("diary.py write RELIANCE")
    f.beat(lambda g, t: page(g, t, 0), "Before you buy: say why", 700, 16, 70)
    f.beat(lambda g, t: page(g, 1, t), "And what would prove you wrong", 1000, 16, 70)
    f.say("diary.py import", out["diary-import"][1])
    f.beat(lambda g, t: page(g, 1, 1, 1), "After you sell: the result joins your note", 2000, 2)
    f.say('diary.py lesson 1 "a third of the loss was charges"', *row(out, "diary-lesson", "#1", "lesson"))
    f.beat(lambda g, t: page(g, 1, 1, 1, 1), "Add one lesson", 1700, 2)
    f.say("diary.py review --by hour", *row(out, "diary-review", "After charges", "09:00", '"few"'))
    f.beat(lambda g, t: page(g, 1, 1, 1, 1), "Later: see which hours, setups or stocks really pay", 3800, 2)
    f.save("nse-diary")


def portfolio(out):
    f = Film("/nse-portfolio", "Checks what you hold for longer", "Made-up holdings")
    rows = (("EXBANK", 34.1, "bank"), ("NIFTYBEES", 28.4, "fund"), ("EXFINANCE", 12.2, "bank"), ("EXSTEEL", 8.4, ""))
    k, x0 = 11.0, 190

    def stage(g, t, limit=0.0, sector=0.0):
        for i, (name, v, kind) in enumerate(rows):
            y, p = 146 + i * 42, part(t, i, 4) if t < 1 else 1
            g.text(x0 - 14, y, name, 16, INK, "m", "rm")
            over = limit == 1 and name == "EXBANK"
            g.box(x0, y - 13, x0 + v * k * p, y + 13, "#9DB9EA" if kind != "fund" else FAINT, r=3)
            if over:
                g.box(x0 + 20 * k, y - 13, x0 + v * k, y + 13, RED, r=3)
            if p > .9:
                s = "%.0f%%" % v + ("  over by 14 points" if over else "  a fund, already spread out" if kind == "fund" and limit == 1 else "")
                g.text(x0 + v * k + 12, y, s, 16, RED if over else INK if kind != "fund" else GREY, "b" if over else "m")
        if limit:
            x = x0 + 20 * k
            g.line([(x, 124), (x, 124 + 168 * ease(limit))], INK, 2)
            g.text(x + 6, 122, "limit for one stock: 20%", 14, INK, "b")
        if sector:
            y = 334
            a, b = 34.1 * k, 12.2 * k
            g.text(x0 - 14, y, "Banking", 16, INK, "b", "rm")
            g.box(x0, y - 15, x0 + (a + b) * ease(sector), y + 15, "#9DB9EA", r=3)
            if sector == 1:
                g.box(x0 + 35 * k, y - 15, x0 + a + b, y + 15, RED, r=3)
                g.line([(x0 + 35 * k, 308), (x0 + 35 * k, 360)], INK, 2)
                g.text(x0 + 35 * k - 8, 368, "limit for one sector: 35%", 14, INK, "b", "rm")
                g.text(x0 + a + b + 12, y, "46% in one sector", 16, RED, "b")
    f.say("portfolio.py check")
    f.beat(lambda g, t: stage(g, t), "How much of your money is in each holding?", 1200, 12)
    f.say("portfolio.py check", *row(out, "portfolio", "! EXBANK"))
    f.beat(lambda g, t: stage(g, 1, t), "One stock is too big a share", 2200)
    f.say("portfolio.py check", *row(out, "portfolio", "! EXBANK", "! Financial"))
    f.beat(lambda g, t: stage(g, 1, 1, t), "Two banks together are nearly half your money", 2400)
    f.say("portfolio.py check", *row(out, "portfolio", "If every stop", "~ No stop", "2 to look at"))
    f.beat(lambda g, t: stage(g, 1, 1, 1), "And what you lose if every stop is hit at once", 3400, 2)
    f.save("nse-portfolio")


def lab(out):
    f = Film("/nse-lab", "Tests a buying rule before you trust it", "40 made-up stocks: prices moved at random", True)
    rows = [r for r in demo.demo_years(8)["candles"]][430:610]
    close = [r[4] for r in rows]
    buys, last = [], -99
    for i in range(21, len(rows) - 20):
        if close[i] > max(r[2] for r in rows[i - 20:i]) and i > last + 20:
            buys.append(i)
            last = i
    names = ("Enough trades", "Profit after charges", "Beats the average stock", "The lead is not luck", "Both halves agree", "Beats random days")
    verdicts = [s.strip()[:2] == "ok" for s in out["lab"][1].split("\n") if s.startswith(("  ok ", "  NO "))]
    assert len(verdicts) == 6
    y = scale(min(close), max(close), 150, 350)

    def stage(g, t, marks=0.0, checks=0.0, stamp=0.0):
        g.text(X0, 126, "Rule: buy when the price makes a new 20-day high", 16, BLUE, "b")
        n = max(2, int(len(close) * t))
        g.line([(X0 + i * 2.75, y(v)) for i, v in enumerate(close[:n])], INK, 2)
        for j, i in enumerate(buys):
            if marks * len(buys) >= j + .9:
                x = X0 + i * 2.75
                g.poly([(x - 8, y(close[i]) + 26), (x + 8, y(close[i]) + 26), (x, y(close[i]) + 11)], GREEN)
        if checks:
            for i, (s, ok) in enumerate(zip(names, verdicts)):
                yy = 140 + i * 31
                if checks * 6.01 >= i + 1:
                    g.dot(590, yy, 12, PALE[GREEN if ok else RED])
                    (g.tick if ok else g.cross)(590, yy, r=5)
                    g.text(612, yy, s, 17, INK if ok else RED, "m")
        if stamp:
            g.stamp(688, 346, "FAIL", RED, stamp, 24)
    f.say("lab.py test --rule breakout")
    f.beat(lambda g, t: stage(g, t), "Take years of prices. These are pure chance, as a test", 600, 18, 70)
    f.beat(lambda g, t: stage(g, 1, t), "Buy each time the rule says so", 900, 6, 120)
    lines = [s for s in out["lab"][1].split("\n")]
    f.say("lab.py test --rule breakout", next(s for s in lines if "trades, 44% won" in s))
    f.beat(lambda g, t: stage(g, 1, 1, 0), "It even shows a small profit after charges. So is it good?", 2400, 2)
    f.say("lab.py test --rule breakout", *[s for s in lines if s.startswith(("  ok ", "  NO "))])
    f.beat(lambda g, t: stage(g, 1, 1, t), "Six checks. Every one has to pass", 1800, 7, 260)
    f.say("lab.py test --rule breakout", *row(out, "lab", "NO   better", "NO   beats random", "FAIL"))
    f.beat(lambda g, t: stage(g, 1, 1, 1, t), "Correct: these prices were random, so there was nothing to find", 3800, 3)
    f.save("nse-lab")


def flow(out):
    f = Film("One trade, start to finish", "Eight skills, in order", "Real RELIANCE prices, 31 December 2026. The news and the past days are examples")
    steps = (("scanner", "Find", "3 of 25 charts", BLUE, "scan-orb", "9:45 AM  RELIANCE", "Find a chart that fits a rule"),
             ("news", "Read", "the filings", BLUE, "news", "NSE filings", "Read what the company told the exchange"),
             ("entry", "Get in", "₹1,223.50", BLUE, "entry-hit", "TRIGGERED", "Wait for the bar that confirms it"),
             ("exit", "Get out", "₹1,219 or ₹1,232", BLUE, "exit", "Reward:risk", "Set the stop and the target first"),
             ("timemachine", "Odds", "27%, needs 43%", RED, "timemachine", "Strongly", "See the odds after charges. Bad here: we go on only to show the rest"),
             ("budget", "Size", "61 shares", BLUE, "budget", "Size:", "Let your max loss decide the size"),
             ("risk", "Check", "PASS", GREEN, "risk-pass", "PASS", "Check it against your limits"),
             ("broker", "Your yes", "-₹219.98", RED, "paper-update", "#1", "Say yes yourself. Then see the result, on paper"))

    def stage(g, n, t=1.0):
        for i, (name, verb, value, c, _, _, _) in enumerate(steps):
            x, y = X0 + (i % 4) * 229, 126 + (i // 4) * 134
            on, now = i < n, i == n - 1
            if i % 4 < 3:
                g.line([(x + 209, y + 54), (x + 226, y + 54)], BLUE if i < n - 1 else LINE, 3)
            g.box(x, y, x + 209, y + 108, "white" if on else PAPER, c if now else LINE, 3 if now else 1.5, 8)
            g.text(x + 16, y + 24, "/nse-" + name, 15, GREY if on else FAINT, "m")
            g.text(x + 16, y + 54, verb, 22, INK if on else FAINT, "b")
            if on:
                g.text(x + 16, y + 84, value, 18, c, "b")
    for i, s in enumerate(steps):
        cmd = out[s[4]][0].replace(" --write", "")
        line = [v for v in out[s[4]][1].split("\n") if v.strip().startswith(s[5])][0]
        f.say(cmd, line)
        f.beat(lambda g, t, i=i: stage(g, i + 1), "%d. %s" % (i + 1, s[6]), 1700 if i < 7 else 2200, 2)
    f.say("ticket.py paper-report", *row(out, "paper-report", "1 finished", "1 trades is"))
    f.beat(lambda g, t: stage(g, 8), "It lost, and we show it on purpose: a third of the loss was charges", 3800, 2)
    f.save("flow")


def icon(out=None):
    """The plugin's icon: two bars held under a line, and one that closes above it."""
    n, k = 1024, 4
    img = Image.new("RGB", (n * k, n * k), BLUE)
    d = ImageDraw.Draw(img)

    def bar(x, top, bottom, high, low, color, w=196):
        d.rounded_rectangle([(x - 21) * k, high * k, (x + 21) * k, low * k], 21 * k, color)
        d.rounded_rectangle([(x - w / 2) * k, top * k, (x + w / 2) * k, bottom * k], 34 * k, color)
    bar(232, 570, 770, 500, 850, "#A9C5F7")
    bar(497, 620, 810, 550, 880, "#A9C5F7")
    d.rounded_rectangle([134 * k, 396 * k, 628 * k, 438 * k], 21 * k, "#A9C5F7")
    bar(772, 214, 716, 130, 800, "#FFFFFF")
    path = os.path.join(demo.ROOT, ".claude-plugin", "icon.png")
    img.resize((n, n), Image.LANCZOS).save(path, optimize=True)
    print("icon           %d KB" % (os.path.getsize(path) // 1024))


ALL = dict(icon=icon, scanner=scanner, news=news, entry=entry, exit=exit_, timemachine=timemachine, budget=budget, risk=risk, broker=broker, alerts=alerts,
           analyst=analyst, insider=insider, events=events, diary=diary, portfolio=portfolio, lab=lab, flow=flow)

if __name__ == "__main__":
    os.makedirs(IMG, exist_ok=True)
    real = demo.collect()
    for k in sys.argv[1:] or ALL:
        ALL[k](real)
