#!/usr/bin/env python3
"""Render the success screen: a shield with a checkmark and a syringe, 1920x1080."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
S = 2  # supersample
img = Image.new("RGB", (W * S, H * S))
d = ImageDraw.Draw(img)

# vertical gradient background (deep night blue -> teal)
top, bot = (10, 18, 40), (8, 60, 70)
for y in range(H * S):
    t = y / (H * S)
    d.line([(0, y), (W * S, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))

def P(x, y):
    return (x * S, y * S)

cx, cy = 960, 400
# glow
glow = Image.new("L", img.size, 0)
ImageDraw.Draw(glow).ellipse([P(cx - 300, cy - 300), P(cx + 300, cy + 300)], fill=110)
glow = glow.filter(ImageFilter.GaussianBlur(90 * S))
img.paste(Image.new("RGB", img.size, (60, 220, 160)), (0, 0), glow)
d = ImageDraw.Draw(img)

# shield
shield = [P(cx, cy - 250), P(cx + 200, cy - 180), P(cx + 190, cy + 20),
          P(cx + 140, cy + 140), P(cx, cy + 250), P(cx - 140, cy + 140),
          P(cx - 190, cy + 20), P(cx - 200, cy - 180)]
d.polygon(shield, fill=(34, 197, 130), outline=(220, 255, 235), width=10 * S)
# inner highlight
inner = [P(cx, cy - 215), P(cx + 168, cy - 156), P(cx + 160, cy + 14),
         P(cx + 118, cy + 118), P(cx, cy + 210)]
d.polygon(inner, fill=(46, 214, 148))
# checkmark
d.line([P(cx - 95, cy + 5), P(cx - 25, cy + 80), P(cx + 110, cy - 85)],
       fill=(255, 255, 255), width=34 * S, joint="curve")
for px, py in [(cx - 95, cy + 5), (cx + 110, cy - 85)]:
    r = 17
    d.ellipse([P(px - r, py - r), P(px + r, py + r)], fill=(255, 255, 255))

# little syringe, top-right of shield, rotated
syr = Image.new("RGBA", (420 * S, 90 * S), (0, 0, 0, 0))
sd = ImageDraw.Draw(syr)
def Q(x, y): return (x * S, y * S)
sd.rounded_rectangle([Q(90, 20), Q(300, 70)], radius=10 * S, fill=(235, 245, 255), outline=(120, 140, 170), width=4 * S)
sd.rectangle([Q(150, 26), Q(294, 64)], fill=(80, 220, 170))          # vaccine fluid
for x in range(120, 300, 30):
    sd.line([Q(x, 20), Q(x, 36)], fill=(120, 140, 170), width=3 * S)  # scale ticks
sd.rectangle([Q(300, 38), Q(330, 52)], fill=(190, 200, 215))          # hub
sd.line([Q(330, 45), Q(410, 45)], fill=(210, 220, 230), width=4 * S)  # needle
sd.rectangle([Q(40, 38), Q(90, 52)], fill=(190, 200, 215))            # plunger rod
sd.rounded_rectangle([Q(20, 15), Q(40, 75)], radius=5 * S, fill=(190, 200, 215))
syr = syr.transpose(Image.FLIP_LEFT_RIGHT).rotate(35, expand=True, resample=Image.BICUBIC)
img.paste(syr, P(cx + 95, cy - 345), syr)

d = ImageDraw.Draw(img)
fb = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
fr = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def text(y, s, font, size, fill):
    f = ImageFont.truetype(font, size * S)
    w = d.textlength(s, font=f)
    d.text(((W * S - w) / 2, y * S), s, font=f, fill=fill)

text(700, "Windows vaccinated!", fb, 92, (255, 255, 255))
text(830, "Your local account is ready. No Microsoft account needed to log in.", fr, 38, (200, 235, 225))
text(900, "Your PC, your login. Offline, anytime.", fr, 34, (150, 200, 190))
text(1020, "oobevax", fr, 22, (90, 140, 140))

img.resize((W, H), Image.LANCZOS).save(sys.argv[1] if len(sys.argv) > 1 else "success.png", optimize=True)
