---
name: f03-fulgur
description: >-
  Frégate F03 FULGUR de RUSTUDIO. Construit la place Roblox (Rojo + Luau) et le
  plan de caméra deterministic a partir de timing.json, puis produit la planche
  de validation via rhr. Tourne sur GitHub Actions, pilotee par /run F03.
---

# F03 FULGUR — monde et mise en scene

IN : `F02_GRIMALDUS/OUT/timing.json`
OUT : `F03_FULGUR/OUT/{place.rbxlx, poses.json, sheet.jpg}`

## Regles
- `Director.luau` est une fonction pure de `t = frame / 30` : aucun `os.clock()`,
  aucune physique cumulative, aucun `math.random()`.
- `make_poses.py` produit exactement `timing.meta.total_frames` poses (max 3000)
  et ecrit `src/generated/{timing,poses}.luau` pour Rojo.
- `build_place.py` lance `rojo build default.project.json -o place.rbxlx`.
- `qa_place.py` lance `rhr check` + `rhr preview --device phone` -> `sheet.jpg`.
- Les captions mot actif ne sont PAS dans le place : elles sont generees par
  F04/mux.py depuis `timing.json` (`is_strong` en jaune).

## Commandes
```bash
python F03_FULGUR/CODEBASE/make_poses.py
python F03_FULGUR/CODEBASE/build_place.py
python F03_FULGUR/CODEBASE/qa_place.py
python tools/pilot.py check-poses
```

## Gate
Apres F03 : `/gate` puis `/oui` (F00) autorise F04.
