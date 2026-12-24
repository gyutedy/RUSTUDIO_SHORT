#!/usr/bin/env python3
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

YELLOW = (245, 205, 48)
BLUE = (13, 105, 172)
GREEN = (164, 189, 71)


def shade(base, size, radius=18):
    w, h = size
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), radius=radius, fill=base)
    top = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dt = ImageDraw.Draw(top)
    dt.rounded_rectangle((20, 20, 20 + w, 20 + h // 2), radius=radius,
                         fill=tuple(min(255, c + 26) for c in base) + (140,))
    top = top.filter(ImageFilter.GaussianBlur(14))
    im.alpha_composite(top)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--face", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    W, H = 640, 960
    canvas = Image.new("RGB", (W, H), (170, 215, 240))
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 780, W, H), fill=(101, 222, 68))
    d.rectangle((0, 770, W, 790), fill=(65, 76, 97))

    cx = W // 2
    head = shade(YELLOW, (150, 150), 32)
    canvas.paste(head, (cx - 75 - 20, 90 - 20), head)
    torso = shade(BLUE, (190, 190), 16)
    canvas.paste(torso, (cx - 95 - 20, 260 - 20), torso)
    arm_l = shade(YELLOW, (80, 190), 14)
    arm_r = shade(YELLOW, (80, 190), 14)
    canvas.paste(arm_l, (cx - 95 - 80 - 20, 260 - 20), arm_l)
    canvas.paste(arm_r, (cx + 95 - 20, 260 - 20), arm_r)
    leg_l = shade(GREEN, (85, 195), 14)
    leg_r = shade(GREEN, (85, 195), 14)
    canvas.paste(leg_l, (cx - 90 - 20, 460 - 20), leg_l)
    canvas.paste(leg_r, (cx + 5 - 20, 460 - 20), leg_r)

    face = Image.open(a.face).convert("RGBA").resize((150, 150), Image.LANCZOS)
    canvas.paste(face, (cx - 75, 90), face)
    canvas.save(a.out)
    print("preview:", a.out)


if __name__ == "__main__":
    main()
