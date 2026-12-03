"""generateur_histoires.py - fabrique des Reels Instagram 9:16 en forme d'histoire, entièrement par code :
personnage animé (bras, gestes, frappe au clavier, appel), décor vivant, voix off, sous-titres animés mot à mot.
    pip install pillow imageio-ffmpeg edge-tts                          (edge-tts = belle voix neuronale gratuite, internet requis)
    python generateur_histoires.py histoires_jour1.json [dossier]            -> un .mp4 par histoire + legendes.txt
    python generateur_histoires.py histoires_jour1.json [dossier] apercu     -> une image par scène (sans voix)
    ajoutez  silencieux  pour fabriquer sans voix.  Voix : Edge (neuronale) > voix Windows > espeak."""
import array, asyncio, hashlib, json, math, os, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SR = 720, 1280, 24, 44100
BRASS, INK, SKIN, SUIT, WOOD = (217, 176, 97), (20, 42, 48), (240, 196, 160), (36, 58, 92), (112, 78, 52)
HAIR = {"julien": (45, 32, 28), "sophie": (120, 62, 36)}
SKY = {"dark": ((20, 52, 58), (6, 18, 22)), "day": ((47, 111, 120), (21, 59, 66)), "night": ((11, 26, 46), (22, 40, 63)), "end": ((217, 176, 97), (20, 42, 48))}
CONF = ((217, 176, 97), (110, 230, 150), (255, 255, 255), (240, 120, 100), (120, 190, 250))
_F, _B = {}, {}
try:
    import imageio_ffmpeg; EXE = imageio_ffmpeg.get_ffmpeg_exe()
except Exception: EXE = "ffmpeg"


def font(n):
    if n not in _F:
        for p in ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf"):
            if os.path.exists(p): _F[n] = ImageFont.truetype(p, n); break
        else: _F[n] = ImageFont.load_default(n)
    return _F[n]


def bg(k):
    if k not in _B:
        a, b = SKY[k]; im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
        for y in range(H): d.line([(0, y), (W, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * y / H) for i in range(3)))
        _B[k] = im
    return _B[k].copy()


def fit(text, size, maxw):
    """Police la plus grande (jusqu'à `size`) qui tient dans `maxw` pixels."""
    m = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    while size > 18 and m.textlength(text, font=font(size)) > maxw: size -= 2
    return font(size)


def center(d, x, y, text, f, fill):
    d.text((x - d.textlength(text, font=f) / 2, y), text, font=f, fill=fill)


class Shift:
    """Décale tout le dessin vers le bas : décor et personnage restent groupés au bas de l'écran."""
    def __init__(self, d, dy): self.d, self.dy = d, dy

    def __getattr__(self, name):
        f = getattr(self.d, name)

        def call(*a, **k):
            if a and isinstance(a[0], (tuple, list)):
                g = a[0]
                if len(g) == 4 and not isinstance(g[0], (tuple, list)): g = (g[0], g[1] + self.dy, g[2], g[3] + self.dy)
                elif len(g) == 2 and not isinstance(g[0], (tuple, list)): g = (g[0], g[1] + self.dy)
                else: g = [(x, y + self.dy) for x, y in g]
                a = (g,) + a[1:]
            return f(*a, **k)
        return call


# ------------------------------------------------------------------ personnage
def limb(d, a, b, side):
    mx, my = (a[0] + b[0]) / 2 + side * 36, (a[1] + b[1]) / 2 + 30
    d.line([a, (mx, my), b], fill=SUIT, width=48, joint="curve"); d.ellipse((b[0] - 27, b[1] - 27, b[0] + 27, b[1] + 27), fill=SKIN)


def hands(face, spec, cx, cy, t):
    if "phone" in spec: return (cx - 135, 902), (cx + 128, cy + 8)
    if "laptop" in spec and face in ("tired", "happy", "think"):
        s = 9 if face == "happy" else 4; return (cx - 120, 902), (545 + 22 * math.sin(t * 2.2), 884 + 9 * abs(math.sin(t * s)))
    j = 5 * math.sin(t * 25); w = 18 * math.sin(t * 7)
    return {"panic": ((cx - 122 + j, cy - 40), (cx + 122 - j, cy - 40)), "think": ((cx - 135, 902), (cx + 36, cy + 92)), "tired": ((cx - 100, cy + 66), (cx + 135, 902)),
            "happy": ((cx - 195, cy - 40 + w), (cx + 195, cy - 40 - w)), "proud": ((cx - 205, cy - 125 + w), (cx + 205, cy - 125 - w))}.get(face, ((cx - 135, 902), (cx + 135, 902)))


