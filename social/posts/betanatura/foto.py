#!/usr/bin/env python3
"""BetaNatura: gen.py'ye "foto" slaytı ekler (var olan ürün görselini kart içinde gösterir).

Kullanım: python3 social/posts/betanatura/foto.py social/posts/betanatura/<id>.json
Slayt: {"type":"foto","image":"betanatura/ig/bn6/bn6-2.jpg","crop":[x0,y0,x1,y1]?,"title":"...","sub":"..."?}
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import gen
from PIL import Image, ImageDraw


def s_foto(im, d, b, s):
    p = Image.open(os.path.join(gen.ROOT, s["image"])).convert("RGB")
    if s.get("crop"):
        p = p.crop(tuple(s["crop"]))
    w = gen.W - 144
    h = round(p.height * w / p.width)
    if h > 760:  # yüksek görsel: oranı koru, ortala
        w, h = round(w * 760 / h), 760
    p = p.resize((w, h), Image.LANCZOS)
    m = Image.new("L", p.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 36, fill=255)
    im.paste(p, ((gen.W - w) // 2, 170), m)
    y = 170 + h + 50
    f = gen.fit_font(d, s["title"], "black", gen.W - 144, 1180 - y - (110 if s.get("sub") else 0), 92)
    y = gen.text_block(d, (72, y), s["title"], f, gen.hexc(b.c["text"]), gen.W - 144, 1.1)
    if s.get("sub"):
        gen.text_block(d, (72, y + 18), s["sub"], gen.font("med", 36), gen.hexc(b.c["muted"]), gen.W - 144, 1.3)


gen.KINDS["foto"] = s_foto
if __name__ == "__main__":
    for a in sys.argv[1:]:
        print("\n".join(gen.render(a)))
