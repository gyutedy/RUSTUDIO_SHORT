---
name: f02-grimaldus
description: >-
  Frégate F02 GRIMALDUS de RUSTUDIO. Transcrit audio_clean.mp3 mot par mot avec
  faster-whisper et produit timing.json (rustudio.timing.v1, 30 fps, is_strong EN).
  Tourne sur GitHub Actions, pilotée par /run F02 du bot Telegram F00.
---

# F02 GRIMALDUS — horloge du short

IN : `F01_CERVEAU/OUT/audio_clean.mp3` (canonique, jamais retouché après ici)
OUT : `F02_GRIMALDUS/OUT/timing.json`

## Règles
- `word_timestamps=True`, `vad_filter=True`, `--fps 30`, `--model medium`.
- Décodage audio ffmpeg → numpy (contourne le bug PyAV `metadata_errors`).
- `audio_path` dans `meta` = `audio_clean.mp3` (relatif, jamais `/tmp/...`).
- `total_frames == round(duration_seconds * 30)`.
- `is_strong` : balisage `[mot]`, MAJUSCULES, durée > 1,8× moyenne, ≥7 lettres hors stopwords EN.
- Aucune transcription inventée : si `audio_clean.mp3` manque, le job échoue.

## Commande
```bash
python F02_GRIMALDUS/CODEBASE/clean_audio.py \
  --input F01_CERVEAU/OUT/audio_raw.mp3 --output F01_CERVEAU/OUT \
  [--remove-silences] [--decision decision.json]

python F02_GRIMALDUS/CODEBASE/crs_f01_grimaldus.py \
  --input F01_CERVEAU/OUT/audio_clean.mp3 \
  --output F02_GRIMALDUS/OUT/timing.json --fps 30 --model medium

python tools/pilot.py check-timing
```

## Gate
Après F02 : `/gate` puis `/oui` (F00) autorise F03.
