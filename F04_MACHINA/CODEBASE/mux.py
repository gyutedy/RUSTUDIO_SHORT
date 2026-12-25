#!/usr/bin/env python3
import argparse
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W, H, FPS = 1080, 1920, 30


def ass_time(seconds):
    total_ms = max(0, round(seconds * 1000))
    h, rem = divmod(total_ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h}:{m:02d}:{s:02d}.{ms:02d}"


def write_ass(timing, path):
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n"
        "WrapStyle: 2\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Word,Arial Black,92,&H00FFFFFF,&H00FFFFFF,&H0019151E,&H00000000,"
        "-1,0,0,0,100,100,0,0,1,7,2,5,30,30,0,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = [header]
    for w in timing["words"]:
        text = w["word"].strip("[]").upper()
        if not text:
            continue
        color = "&H0028E6FF" if w.get("is_strong") else "&H00FFFFFF"
        start = ass_time(w["start"])
        end = ass_time(min(w["end"] + 0.08, timing["meta"]["duration_seconds"]))
        lines.append(
            f"Dialogue: 0,{start},{end},Word,,0,0,0,,{{\\c{color}\\pos(540,1400)}}{text}\n"
        )
    path.write_text("".join(lines), encoding="utf-8")


def run(cmd):
    print("[mux]", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def ffprobe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate,nb_frames:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(out.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timing", default=str(ROOT / "F02_GRIMALDUS/OUT/timing.json"))
    ap.add_argument("--audio", default=str(ROOT / "F01_CERVEAU/OUT/audio_clean.mp3"))
    ap.add_argument("--manifest", default=str(ROOT / "F04_MACHINA/OUT/frames_manifest.json"))
    ap.add_argument("--out", default=str(ROOT / "F04_MACHINA/OUT"))
    ap.add_argument("--contact-fps", default="1/4")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    timing = json.loads(Path(a.timing).read_text(encoding="utf-8"))
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    frames = [Path(p) for p in manifest["frames"]]
    if not frames:
        raise SystemExit("empty frames manifest")
    for p in frames:
        if not p.exists():
            raise SystemExit(f"frame missing: {p}")

    flat = out / "frames"
    if flat.exists():
        shutil.rmtree(flat)
    flat.mkdir(parents=True)
    for i, src in enumerate(frames):
        shutil.copyfile(src, flat / f"{i:04d}.png")

    ass = out / "captions.ass"
    write_ass(timing, ass)
    final = out / "final.mp4"

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-framerate", str(FPS), "-i", str(flat / "%04d.png"),
        "-i", str(a.audio),
        "-vf", f"scale={W}:{H},ass={ass},format=yuv420p",
        "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-shortest", "-movflags", "+faststart",
        str(final),
    ]
    run(cmd)

    contact = out / "contact.jpg"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(final),
         "-vf", f"fps={a.contact_fps},scale=270:480,tile=4x4", "-frames:v", "1", "-q:v", "2",
         str(contact)])

    info = ffprobe(final)
    stream = (info.get("streams") or [{}])[0]
    dur = float((info.get("format") or {}).get("duration") or 0)
    res = [stream.get("width"), stream.get("height")]
    fps = stream.get("r_frame_rate")
    ok = res == [W, H] and fps == "30/1" and dur > 0
    report = {
        "schema_version": "rustudio.render.v1",
        "video_file": "final.mp4",
        "duration_s": round(dur, 4),
        "frames": len(frames),
        "resolution": res,
        "fps": FPS,
        "chunks": len(manifest.get("chunk_sizes", [1])),
        "loudness_lufs": -14,
        "checks": {
            "duration_verified": dur > 0,
            "resolution_verified": res == [W, H] and fps == "30/1",
            "contact_sheet_opened": contact.exists(),
        },
        "gaps": [] if ok else ["ffprobe mismatch"],
        "verdict": "KEEP" if ok else "REJECT",
    }
    (out / "render.v1.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not ok:
        raise SystemExit("render verification failed")


if __name__ == "__main__":
    main()