def person(d, who, face, spec, t):
    cx = 360 + (3 * math.sin(t * 30) if face == "panic" else 0); cy = 640 + 7 * math.sin(t * 3.5) - (abs(math.sin(t * 5)) * 12 if face in ("happy", "proud") else 0); hair = HAIR[who]
    if who == "sophie": d.rounded_rectangle((cx - 128, cy - 125, cx + 128, cy + 200), 60, fill=hair)
    else: d.ellipse((cx - 116, cy - 138, cx + 116, cy + 10), fill=hair)
    d.rounded_rectangle((cx - 175, cy + 110, cx + 175, cy + 520), 50, fill=SUIT); d.polygon([(cx - 45, cy + 105), (cx + 45, cy + 105), (cx, cy + 190)], fill=(250, 250, 250)); d.polygon([(cx - 12, cy + 150), (cx + 12, cy + 150), (cx + 8, cy + 250), (cx - 8, cy + 250)], fill=(168, 50, 50))
    d.rectangle((cx - 32, cy + 70, cx + 32, cy + 125), fill=(220, 172, 138)); d.ellipse((cx - 105, cy - 108, cx + 105, cy + 100), fill=SKIN); d.pieslice((cx - 108, cy - 114, cx + 108, cy + 40), 180, 360, fill=hair)
    blink = (t % 3.4) < 0.14
    for s in (-1, 1):
        ex = cx + s * 42
        if blink or face in ("tired", "happy", "proud"):
            if face in ("happy", "proud") and not blink: d.arc((ex - 16, cy - 20, ex + 16, cy + 12), 200, 340, fill=(30, 20, 20), width=6)
            else: d.line([(ex - 15, cy - 2), (ex + 15, cy - 2)], fill=(30, 20, 20), width=6)
        else:
            r = 20 if face == "panic" else 15; d.ellipse((ex - r, cy - 8 - r, ex + r, cy - 8 + r), fill=(255, 255, 255), outline=(30, 20, 20), width=3); d.ellipse((ex - 7 + 4 * math.sin(t), cy - 15, ex + 7 + 4 * math.sin(t), cy - 1), fill=(30, 20, 20))
        dy = {"panic": -34, "think": -30 if s > 0 else -22, "tired": -22}.get(face, -30); k = 8 * s if face in ("panic", "tired") else 0
        d.line([(ex - 20, cy + dy + k), (ex + 20, cy + dy - k)], fill=hair, width=7)
    if face in ("happy", "proud"): d.chord((cx - 45, cy + 20, cx + 45, cy + 80), 0, 180, fill=(150, 40, 50), outline=(90, 20, 30))
    elif face == "panic": d.ellipse((cx - 22, cy + 38, cx + 22, cy + 80 + 6 * math.sin(t * 20)), fill=(120, 30, 40))
    else: d.line([(cx - 28, cy + 56), (cx + 28, cy + 56 + (6 if face == "tired" else -4))], fill=(120, 40, 40), width=6)
    lh, rh = hands(face, spec, cx, cy, t); limb(d, (cx - 150, cy + 150), lh, -1); limb(d, (cx + 150, cy + 150), rh, 1)
    if "phone" in spec:
        d.rounded_rectangle((cx + 110, cy - 50, cx + 152, cy + 40), 8, fill=(25, 28, 32))
        for i in range(3): d.arc((cx + 150 + i * 16, cy - 20 - i * 12, cx + 176 + i * 22, cy + 10 + i * 12), -50, 50, fill=BRASS if int(t * 4) % 3 == i else (120, 150, 156), width=4)
    if face == "panic": d.polygon([(cx + 120, cy - 60 + 8 * (t % 1)), (cx + 108, cy - 28 + 8 * (t % 1)), (cx + 132, cy - 28 + 8 * (t % 1))], fill=(110, 190, 240))
    if face == "tired": center(d, cx - 160, cy - 150 - 8 * math.sin(t * 2), "Zzz", font(54), (200, 210, 240))
    if face == "proud":
        for a, (x, y) in enumerate(((-150, -90), (150, -60), (-130, 40))): center(d, cx + x, cy + y + 6 * math.sin(t * 4 + a), "+", font(60), BRASS)


