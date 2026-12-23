---
name: f04-machina
description: >-
  Frégate F04 MACHINA de RUSTUDIO. Capture les frames via rustudio MCP shot_path,
  puis assemble le MP4 vertical 1080x1920 30fps avec captions mot actif et mix
  audio -14 LUFS. Tourne sur GitHub Actions, pilotee par /run F04.
---

# F04 MACHINA — rendu et livraison

IN : `F03_FULGUR/OUT/{place.rbxlx, poses.json}` + `F02_GRIMALDUS/OUT/timing.json` + `F01_CERVEAU/OUT/audio_clean.mp3`
OUT : `F04_MACHINA/OUT/{final.mp4, contact.jpg, render.v1.json}`

## Regles
- `RUSTUDIO_DETERMINISTIC=1` obligatoire.
- `shot_path` max 3000 poses par appel -> chunking automatique dans `render.py`.
- Captions mot actif generees depuis `timing.json` (`is_strong` en jaune) via ASS,
  calees sur `start`/`end` reels, centre a 73% de la hauteur.
- H.264 CRF18 yuv420p bt709 + AAC 192k + `loudnorm=I=-14:TP=-1.5:LRA=11` + `+faststart`.
- Verification ffprobe : 1080x1920, 30/1, duree > 0 -> `render.v1.json` (`KEEP`/`REJECT`).

## Commandes
```bash
python F04_MACHINA/CODEBASE/render.py --launch
python F04_MACHINA/CODEBASE/mux.py
python tools/pilot.py check-render
```
