# RUSTUDIO — TRANSFER LOG
## Registre des Transferts Inter-Frégates

---

## Procédure Standard de Transit

1. `python tools/custos.py --frigate <SOURCE> --mode check-out`
2. Copier / dispatcher les fichiers (source OUT/ → destination IN/ ou artefact GitHub)
3. `python tools/custos.py --frigate <DEST> --mode check-in`
4. Logger le transfert dans ce fichier

Règle absolue : **Aucun transfert sans validation CUSTOS aux deux extrémités.**

---

## Schémas JSON — Contrats de Données

### timing.json (produit par F02 GRIMALDUS)
```json
{
  "schema_version": "rustudio.timing.v1",
  "meta": { "fps": 30, "duration_seconds": 48.7, "total_frames": 1461, "audio_path": "audio_clean.mp3" },
  "words": [{ "word": "In", "start": 0.0, "end": 0.16, "start_frame": 0, "end_frame": 5, "is_strong": false }],
  "segments": [{ "id": 0, "text": "In this town, ...", "start": 0.0, "end": 2.16, "words": [] }]
}
```

### layout.json (produit par F04-B `make_layout.py`, ajusté par `qa.json`)
```json
{
  "schema_version": "rustudio.layout.v1",
  "fps": 30, "total_frames": 1461, "camera_radius_min": 9.0,
  "shots": [{ "at": 0.0, "frame": 0, "decor": "low_poly_city_v2.glb",
              "rig": "Rigs/Starter_Blocky_Rig.blend", "face": "Classic Roblox Face.png",
              "pose": "idle", "camera": { "position": [11,3,0], "look_at": [0,2.2,0] } }]
}
```

### render.v1.json (produit par `mux.py`, partagé A/B)
```json
{
  "schema_version": "rustudio.render.v1", "video_file": "final.mp4",
  "duration_s": 48.7, "frames": 1461, "resolution": [1080, 1920], "fps": 30,
  "checks": { "duration_verified": true, "resolution_verified": true, "contact_sheet_opened": true },
  "gaps": [], "verdict": "KEEP"
}
```

---

## Matrice des Routes Légales

| Source | Destination | Fichiers transférés |
|--------|-------------|---------------------|
| F01 OUT | F02 IN | `audio_clean.mp3` |
| F02 OUT | F03 IN | `timing.json` |
| F02 OUT | F04-A IN | `timing.json` |
| F02 OUT | F04-B IN | `timing.json` |
| F03 OUT | F04-A IN | `place.rbxlx`, `poses.json` |
| F04-A OUT | OPÉRATEUR / F00 | `OUT_A/final.mp4`, `contact.jpg`, `render.v1.json` |
| F04-B OUT | OPÉRATEUR / F00 | `OUT_B/final.mp4`, `contact.jpg`, `render.v1.json` |

---

## Registre des Transferts

| # | Date | Campagne | Source | Destination | Fichiers | CUSTOS Out | CUSTOS In | Statut |
|---|------|----------|--------|-------------|----------|------------|-----------|--------|
| 1 | 2026-12-24 | RS_SETUP | F01 OUT | F02 IN | `audio_clean.mp3` | OK | OK | VALIDÉ |
| 2 | 2026-12-24 | RS_SETUP | F02 OUT | F03 IN | `timing.json` (213 mots, 27 seg, 1461 frames, 48,7 s) | OK | OK | VALIDÉ |
| 3 | 2026-12-25 | RS_A_REF | F04-A OUT | OPÉRATEUR | `final.mp4` (18,58 Mo, 48,7 s, `KEEP`, run `51762133505`) | OK | — | LIVRÉ |
| 4 | 2026-12-25 | RS_B_FORGE | `Content.zip` (Gumroad) | F04-B/assets | 7 `.blend` + add-on + 382 faces 2K | OK | — | VALIDÉ |
| 5 | 2026-12-25 | RS_B_FORGE | `sk/*.glb` (Sketchfab) | F04-B/assets/decors | 4 `.glb` (dont cuisine simplifiée 2488→100 meshes) | OK | — | VALIDÉ |
| 6 | 2026-12-25 | RS_B_FORGE | F02 OUT | F04-B IN | `timing.json` → `layout.json` (27 plans, plan 0 = ville) | OK | OK | VALIDÉ |
| 7 | 2026-12-31 | RS_C_FORGE | `moteur c/town-story-engine-main.zip` | F04-C | 848 fichiers (160,8 Mo) : moteur autonome + `LICENSE` | OK | — | VALIDÉ |

---

*Tout transfert non loggé ici est considéré non validé.*
