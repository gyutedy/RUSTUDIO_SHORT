#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

MAP = {
    "smile": "Smile_144075659",
    "happy": "LaughingFun_226217449",
    "angry": "FuriousGeorge_277950647",
    "nervous": "Nervous_23219981",
    "scared": "UhOh_7074944",
    "shocked": "Shocked_147144644",
    "sad": "Sad_7699177",
    "evil": "Stitchface_8329679",
    "silly": "FriendlyGrin_25321961",
    "sleepy": "DashUnderscoreDash_15637848",
}
HEAD_C = (225, 187)
HEAD_W = 258
SCALE = 0.9
DECAL_C = (512, 462)
OUR_W = 1024 * 0.98


def lift(path):
    im = Image.open(path).convert("RGB").crop((0, 0, 396, 400))
    a = np.asarray(im).astype(np.float32)
    lum = a.mean(2)
    yy, xx = np.mgrid[0:400, 0:396].astype(np.float32)
    cx, cy = HEAD_C
    head = (xx > 110) & (xx < 300) & (yy > 92) & (yy < 286)
    soft = (
        np.clip((xx - 110) / 12, 0, 1)
        * np.clip((300 - xx) / 12, 0, 1)
        * np.clip((yy - 92) / 10, 0, 1)
        * np.clip((286 - yy) / 12, 0, 1)
    )
    X = np.stack([np.ones_like(xx), xx, yy, xx * xx, yy * yy, xx * yy], -1)
    use = head.copy()
    for _ in range(4):
        c, *_ = np.linalg.lstsq(X[use], lum[use], rcond=None)
        bgl = X @ c
        use = head & (np.abs(lum - bgl) < 10)
    bg = np.stack([bgl] * 3, 2)
    d = np.abs(a - bg).max(2)
    alpha = np.clip((d - 16) / 50, 0, 1) * soft
    al = np.maximum(alpha[..., None], 1e-3)
    col = np.clip((a - (1 - al) * bg) / al, 0, 255)
    rgba = Image.fromarray(np.dstack([col, alpha * 255]).astype(np.uint8), "RGBA")
    k = OUR_W / HEAD_W * SCALE
    big = rgba.resize((round(396 * k), round(400 * k)), Image.LANCZOS)
    out = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    bx = big.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox()
    fx = (bx[0] + bx[2]) / 2 if bx else cx * k
    out.alpha_composite(big, (int(DECAL_C[0] - fx), int(DECAL_C[1] - cy * k)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", default="")
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    faces = {}
    for name, stem in MAP.items():
        p = src / f"{stem}.png"
        if not p.exists():
            print("missing", p, file=sys.stderr)
            continue
        im = lift(p)
        im.save(out / f"{name}.png")
        faces[name] = im
    if a.preview:
        cols = 5
        rows = (len(faces) + cols - 1) // cols
        sheet = Image.new("RGB", (256 * cols, 256 * rows), (235, 205, 160))
        for i, (name, im) in enumerate(faces.items()):
            bg = Image.new("RGBA", (1024, 1024), (235, 205, 160, 255))
            bg.alpha_composite(im)
            sheet.paste(bg.convert("RGB").resize((256, 256)), ((i % cols) * 256, (i // cols) * 256))
        sheet.save(a.preview)
    print(f"generated {len(faces)} faces in {out}")


if __name__ == "__main__":
    main()
