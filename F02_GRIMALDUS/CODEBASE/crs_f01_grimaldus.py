#!/usr/bin/env python3
import argparse
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

SCHEMA = "rustudio.timing.v1"
DEFAULT_FPS = 30
DEFAULT_MODEL = "medium"
AUDIO_FILENAME = "audio_clean.mp3"
OUTPUT_FILENAME = "timing.json"

EN_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "nor", "for", "yet", "so",
    "i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "us", "them",
    "my", "your", "his", "its", "our", "their", "this", "that", "these", "those",
    "am", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "will", "would", "shall", "should", "can", "could", "may", "might", "must",
    "in", "on", "at", "by", "to", "from", "of", "with", "about", "into", "through",
    "over", "under", "up", "down", "out", "off", "between", "after", "before",
    "not", "no", "if", "as", "than", "then", "too", "very", "just", "also", "here", "there",
}


def to_frames(seconds, fps):
    return round(seconds * fps)


def is_strong_word(word, duration, avg_duration, explicit):
    clean = word.strip("[].,!?;:\"'()-").lower()
    if clean in explicit:
        return True
    if word.startswith("[") and word.endswith("]"):
        return True
    if word.isupper() and len(word) > 1:
        return True
    if avg_duration > 0 and duration > avg_duration * 1.8:
        return True
    if len(clean) >= 7 and clean not in EN_STOPWORDS:
        return True
    return False


def decode_wav(audio_path):
    wav_path = tempfile.mktemp(suffix=".wav")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(audio_path),
         "-ac", "1", "-ar", "16000", "-f", "wav", wav_path],
        check=True,
    )
    import numpy as np
    with wave.open(wav_path, "rb") as w:
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
    Path(wav_path).unlink(missing_ok=True)
    return audio


def transcribe(audio_path, model_size, fps, strong_words):
    try:
        import ctranslate2
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("pip install faster-whisper")

    device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"
    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    audio = decode_wav(audio_path)
    segments_iter, info = model.transcribe(
        audio,
        language=None,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=300),
    )
    explicit = {w.strip().lower() for w in strong_words}

    raw_words = []
    all_segments = []
    for seg in segments_iter:
        seg_words = []
        if seg.words:
            for w in seg.words:
                text = w.word.strip()
                if not text:
                    continue
                seg_words.append({
                    "word": text,
                    "start": round(w.start, 4),
                    "end": round(w.end, 4),
                    "probability": round(w.probability, 4),
                })
        if not seg_words:
            continue
        all_segments.append({
            "id": len(all_segments),
            "text": seg.text.strip(),
            "start": seg_words[0]["start"],
            "end": seg_words[-1]["end"],
            "words": seg_words,
        })
        raw_words.extend(seg_words)

    if not raw_words:
        raise SystemExit("transcription produced no words")

    avg_dur = sum(w["end"] - w["start"] for w in raw_words) / len(raw_words)
    for w in raw_words:
        w["start_frame"] = to_frames(w["start"], fps)
        w["end_frame"] = max(w["start_frame"] + 1, to_frames(w["end"], fps))
        w["is_strong"] = is_strong_word(
            w["word"], w["end"] - w["start"], avg_dur, explicit
        )

    for seg in all_segments:
        for w in seg["words"]:
            w["start_frame"] = to_frames(w["start"], fps)
            w["end_frame"] = max(w["start_frame"] + 1, to_frames(w["end"], fps))
            w["is_strong"] = is_strong_word(
                w["word"], w["end"] - w["start"], avg_dur, explicit
            )
        seg["start_frame"] = seg["words"][0]["start_frame"]
        seg["end_frame"] = seg["words"][-1]["end_frame"]

    duration_seconds = round(all_segments[-1]["end"], 4)
    return {
        "schema_version": SCHEMA,
        "meta": {
            "fps": fps,
            "duration_seconds": duration_seconds,
            "total_frames": to_frames(duration_seconds, fps),
            "audio_path": AUDIO_FILENAME,
            "model": model_size,
            "language": info.language,
            "language_probability": round(info.language_probability, 4),
            "word_count": len(raw_words),
            "strong_word_count": sum(1 for w in raw_words if w["is_strong"]),
        },
        "words": raw_words,
        "segments": all_segments,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--fps", type=int, default=DEFAULT_FPS)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--strong-words", default="")
    a = ap.parse_args()

    src = Path(a.input)
    audio = src / AUDIO_FILENAME if src.is_dir() else src
    out_dir = Path(a.output)
    if out_dir.suffix == ".json":
        target = out_dir
        out_dir.parent.mkdir(parents=True, exist_ok=True)
    else:
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / OUTPUT_FILENAME
    if not audio.exists():
        raise SystemExit(f"audio_clean.mp3 missing: {audio}")

    strong = [w for w in a.strong_words.split(",") if w.strip()]
    timing = transcribe(audio, a.model, a.fps, strong)
    target.write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(target), "meta": timing["meta"]}, indent=2))


if __name__ == "__main__":
    main()
