# -*- coding: utf-8 -*-
"""生成 PWA 图标（icons/*.png）。用法：python3 tools_make_icons.py"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons')
os.makedirs(OUT, exist_ok=True)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make(size, maskable=False):
    S = 4 * size  # 超采样
    img = Image.new('RGB', (S, S), '#131218')
    d = ImageDraw.Draw(img)
    # 背景渐变
    top, bot = (19, 18, 28), (44, 34, 88)
    for y in range(S):
        d.line([(0, y), (S, y)], fill=lerp(top, bot, y / S))
    # 光晕
    glow = Image.new('RGB', (S, S), '#000000')
    gd = ImageDraw.Draw(glow)
    r = int(S * 0.55)
    gd.ellipse([S * 0.5 - r, S * 0.12 - r * 0.5, S * 0.5 + r, S * 0.12 + r * 1.5], fill=(70, 56, 160))
    glow = glow.filter(ImageFilter.GaussianBlur(S // 8))
    img = Image.blend(img, Image.blend(img, glow, 0.55), 0.5)
    d = ImageDraw.Draw(img)

    pad = int(S * (0.16 if maskable else 0.11))
    rad = int((S - 2 * pad) * 0.24)
    # 卡片
    card = Image.new('RGB', (S, S), '#000000')
    cd = ImageDraw.Draw(card)
    cardmask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(cardmask).rounded_rectangle([pad, pad, S - pad, S - pad], radius=rad, fill=255)
    ctop, cbot = (159, 176, 255), (109, 126, 240)
    for y in range(pad, S - pad):
        cd.line([(0, y), (S, y)], fill=lerp(ctop, cbot, (y - pad) / max(1, S - 2 * pad)))
    img.paste(card, (0, 0), cardmask)

    # 字
    fs = int((S - 2 * pad) * 0.60)
    f = ImageFont.truetype(FONT, fs, index=2)
    glyph = '游'
    bbox = d.textbbox((0, 0), glyph, font=f)
    gw, gh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((S - gw) / 2 - bbox[0], (S - gh) / 2 - bbox[1] - int(S * 0.015)), glyph, font=f, fill=(20, 16, 52))
    # 下方小圆点装饰
    cy = int(S - pad - (S - 2 * pad) * 0.10)
    for i, cx in enumerate([S * 0.42, S * 0.50, S * 0.58]):
        rr = int(S * 0.016)
        col = (20, 16, 52) if i == 1 else (60, 50, 120)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)

    return img.resize((size, size), Image.LANCZOS)


if __name__ == '__main__':
    make(192).save(os.path.join(OUT, 'icon-192.png'))
    make(512).save(os.path.join(OUT, 'icon-512.png'))
    make(512, maskable=True).save(os.path.join(OUT, 'icon-maskable-512.png'))
    make(180, maskable=True).save(os.path.join(OUT, 'apple-touch-icon.png'))
    make(32, maskable=True).save(os.path.join(OUT, 'favicon-32.png'))
    print('icons written', os.listdir(OUT))
