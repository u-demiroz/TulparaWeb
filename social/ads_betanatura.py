"""BetaNatura Meta reklam görselleri (1:1 ve 9:16)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from gen import font, wrap, hexc
SRC = sys.argv[1]  # Beta Natura klasörü
OUT = "betanatura/ads"
bottle = Image.open(os.path.join(SRC, "BetaNatura Deliverables/Listing Images/img-1-1.png")).convert("RGB")
logo = Image.open(os.path.join(SRC, "logo02.jpg")).convert("RGB")
TEAL, DARK, YEL, CREAM = "#0f5f63", "#0c2f33", "#e6df4f", "#ffffff"

def bottle_img(h):
    b = bottle.crop((300, 60, 1930, 2200))
    w = int(b.width * h / b.height)
    return b.resize((w, h), Image.LANCZOS)

def chips(d, x, y, items, w):
    for big, small in items:
        d.rounded_rectangle((x, y, x + w, y + 120), 26, fill=hexc(DARK))
        d.text((x + 30, y + 16), big, font=font("black", 50), fill=hexc(YEL))
        d.text((x + 30, y + 76), small, font=font("med", 28), fill=hexc("#ffffff"))
        y += 140
    return y

def make(kind, W, H, name):
    im = Image.new("RGB", (W, H), hexc(CREAM)[:3])
    d = ImageDraw.Draw(im)
    lg = logo.copy(); lg.thumbnail((300, 80)); im.paste(lg, (60, 60))
    tall = H > W
    bh = int(H * (0.5 if tall else 0.6))
    b = bottle_img(bh)
    bx = (W - b.width) // 2 if tall else W - b.width - 30
    by = H - bh - (140 if tall else 130)
    im.paste(b, (bx, by))
    tw = W - 120 if tall else 560
    y = 190 if not tall else 220
    if kind == "dose":
        title, sub = "900 mg.\nPrinted on the label.", "Berberine and 5 billion CFU probiotics per 3-capsule serving.*"
    else:
        title, sub = "Berberine, with gut support built in.", "Probiotics and prebiotic fiber in one daily routine.*"
    f = font("black", 64 if not tall else 92)
    for ln in wrap(d, title, f, tw):
        d.text((60, y), ln, font=f, fill=hexc(DARK)); y += int(f.size * 1.08)
    y += 24
    fs = font("med", 30 if not tall else 40)
    for ln in wrap(d, sub, fs, tw):
        d.text((60, y), ln, font=fs, fill=hexc(TEAL)); y += int(fs.size * 1.3)
    if not tall:
        chips(d, 60, max(y + 30, by),  [("900 mg", "Berberine HCL"), ("5 Billion", "CFU probiotics"), ("9-in-1", "Synbiotic formula")] if kind == "dose" else
              [("5 Billion", "CFU probiotics"), ("Prebiotic", "Inulin + FOS"), ("900 mg", "Berberine HCL")], 400)
    fd = font("reg", 20 if not tall else 24)
    disc = "*These statements have not been evaluated by the Food and Drug Administration. This product is not intended to diagnose, treat, cure, or prevent any disease."
    yy = H - (70 if not tall else 90)
    for ln in wrap(d, disc, fd, W - 120)[:2]:
        d.text((60, yy), ln, font=fd, fill=hexc("#6b7a78")); yy += 28
    im.save(os.path.join(OUT, name), quality=93)

os.makedirs(OUT, exist_ok=True)
for k in ("dose", "synbiotic"):
    make(k, 1080, 1080, f"ad-{k}-1x1.jpg")
    make(k, 1080, 1920, f"ad-{k}-9x16.jpg")
f = Image.open(os.path.join(SRC, "BetaNatura Deliverables/Listing Images/img-4.png")).convert("RGB").resize((1080, 1080), Image.LANCZOS)
f.save(os.path.join(OUT, "ad-formula-1x1.jpg"), quality=93)
print("ok")
