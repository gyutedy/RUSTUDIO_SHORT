#!/usr/bin/env python3
import argparse
import html
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run(cmd, check=True):
    print("[qa]", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, check=check)


def part_xml(name, size, pos, rgb):
    sx, sy, sz = size
    px, py, pz = pos
    r, g, b = rgb
    return (
        '<Item class="Part" referent="RBX_' + html.escape(name) + '">'
        "<Properties>"
        f'<string name="Name">{html.escape(name)}</string>'
        f'<Vector3 name="size"><X>{sx}</X><Y>{sy}</Y><Z>{sz}</Z></Vector3>'
        f'<CoordinateFrame name="CFrame"><X>{px}</X><Y>{py}</Y><Z>{pz}</Z>'
        '<R00>1</R00><R01>0</R01><R02>0</R02>'
        '<R10>0</R10><R11>1</R11><R12>0</R12>'
        '<R20>0</R20><R21>0</R21><R22>1</R22>'
        "</CoordinateFrame>"
        f'<Color3 name="Color"><R>{r}</R><G>{g}</G><B>{b}</B></Color3>'
        "<bool name=\"Anchored\">true</bool>"
        "<token name=\"Material\">SmoothPlastic</token>"
        "</Properties></Item>"
    )


def make_preview_rbxmx(path):
    parts = [
        part_xml("Ground", (180, 1, 180), (0, -0.5, 0), (0.396, 0.871, 0.267)),
        part_xml("Road", (10, 0.08, 120), (0, 0.04, 0), (0.255, 0.298, 0.380)),
    ]
    palette = [(1.0, 0.902, 0.322), (0.463, 0.902, 1.0), (1.0, 0.710, 0.408),
               (0.812, 0.600, 0.984), (1.0, 0.965, 0.843)]
    roofs = [(1.0, 0.196, 0.239), (0.094, 0.431, 0.878), (0.604, 0.310, 0.149)]
    for side in (-1, 1):
        for j in range(-3, 4):
            idx = (j + 4) + (1 if side > 0 else 0)
            c = palette[idx % len(palette)]
            rf = roofs[idx % len(roofs)]
            x, z = side * 10, j * 11
            parts.append(part_xml(f"Body_{side}_{j}", (5.4, 6.4, 9), (x, 3.2, z), c))
            parts.append(part_xml(f"Roof_{side}_{j}", (6.0, 0.5, 9.6), (x, 6.6, z), rf))
            parts.append(part_xml(f"Door_{side}_{j}", (0.2, 2.9, 1.9),
                                  (x - side * 2.72, 1.45, z), rf))
    parts.append(part_xml("BlueCar", (2.0, 0.95, 3.6), (-2.1, 0.7, -4), (0, 0.522, 1.0)))
    parts.append(part_xml("BlueCarCabin", (1.75, 0.75, 2.1), (-2.1, 1.52, -4.1), (0.373, 0.522, 0.639)))
    parts.append(part_xml("HeroTorso", (1.05, 1.16, 0.64), (-0.8, 1.7, 1.5), (0, 0.522, 1.0)))
    parts.append(part_xml("HeroHead", (0.9, 0.9, 0.9), (-0.8, 2.72, 1.5), (1.0, 0.8, 0.596)))
    parts.append(part_xml("MaskedTorso", (1.05, 1.16, 0.64), (1.6, 1.7, -2.2), (1.0, 0.196, 0.239)))
    parts.append(part_xml("MaskedHead", (0.9, 0.9, 0.9), (1.6, 2.72, -2.2), (1.0, 0.8, 0.596)))
    xml = (
        '<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" version="4">'
        '<External>null</External><External>nil</External>'
        '<Item class="Model" referent="RBX_TownPreview"><Properties>'
        '<string name="Name">TownPreview</string>'
        "</Properties>" + "".join(parts) + "</Item></roblox>"
    )
    path.write_text(xml, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--place", default=str(ROOT / "F03_FULGUR/OUT/place.rbxlx"))
    ap.add_argument("--out", default=str(ROOT / "F03_FULGUR/OUT/sheet.jpg"))
    a = ap.parse_args()
    place = Path(a.place)
    out = Path(a.out)
    if not place.exists():
        raise SystemExit(f"place missing: {place}")
    if not shutil.which("rhr"):
        raise SystemExit("rhr not installed: pip install roblox-headless-renderer")

    checked = run(["rhr", "check", str(place)], check=False)
    print((checked.stdout or "").strip()[:800])

    preview = out.parent / "qa_preview.rbxmx"
    make_preview_rbxmx(preview)
    png = out.parent / "qa_preview.png"
    res = run(["rhr", "scene", str(preview), "--view", "iso", "--out", str(png)], check=False)
    if res.returncode != 0 or not png.exists():
        print((res.stdout or "")[-800:])
        print((res.stderr or "")[-800:])
        raise SystemExit(f"rhr scene failed ({res.returncode})")

    if shutil.which("ffmpeg"):
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(png),
             "-q:v", "2", "-frames:v", "1", str(out)],
            check=True,
        )
    else:
        shutil.copyfile(png, out)
    print(f"[qa] sheet ready: {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