# ------------------------------------------------------------------ décor animé
def props(d, spec, t, loc):
    for p in spec.split("|"):
        n, _, a = p.partition(":")
        if n == "clock":
            h, m = (int(x) for x in a.split(":")); tot = h * 60 + m + int(loc * 5); h, m = (tot // 60) % 24, tot % 60
            d.ellipse((530, 440, 670, 580), fill=(250, 248, 240), outline=(30, 30, 30), width=6); cx, cy = 600, 510
            for ang, ln, w in (((h % 12 + m / 60) * 30, 38, 7), (m * 6, 55, 4)):
                r = math.radians(ang - 90); d.line([(cx, cy), (cx + ln * math.cos(r), cy + ln * math.sin(r))], fill=(30, 30, 30), width=w)
            center(d, 600, 590, f"{h}:{m:02d}", font(30), (255, 255, 255))
        elif n == "papers":
            c = int(a)
            for i in range(c):
                x, y = 40 + (i % 3) * 8, 885 - i * 13; d.rectangle((x, y - 10, x + 190, y + 4), fill=(250, 250, 250), outline=(190, 190, 190)); d.line([(x + 14, y - 4), (x + 120, y - 4)], fill=(170, 170, 170), width=2)
            if c >= 8:
                for i in range(3):
                    fx, fy = 80 + i * 55 + 20 * math.sin(t * 2 + i), 620 - 70 * ((t * .6 + i / 3) % 1); d.polygon([(fx, fy), (fx + 46, fy - 8), (fx + 52, fy + 22), (fx + 6, fy + 30)], fill=(250, 250, 250))
        elif n.startswith("laptop"):
            on = n == "laptop_on"; d.rectangle((425, 740, 695, 890), fill=(30, 34, 40)); d.rectangle((437, 752, 683, 878), fill=(14, 70, 78) if on else (60, 66, 74)); d.rectangle((405, 890, 715, 912), fill=(150, 154, 160))
            if on:
                center(d, 560, 770, "ImmoStudio", font(30), BRASS); pr = min(1, loc / 0.5)
                pts = [(500, 830), (540, 862), (620, 790)]; q = min(1, pr * 2); d.line([pts[0], (pts[0][0] + 40 * q, pts[0][1] + 32 * q)], fill=(110, 230, 150), width=14)
                if pr > .5: q = (pr - .5) * 2; d.line([pts[1], (pts[1][0] + 80 * q, pts[1][1] - 72 * q)], fill=(110, 230, 150), width=14)
                if pr >= 1:
                    for i, (sx, sy) in enumerate(((445, 745), (680, 740), (690, 880), (430, 880))): center(d, sx, sy - 16 + 5 * math.sin(t * 8 + i), "+", font(34), (255, 255, 255))
            else:
                for k in range(4): d.line([(455, 775 + k * 24), (500 + ((t * 70 + k * 40) % 90), 775 + k * 24)], fill=(110, 116, 124), width=4)
        elif n == "coffee":
            d.rectangle((300, 850, 360, 905), fill=(250, 250, 250)); d.arc((345, 860, 385, 895), 270, 90, fill=(250, 250, 250), width=7)
            for k in range(2): d.line([(318 + k * 22, 836 - 6 * math.sin(t * 4 + k)), (322 + k * 22 + 4 * math.sin(t * 3), 806)], fill=(230, 230, 230), width=4)
        elif n in ("house", "sold"):
            d.rectangle((70, 480, 190, 570), fill=(236, 226, 205)); d.polygon([(55, 482), (130, 410), (205, 482)], fill=(168, 70, 52)); d.rectangle((115, 520, 145, 570), fill=WOOD)
            for x in (82, 160): d.rectangle((x, 494, x + 22, 516), fill=(250, 220, 120) if int(t * 2) % 2 or n == "sold" else (120, 140, 150))
            if n == "sold":
                s = 1 + max(0, 1 - loc / 0.35) * 1.3; w, h = 90 * s, 28 * s; d.rectangle((130 - w, 470 - h, 130 + w, 470 + h), fill=(200, 40, 40)); center(d, 130, 470 - 22 * s, "VENDU", font(int(38 * s)), (255, 255, 255))
        elif n == "calc":
            d.rounded_rectangle((40, 760, 190, 905), 10, fill=(70, 74, 80)); d.rectangle((52, 772, 178, 800), fill=(150, 220, 170))
            for r in range(3):
                for c in range(3): d.rectangle((55 + c * 42, 812 + r * 30, 85 + c * 42, 835 + r * 30), fill=(210, 212, 216) if int(t * 5) % 9 != r * 3 + c else BRASS)
        elif n == "qmark":
            center(d, 560, 330 + 10 * math.sin(t * 3), "?", font(150), BRASS)


# ------------------------------------------------------------------ sous-titres animés mot à mot
def subs(im, words, loc, size=62):
    d = ImageDraw.Draw(im); f = font(size); sp = d.textlength(" ", font=f); lines, cur = [], []
    for i, (w, a, b) in enumerate(words):
        wl = d.textlength(w, font=f)
        if cur and sum(x[2] for x in cur) + sp * len(cur) + wl > 620: lines.append(cur); cur = []
        cur.append((i, w, wl))
    lines.append(cur); rise = 34 * max(0, 1 - loc / 0.3) if loc > -9 else 0; y = 70 + rise
    for ln in lines:
        x = 360 - (sum(c[2] for c in ln) + sp * (len(ln) - 1)) / 2
        for i, w, wl in ln:
            a, b = words[i][1], words[i][2]; on = a <= loc < b + .04; col = BRASS if on else (255, 255, 255) if loc >= b else (150, 175, 182)
            s = 1 + .3 * max(0, 1 - (loc - a) / .16) if loc >= a else 1
            d.text((x + wl / 2, y + size / 2), w, font=font(int(size * s)), fill=col, anchor="mm", stroke_width=8, stroke_fill=(8, 24, 28)); x += wl + sp
        y += size + 22
    return im


def endcard(story, t, loc, code, site):
    im = bg("dark").convert("RGBA"); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
    for i, (x, y, r) in enumerate(((120, 250, 300), (620, 700, 340), (360, 1050, 280))): o.ellipse((x - r + 30 * math.sin(t + i), y - r + 24 * math.cos(t * .8 + i), x + r, y + r), fill=(217, 176, 97, 34))
    for i in range(26): o.ellipse(((i * 83) % W, (900 - (loc * 40 + i * 71) % 900), (i * 83) % W + 8 + i % 5 * 3, (900 - (loc * 40 + i * 71) % 900) + 8 + i % 5 * 3), fill=(255, 235, 190, 90))
    im = Image.alpha_composite(im, ov).convert("RGB"); d = ImageDraw.Draw(im); pop = 1 + .35 * max(0, 1 - loc / .5)
    d.text((360, 150), "ImmoStudio", font=fit("ImmoStudio", int(96 * pop), 660), fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(8, 24, 28))
    center(d, 360, 222, "Annonces, estimations, argumentaires", fit("Annonces, estimations, argumentaires", 32, 640), (200, 214, 214)); center(d, 360, 262, "en quelques secondes", fit("en quelques secondes", 32, 640), (200, 214, 214))
    fin = story.get("fin"); txt = f"100 % GRATUIT jusqu'au {fin}" if fin else "Essai gratuit"; rb = (40, 320, 680, 396)
    d.rounded_rectangle(rb, 38, fill=BRASS); center(d, 360, 335, txt, fit(txt, 40, 590), INK); sx = rb[0] - 80 + (loc * 420) % 900
    if rb[0] - 40 < sx < rb[2]: d.polygon([(sx, rb[1] + 6), (sx + 34, rb[1] + 6), (sx + 14, rb[3] - 6), (sx - 20, rb[3] - 6)], fill=(255, 244, 214))
    d.rounded_rectangle((50, 440, 670, 930), 30, fill=(246, 248, 249)); d.rounded_rectangle((50, 440, 670, 500), 30, fill=(52, 62, 68)); d.rectangle((50, 470, 670, 500), fill=(52, 62, 68))
    for i, c in enumerate(((240, 90, 80), (240, 190, 70), (90, 200, 110))): d.ellipse((74 + i * 30, 462, 90 + i * 30, 478), fill=c)
    d.rounded_rectangle((190, 456, 640, 488), 16, fill=(236, 240, 242)); center(d, 415, 458, site, font(26), INK)
    center(d, 360, 530, "Entrez votre code d'accès", font(32), INK); d.rounded_rectangle((100, 585, 620, 660), 16, fill=(255, 255, 255), outline=(150, 160, 165), width=3)
    typed = code[:max(0, min(len(code), int((loc - .9) * 8)))]; d.text((130, 622), typed + ("|" if int(t * 2) % 2 and loc < 3.2 else ""), font=font(40), fill=INK, anchor="lm")
    bx = (210, 700, 510, 775); press = 3.0 < loc < 3.25; d.rounded_rectangle(bx, 38, fill=(14, 70, 78) if press else INK); center(d, 360, 722, "Entrer", font(36), BRASS if loc > 2.6 else (255, 255, 255))
    if loc > 1.9:
        q = min(1, (loc - 1.9) / 1.1); cx_, cy_ = 600 + (360 - 600) * q, 880 + (748 - 880) * q; d.polygon([(cx_, cy_), (cx_ + 4, cy_ + 34), (cx_ + 13, cy_ + 26), (cx_ + 22, cy_ + 44), (cx_ + 29, cy_ + 40), (cx_ + 20, cy_ + 23), (cx_ + 32, cy_ + 20)], fill=(20, 20, 20), outline=(255, 255, 255))
    if 3.0 < loc < 3.6: r = (loc - 3.0) * 160; d.ellipse((360 - r, 738 - r, 360 + r, 738 + r), outline=BRASS, width=5)
    if loc > 3.5:
        q = min(1, (loc - 3.5) / .4); y0 = 800 + 60 * (1 - q); d.rounded_rectangle((90, y0, 630, y0 + 118), 20, fill=(255, 255, 255), outline=BRASS, width=4)
        d.ellipse((112, y0 + 28, 160, y0 + 76), fill=(90, 200, 120)); d.line([(124, y0 + 52), (134, y0 + 62), (150, y0 + 40)], fill=(255, 255, 255), width=6); d.text((184, y0 + 34), "Annonce prête", font=font(34), fill=INK, anchor="lm")
        for i in range(3): d.rounded_rectangle((184, y0 + 62 + i * 16, 184 + min(1, max(0, (loc - 3.9 - i * .25) * 2)) * (380 - i * 60), y0 + 70 + i * 16), 4, fill=(190, 200, 205))
        for i in range(30): x, y = (i * 61 + 14 * math.sin(t * 3 + i)) % W, 380 + ((loc - 3.5) * 260 + i * 53) % 560; d.rectangle((x, y, x + 10, y + 15), fill=CONF[i % 5])
    pulse = 1 + .04 * math.sin(t * 6); d.text((360, 985), site, font=fit(site, int(70 * pulse), 600), fill=BRASS, anchor="mm", stroke_width=5, stroke_fill=(8, 24, 28)); center(d, 360, 1028, "lien en bio · sans inscription", font(32), (230, 236, 236))
    return im


def scene(story, k, t, loc, L, item, code, site):
    beats = story["beats"]
    if k >= len(beats): return endcard(story, t, loc, code, site)
    face, spec, text = beats[k]; hook = "hook" in spec.split("|"); im = bg("night" if "night" in spec else "day"); d = ImageDraw.Draw(im); ds = Shift(d, 160)
    rest = "|".join(p for p in spec.split("|") if p not in ("night", "day", "phone", "hook")) or "x"
    ds.rectangle((0, 900, W, H), fill=WOOD); ds.rectangle((0, 900, W, 916), fill=(150, 108, 74))
    person(ds, story["who"], face, spec, t); ds.rectangle((0, 900, W, H), fill=WOOD); ds.rectangle((0, 900, W, 916), fill=(150, 108, 74)); props(ds, rest, t, loc)
    if face == "proud":
        for i in range(24): x, y = (i * 97 + 20 * math.sin(t * 2 + i)) % W, (loc * 220 + i * 61) % 720 + 330; d.rectangle((x, y, x + 11, y + 16), fill=CONF[i % 5])
    zm = 1 + 0.045 * loc / L + (0.14 if hook else 0.07) * max(0, 1 - loc / 0.22); bw, bh = W / zm, H / zm; x0, y0 = (W - bw) / 2, (H - bh) * .85
    im = im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh))
    if loc < 0.12: im = Image.blend(im, Image.new("RGB", (W, H), (255, 255, 255)), 0.5 * (1 - loc / 0.12))
    return subs(im, item["words"], loc - 0.25, 78 if hook else 62)


