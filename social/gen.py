#!/usr/bin/env python3
"""Tulpara Studio ortak gönderi üreticisi.

Kullanım:  python3 social/gen.py social/posts/<marka>/<id>.json
Çıktı:     <marka>/ig/<id>/<id>-1.jpg ... (1080x1350, Instagram dikey)

Marka renkleri ve logoları social/brands.json içindedir. Gönderi dosyası
yalnızca slaytların içeriğini tutar; görünüm markadan gelir.
Slayt türleri: hook, chat, verdict, list, quote, cta.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1350
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = "/usr/share/fonts/opentype/inter"


def font(weight, size):
    name = {"black": "InterDisplay-Black", "bold": "InterDisplay-Bold", "semi": "Inter-SemiBold",
            "med": "Inter-Medium", "reg": "Inter-Regular", "italic": "Inter-SemiBoldItalic"}[weight]
    return ImageFont.truetype(os.path.join(FONT_DIR, name + ".otf"), size)


def hexc(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
_emoji_cache = {}


def is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0xFE0F, 0x200D)


def tlen(draw, text, fnt):
    """Metin genişliği; emoji karakterleri font boyutu kadar sayılır."""
    w = 0
    for ch in text:
        if ord(ch) in (0xFE0F, 0x200D):
            continue
        w += fnt.size * 1.1 if is_emoji(ch) else draw.textlength(ch, font=fnt)
    return w


def draw_rich(im, draw, xy, text, fnt, fill):
    """Metni çizer; emojileri renkli emoji fontuyla yapıştırır."""
    x, y = xy
    buf = ""
    for ch in text + "\0":
        if ch == "\0" or is_emoji(ch):
            if buf:
                draw.text((x, y), buf, font=fnt, fill=fill)
                x += draw.textlength(buf, font=fnt)
                buf = ""
            if ch == "\0" or ord(ch) in (0xFE0F, 0x200D):
                continue
            key = (ch, fnt.size)
            if key not in _emoji_cache:
                ef = ImageFont.truetype(EMOJI_FONT, 109)
                e = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
                ImageDraw.Draw(e).text((0, 0), ch, font=ef, embedded_color=True)
                e = e.crop(e.getbbox() or (0, 0, 1, 1))
                sz = int(fnt.size * 0.95)
                e.thumbnail((sz, sz), Image.LANCZOS)
                _emoji_cache[key] = e
            e = _emoji_cache[key]
            im.alpha_composite(e, (int(x), int(y + fnt.size * 0.12)))
            x += fnt.size * 1.1
        else:
            buf += ch


def wrap(draw, text, fnt, maxw):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(" "), ""
        for w in words:
            t = (cur + " " + w).strip()
            if tlen(draw, t, fnt) <= maxw:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def text_block(draw, xy, text, fnt, fill, maxw, spacing=1.18, align="left"):
    x, y = xy
    lh = int(fnt.size * spacing)
    for ln in wrap(draw, text, fnt, maxw):
        lx = x if align == "left" else x + (maxw - draw.textlength(ln, font=fnt)) / 2
        draw.text((lx, y), ln, font=fnt, fill=fill)
        y += lh
    return y


def fit_font(draw, text, weight, maxw, maxh, start, minsize=40, spacing=1.12):
    s = start
    while s > minsize:
        f = font(weight, s)
        if len(wrap(draw, text, f, maxw)) * s * spacing <= maxh:
            return f
        s -= 4
    return font(weight, minsize)


class Brand:
    def __init__(self, cfg):
        self.c = cfg["colors"]
        self.name = cfg["name"]
        self.handle = cfg.get("handle", "")
        logo = os.path.join(ROOT, "social", "assets", cfg["logo"])
        self.logo = Image.open(logo).convert("RGBA")

    def bg(self):
        c = self.c
        im = Image.new("RGBA", (W, H), hexc(c["bg"]))
        glow = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
        g = ImageDraw.Draw(glow)
        g.ellipse((-60, -60, 170, 150), fill=hexc(c["accent2"], 120))
        g.ellipse((150, 210, 340, 400), fill=hexc(c["accent"], 110))
        glow = glow.filter(ImageFilter.GaussianBlur(40)).resize((W, H), Image.BILINEAR)
        im.alpha_composite(glow)
        return im

    def frame(self, im, idx, total):
        d = ImageDraw.Draw(im)
        lg = self.logo.copy()
        lg.thumbnail((64, 64))
        mask = Image.new("L", lg.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, lg.size[0] - 1, lg.size[1] - 1), 16, fill=255)
        im.paste(lg, (72, 64), mask)
        d.text((152, 76), self.name, font=font("semi", 34), fill=hexc(self.c["text"]))
        if total > 1:
            t = f"{idx}/{total}"
            f = font("med", 28)
            d.text((W - 72 - d.textlength(t, font=f), 82), t, font=f, fill=hexc(self.c["muted"]))
        if self.handle:
            f = font("med", 26)
            d.text((72, H - 92), self.handle, font=f, fill=hexc(self.c["muted"]))
        if idx < total:
            f = font("semi", 26)
            t = "swipe  →"
            d.text((W - 72 - d.textlength(t, font=f), H - 92), t, font=f, fill=hexc(self.c["accent"]))


def card(d, box, b, fill_key="card", r=36, outline=None):
    d.rounded_rectangle(box, r, fill=hexc(b.c[fill_key]), outline=hexc(outline) if outline else None,
                        width=3 if outline else 0)


def s_hook(im, d, b, s):
    y = 300
    if s.get("kicker"):
        f = font("semi", 34)
        d.text((72, y), s["kicker"].upper(), font=f, fill=hexc(b.c["accent"]))
        y += 80
    f = fit_font(d, s["title"], "black", W - 144, 560, 112)
    y = text_block(d, (72, y), s["title"], f, hexc(b.c["text"]), W - 144, 1.1)
    if s.get("sub"):
        text_block(d, (72, y + 40), s["sub"], font("med", 40), hexc(b.c["muted"]), W - 144, 1.3)


def s_chat(im, d, b, s):
    y = 220
    if s.get("title"):
        y = text_block(d, (72, y), s["title"], font("bold", 54), hexc(b.c["text"]), W - 144) + 40
    f = font("med", 40)
    for who, msg in s["messages"]:
        lines = wrap(d, msg, f, 640)
        bw = max(tlen(d, l, f) for l in lines) + 64
        bh = len(lines) * 52 + 44
        me = who == "me"
        x0 = W - 72 - bw if me else 72
        d.rounded_rectangle((x0, y, x0 + bw, y + bh), 34,
                            fill=hexc(b.c["accent"] if me else b.c["card"]))
        ty = y + 22
        for l in lines:
            draw_rich(im, d, (x0 + 32, ty), l, f, hexc("#ffffff" if me else b.c["text"]))
            ty += 52
        y += bh + 26
    if s.get("caption"):
        text_block(d, (72, y + 30), s["caption"], font("semi", 40), hexc(b.c["muted"]), W - 144, 1.3)


def s_verdict(im, d, b, s):
    y = 200
    d.text((72, y), s.get("label", "THE VERDICT").upper(), font=font("semi", 32), fill=hexc(b.c["accent"]))
    y += 70
    mets = s.get("metrics", [])
    if mets:
        n = len(mets)
        gap = 28
        cw = (W - 144 - gap * (n - 1)) // n
        for i, (name, val) in enumerate(mets):
            x = 72 + i * (cw + gap)
            card(d, (x, y, x + cw, y + 230), b)
            col = b.c["accent"] if i % 2 == 0 else b.c["accent2"]
            fv = font("black", 96)
            d.text((x + (cw - d.textlength(val, font=fv)) / 2, y + 36), val, font=fv, fill=hexc(col))
            fn = font("med", 32)
            d.text((x + (cw - d.textlength(name, font=fn)) / 2, y + 160), name, font=fn, fill=hexc(b.c["muted"]))
        y += 280
    card(d, (72, y, W - 72, y + 420), b, outline=b.c["accent"])
    fq = fit_font(d, s["quote"], "italic", W - 224, 340, 64, 36, 1.25)
    text_block(d, (112, y + 44), s["quote"], fq, hexc(b.c["text"]), W - 224, 1.25)
    if s.get("note"):
        text_block(d, (72, y + 470), s["note"], font("med", 36), hexc(b.c["muted"]), W - 144, 1.3)


def s_list(im, d, b, s):
    y = 200
    y = text_block(d, (72, y), s["title"], font("black", 66), hexc(b.c["text"]), W - 144, 1.1) + 40
    for i, it in enumerate(s["items"], s.get("start", 1)):
        head, body = (it if isinstance(it, list) else [it, ""])
        fh = font("bold", 44)
        hl = wrap(d, head, fh, W - 260)
        fb = font("reg", 34)
        bl = wrap(d, body, fb, W - 260) if body else []
        h = len(hl) * 54 + len(bl) * 44 + 56
        card(d, (72, y, W - 72, y + h), b)
        d.ellipse((104, y + 30, 164, y + 90), fill=hexc(b.c["accent"]))
        n = str(i)
        fn = font("black", 36)
        d.text((134 - d.textlength(n, font=fn) / 2, y + 38), n, font=fn, fill=hexc(b.c.get("on_accent", "#ffffff")))
        ty = y + 28
        for l in hl:
            d.text((196, ty), l, font=fh, fill=hexc(b.c["text"]))
            ty += 54
        for l in bl:
            d.text((196, ty), l, font=fb, fill=hexc(b.c["muted"]))
            ty += 44
        y += h + 22


def s_quote(im, d, b, s):
    f = fit_font(d, s["text"], "bold", W - 144, 700, 84)
    lines = wrap(d, s["text"], f, W - 144)
    th = len(lines) * f.size * 1.15
    y = (H - th) / 2 - 40
    text_block(d, (72, y), s["text"], f, hexc(b.c["text"]), W - 144, 1.15)
    if s.get("sub"):
        text_block(d, (72, y + th + 40), s["sub"], font("med", 40), hexc(b.c["accent"]), W - 144, 1.3)


def s_cta(im, d, b, s):
    lg = b.logo.copy()
    lg.thumbnail((300, 300))
    mask = Image.new("L", lg.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, lg.size[0] - 1, lg.size[1] - 1), 66, fill=255)
    im.paste(lg, ((W - lg.size[0]) // 2, 260), mask)
    y = 620
    f = fit_font(d, s["title"], "black", W - 144, 260, 84)
    y = text_block(d, (72, y), s["title"], f, hexc(b.c["text"]), W - 144, 1.1, "center") + 30
    if s.get("sub"):
        y = text_block(d, (72, y), s["sub"], font("med", 40), hexc(b.c["muted"]), W - 144, 1.3, "center") + 40
    if s.get("button"):
        fb = font("bold", 42)
        bw = d.textlength(s["button"], font=fb) + 120
        x0 = (W - bw) / 2
        d.rounded_rectangle((x0, y, x0 + bw, y + 110), 55, fill=hexc(b.c["accent"]))
        d.text((x0 + 60, y + 30), s["button"], font=fb, fill=hexc(b.c.get("on_accent", "#ffffff")))


KINDS = {"hook": s_hook, "chat": s_chat, "verdict": s_verdict, "list": s_list, "quote": s_quote, "cta": s_cta}


def render(post_path):
    post = json.load(open(post_path))
    brands = json.load(open(os.path.join(ROOT, "social", "brands.json")))
    b = Brand(brands[post["brand"]])
    out = os.path.join(ROOT, post["brand"], "ig", post["id"])
    os.makedirs(out, exist_ok=True)
    total = len(post["slides"])
    paths = []
    for i, s in enumerate(post["slides"], 1):
        im = b.bg()
        d = ImageDraw.Draw(im)
        KINDS[s["type"]](im, d, b, s)
        b.frame(im, i, total)
        p = os.path.join(out, f"{post['id']}-{i}.jpg")
        im.convert("RGB").save(p, quality=92)
        paths.append(p)
    return paths


if __name__ == "__main__":
    for p in sys.argv[1:]:
        for o in render(p):
            print(o)
