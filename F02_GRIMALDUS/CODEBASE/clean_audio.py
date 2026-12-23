#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
from pathlib import Path

START_RE = re.compile(r"silence_start:\s*([0-9.]+)")
END_RE = re.compile(r"silence_end:\s*([0-9.]+)")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def duration(path):
    out = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(path),
    ])
    return float(json.loads(out.stdout)["format"]["duration"])


def detect(path, threshold_db, min_duration):
    proc = run([
        "ffmpeg", "-hide_banner", "-i", str(path),
        "-af", f"silencedetect=noise={threshold_db}dB:d={min_duration}",
        "-f", "null", "-",
    ])
    silences = []
    cur = None
    for line in proc.stderr.splitlines():
        m = START_RE.search(line)
        if m:
            cur = float(m.group(1))
        m = END_RE.search(line)
        if m and cur is not None:
            silences.append({"start": cur, "end": float(m.group(1))})
            cur = None
    if cur is not None:
        silences.append({"start": cur, "end": duration(path)})
    return silences


def kept_intervals(total, silences, pad=0.04):
    cuts = []
    for s in silences:
        a = max(0.0, s["start"] - pad)
        b = min(total, s["end"] + pad)
        if b > a:
            cuts.append((a, b))
    kept = []
    cursor = 0.0
    for a, b in cuts:
        if a > cursor + 0.01:
            kept.append((cursor, a))
        cursor = max(cursor, b)
    if total > cursor + 0.01:
        kept.append((cursor, total))
    return kept


def atempo_chain(speed):
    filters = []
    v = speed
    while v > 2.0:
        filters.append("atempo=2.0")
        v /= 2.0
    while v < 0.5:
        filters.append("atempo=0.5")
        v /= 0.5
    filters.append(f"atempo={v:.6f}")
    return ",".join(filters)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--decision", default="")
    ap.add_argument("--threshold-db", type=float, default=-40.0)
    ap.add_argument("--min-duration", type=float, default=0.5)
    ap.add_argument("--remove-silences", action="store_true")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()

    inp = Path(a.input)
    out_dir = Path(a.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    decision = {
        "remove_silences": a.remove_silences,
        "threshold_db": a.threshold_db,
        "min_duration": a.min_duration,
        "speed": a.speed,
    }
    if a.decision and Path(a.decision).exists():
        user = json.loads(Path(a.decision).read_text(encoding="utf-8"))
        decision.update(user)

    total = duration(inp)
    silences = detect(inp, decision["threshold_db"], decision["min_duration"])
    (out_dir / "silence_map.json").write_text(
        json.dumps({"duration": total, "silences": silences, "parameters": decision}, indent=2),
        encoding="utf-8",
    )
    (out_dir / "silence_decision.json").write_text(
        json.dumps(decision, indent=2), encoding="utf-8"
    )

    target = out_dir / "audio_clean.mp3"
    tempo = atempo_chain(decision["speed"]) if decision["speed"] != 1.0 else ""
    if decision["remove_silences"]:
        intervals = kept_intervals(total, silences)
        if not intervals:
            raise SystemExit("no audio kept after silence removal")
        parts = []
        labels = []
        for i, (s, e) in enumerate(intervals):
            parts.append(f"[0:a]atrim=start={s:.4f}:end={e:.4f},asetpts=PTS-STARTPTS[a{i}]")
            labels.append(f"[a{i}]")
        fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(labels)}:v=0:a=1"
        if tempo:
            fc += "," + tempo
        fc += "[out]"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(inp), "-filter_complex", fc,
               "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", str(target)]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(inp)]
        if tempo:
            cmd += ["-af", tempo]
        cmd += ["-c:a", "libmp3lame", "-b:a", "192k", str(target)]
    run(cmd)
    print(json.dumps({"output": str(target), "duration": duration(target),
                      "silences": len(silences), "decision": decision}, indent=2))


if __name__ == "__main__":
    main()