# ------------------------------------------------------------------ voix off
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def music(total):
    fr = lambda n: 440 * 2 ** ((12 * (int(n[1]) + 1) + NOTE[n[0]] - 69) / 12)
    prog = (("C3", ("C4", "E4", "G4")), ("G3", ("B3", "D4", "G4")), ("A3", ("C4", "E4", "A4")), ("F3", ("A3", "C4", "F4")))
    out = array.array("f", [0.0]) * int((total + 0.5) * SR); step = 60 / 104 / 2; cache = {}

    def place(n, dur, vol, at):
        if (n, dur) not in cache:
            f = fr(n); cache[(n, dur)] = [vol * (math.sin(6.2832 * f * i / SR) * math.exp(-4.5 * i / SR) + .3 * math.sin(12.5664 * f * i / SR) * math.exp(-7 * i / SR)) for i in range(int(dur * SR))]
        off = int(at * SR); w = cache[(n, dur)]
        for j in range(min(len(w), len(out) - off)): out[off + j] += w[j]
    i = 0
    while i * step < total:
        bar, pos = divmod(i, 8); bass, arp = prog[bar % 4]
        if pos == 0: place(bass, 1.3, .45, i * step)
        place(arp[(0, 1, 2, 1, 0, 1, 2, 1)[pos]], .75, .3, i * step); i += 1
    return out


