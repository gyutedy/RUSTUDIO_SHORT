---
name: f04-machina
description: >-
  Frégate F04 MACHINA de RUSTUDIO. Capture les frames via le harness offscreen
  rustudio (--play --headless --no-ui --fixed-dt 1/30 --shots), puis assemble le
  MP4 vertical 1080x1920 30fps avec captions mot actif et mix -14 LUFS.
  Tourne sur GitHub Actions, pilotée par /run F04.
---

# F04 MACHINA — rendu et livraison

IN : `F03_FULGUR/OUT/{place.rbxlx, poses.json}` + `F02_GRIMALDUS/OUT/timing.json` + `F01_CERVEAU/OUT/audio_clean.mp3`
OUT : `F04_MACHINA/OUT/{final.mp4, contact.jpg, render.v1.json}`

## Regles
- `RUSTUDIO_DETERMINISTIC=1` et `--fixed-dt 1/30` obligatoires.
- `render.py` decoupe les `total_frames` en chunks de 300 temps (`i/fps`) et lance
  `rustudio <place> --play --headless --no-ui --no-core-ui --window 1080x1920
  --fixed-dt 1/30 --screenshot shot.png --shots T1,T2,... --result result.json`.
- Le MCP HTTP ne demarre pas en `--headless --no-ui` (v0.11.4) : on utilise le
  harness offscreen natif, pas `shot_path`.
- `Director.client.luau` (LocalScript) pilote camera et acteurs depuis `os.clock()`
  a chaque `RenderStepped`, en fonction pure de la frame.
- Captions mot actif generees depuis `timing.json` (`is_strong` en jaune) via ASS,
  centrees a 73% de la hauteur.
- H.264 CRF18 yuv420p bt709 + AAC 192k + `loudnorm=I=-14:TP=-1.5:LRA=11` + `+faststart`.
- Verification ffprobe : 1080x1920, 30/1, duree > 0 -> `render.v1.json` (`KEEP`/`REJECT`).

## Commandes
```bash
python F04_MACHINA/CODEBASE/render.py
python F04_MACHINA/CODEBASE/mux.py
python tools/pilot.py check-render
```