def audio_len(path):
    for l in subprocess.run([EXE, "-hide_banner", "-i", path], capture_output=True, text=True).stderr.splitlines():
        if "Duration:" in l:
            h, m, s = l.split("Duration:")[1].split(",")[0].strip().split(":"); return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def speak(text, base, voice, rate):
    """(fichier audio, [(mot, début, fin)]) : voix neuronale Edge, sinon voix Windows, sinon espeak ; (None, None) si rien."""
    try:
        import edge_tts

        async def go():
            try: com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
            except TypeError: com = edge_tts.Communicate(text, voice, rate=rate)
            audio, words = bytearray(), []
            async for ch in com.stream():
                if ch["type"] == "audio": audio.extend(ch["data"])
                elif ch["type"] == "WordBoundary": words.append((ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7))
            return bytes(audio), words
        audio, words = asyncio.run(go())
        if audio: open(base + ".mp3", "wb").write(audio); return base + ".mp3", words or None
    except Exception: pass
    try:
        if os.name == "nt":
            ps = ("Add-Type -AssemblyName System.Speech;$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;try{$s.SelectVoiceByHints('NotSet',[System.Speech.Synthesis.VoiceAge]'NotSet',0,[Globalization.CultureInfo]'fr-FR')}catch{};"
                  f"$s.SetOutputToWaveFile('{base}.wav');$s.Speak('{text.replace(chr(39), chr(39) * 2)}');$s.Dispose()")
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=90, creationflags=0x08000000)
        else: subprocess.run(["espeak-ng", "-v", "fr", "-s", "155", "-w", base + ".wav", text], capture_output=True, timeout=60)
        if os.path.exists(base + ".wav") and os.path.getsize(base + ".wav") > 1000: return base + ".wav", None
    except Exception: pass
    return None, None


def word_times(text, tts_words, dur):
    ws = text.split()
    if tts_words:
        n = len(tts_words); return [(w, tts_words[min(n - 1, round(i * (n - 1) / max(1, len(ws) - 1)))][1], tts_words[min(n - 1, round(i * (n - 1) / max(1, len(ws) - 1)))][2]) for i, w in enumerate(ws)]
    tot = sum(len(w) + 2 for w in ws); out, t = [], 0.0
    for w in ws: out.append((w, t, t + dur * (len(w) + 2) / tot)); t += dur * (len(w) + 2) / tot
    return out


def timeline(story, code, site, voice, rate, work):
    texts = [b[2] for b in story["beats"]] + [story.get("cta") or f"Essayez ImmoStudio gratuitement. Le code : {code}. Sur immo studio point pro, lien en bio."]; items = []
    for k, tx in enumerate(texts):
        a = w = None
        if voice: a, w = speak(tx, os.path.join(work, hashlib.md5(f"{voice}{rate}{tx}".encode()).hexdigest()[:14]), voice, rate)
        d = audio_len(a) if a else len(tx.split()) / 3.2
        items.append({"audio": a, "d": d, "words": word_times(tx, w, d) if k < len(texts) - 1 else None})
    return items


def render(story, code, site, out, voice, rate, work, preview=None):
    tl = timeline(story, code, site, voice, rate, work); L = [max(2.6, x["d"] + 0.7) for x in tl[:-1]] + [max(6.0, tl[-1]["d"] + 1.2)]
    starts = [sum(L[:i]) for i in range(len(L))]; total = sum(L)
    if preview:
        for k in range(len(L)): scene(story, k, starts[k] + 1.6, 1.6, L[k], tl[k], code, site).save(f"{preview}/apercu_{story['id']}_{k + 1}.png")
        return
    tmp = out + ".tmp.mp4"
    ff = subprocess.Popen([EXE, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    k = 0
    for i in range(int(total * FPS)):
        t = i / FPS
        while k + 1 < len(L) and t >= starts[k + 1]: k += 1
        ff.stdin.write(scene(story, k, t, t - starts[k], L[k], tl[k], code, site).tobytes())
    ff.stdin.close(); ff.wait()
    buf = array.array("h", [0]) * int((total + 0.5) * SR)
    for k, x in enumerate(tl):
        if not x["audio"]: continue
        pcm = array.array("h"); pcm.frombytes(subprocess.run([EXE, "-v", "error", "-i", x["audio"], "-f", "s16le", "-ar", str(SR), "-ac", "1", "-"], capture_output=True).stdout)
        off = int((starts[k] + 0.25) * SR); n = min(len(pcm), len(buf) - off); buf[off:off + n] = pcm[:n]
    mus, gain = music(total), (0.14 if voice else 0.5)
    for i in range(len(buf)):
        tt = i / SR; v = buf[i] + int(gain * 32767 * mus[i] * min(1, tt / 1.0, max(0, (total - tt) / 1.2))); buf[i] = max(-32767, min(32767, v))
    wav = out + ".voix.wav"; w = wave.open(wav, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(buf.tobytes()); w.close()
    subprocess.run([EXE, "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out])
    os.remove(tmp); os.remove(wav)


if __name__ == "__main__":
    data = json.load(open(sys.argv[1], encoding="utf-8")); out = next((a for a in sys.argv[2:] if a not in ("apercu", "silencieux")), "reels"); os.makedirs(out, exist_ok=True)
    work = os.path.join(out, "_voix"); os.makedirs(work, exist_ok=True); prev = out if "apercu" in sys.argv else None
    voice = None if prev or "silencieux" in sys.argv else data.get("voix", "fr-FR-DeniseNeural"); rate = data.get("vitesse", "+8%"); code, site, caps = data["code"], data["site"], []; fin = data.get("fin")
    offre = (f"Tout est gratuit jusqu'au {fin} avec le code {code} sur {site} (lien en bio, sans inscription)." if fin else f"Essayez ImmoStudio gratuitement : code {code} sur {site} (lien en bio, sans inscription).")
    for i, s in enumerate(data["stories"], 1):
        s["fin"] = fin; name = f"{i:02d}_{s['id']}"; print("→", name, flush=True); render(s, code, site, os.path.join(out, name + ".mp4"), voice, rate, work, prev)
        caps.append(f"=== {name}.mp4 ===\n{s['hook']}\n\n{offre}\n\n#immobilier #agentimmobilier #mandataire #immostudio\n")
    if not prev: open(os.path.join(out, "legendes.txt"), "w", encoding="utf-8").write("\n".join(caps))
    if voice and not any(f.endswith((".mp3", ".wav")) for f in os.listdir(work)): print("ATTENTION : aucune voix disponible, vidéos sans voix. Installez la voix : pip install edge-tts")
