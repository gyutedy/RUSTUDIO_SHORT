# RUSTUDIO — CAMPAIGN LOG
## Carnet de Bord de la Flotte

> *"Victoria — chaque octet scellé, chaque transfert validé."*

---

## Statut de la Flotte (v3 — routeur F04 A/B/C)

| Frégate | Nom | Rôle | Statut | Date de Scellement |
|---------|-----|------|--------|--------------------|
| F00 | MASTER_OF_WATCH | Telegram, gates, dispatch, livraison (A/B/C) | SCELLÉE — ROUTAGE A/B/C | 2026-12-31 |
| F01 | CERVEAU | Gemini Chat → story.v1.json + audio_clean.mp3 | SCELLÉE | 2026-12-23 |
| F02 | GRIMALDUS | Whisper → timing.json (`rustudio.timing.v1`) | SCELLÉE — TEST PROD RÉUSSI | 2026-12-23 |
| F03 | FULGUR | Rojo + rustudio → place.rbxlx + poses.json + sheet.jpg | SCELLÉE | 2026-12-24 |
| F04-A | MACHINA | rustudio frames + mux → OUT_A/final.mp4 | **FIGÉE** — RENDU VALIDÉ (`KEEP`) | 2026-12-25 |
| F04-B | BLENDER | bpy déterministe + DeepSeek QA → OUT_B/final.mp4 | PRÊTE À DÉPLOYER (non touchée) | 2026-12-31 |
| F04-C | TOWN | moteur Town Story autonome → OUT_C/ | FORGÉE — EN ATTENTE TEST DEMO | 2026-12-31 |

**Compteur de Guerre :**
[████] 4/4 frégates de base scellées
[████] F04-A figée + F04-B prête + F04-C forgée
[███░] 3/4 tests de production réussis (F02, F04-A, smoke B 1/10 validé ; demo C à venir)
[██░░] 2/2 crédits assets (rigs OK, Sketchfab pending)

---

## ⚔ État de Référence — F04-A (FIGÉE)

**2026-12-25 — RENDU VALIDÉ**

Le run `51762133505` (F04 MACHINA) a produit `final.mp4` (18,58 Mo), `contact.jpg` (185 Ko), `render.v1.json` :
48,7 s, 1461 frames, 1080×1920 @30 fps, -14 LUFS, `verdict: KEEP`, `gaps: []`.

Limites connues acceptées (non corrigées, moteur figé) :
1. Caméra trop près (bras/torso gris bouche 60–80 % des plans).
2. `BodyColors` + `Decal` faces non ancrés dans `place.rbxlx` (Noob gris).
3. Captions hachées (`EMONDAY;G`, `T'SMY:K`).
4. Bande noire en bas du cadre.

Correctif infra : secret `GH_PAT` du dépôt réparé (token admin valide) après 401 `Bad credentials` sur `gh release download --repo rustudio-org/rustudio`.

---

## ⚔ Décision d'Architecture — v2 (deux moteurs, un routeur)

**2026-12-25 — AU NOM DU BRAINSTORM**

Décision : ne rien détruire. F04 devient un **routeur** avec deux sous-frégates exclusives :
- **F04-A** (rustudio) : figée, lecture seule, référence historique.
- **F04-B** (Blender 4.2 + `bpy` déterministe, DeepSeek V4.1 Flash Free auquel on demande **uniquement** `qa.json` cadrage/poses, jamais de code de rendu).

Les deux consomment le même `audio_clean.mp3` + `timing.json` et le même `mux.py`. Sorties isolées `OUT_A/` vs `OUT_B/`.

---

## Flux de Données (v2)

```
F01 CERVEAU ──► audio_clean.mp3 ──► F02 IN, F04-A IN, F04-B IN
F02 GRIMALDUS ──► timing.json ────► F03 IN, F04-A IN, F04-B IN
F03 FULGUR ──► place.rbxlx + poses.json ──► F04-A IN
F04-A MACHINA ──► OUT_A/final.mp4 ──► F00 livraison Telegram (/engine A)
F04-B BLENDER ──► OUT_B/final.mp4 ──► F00 livraison Telegram (/engine B)
```

---

## Rites du Sang — Principes Gouvernants

1. Gratuit — zéro API payante (DeepSeek Zen gratuit dans OpenCode, Blender, Whisper, rustudio).
2. 30 fps — cible unique, `meta.fps = 30`, `1080×1920`.
3. Isolation des frégates — chaque frégate lit son IN/, écrit son OUT/.
4. Transfert validé — tout transit inter-frégate passe par `tools/custos.py` (check-out + check-in).
5. Un seul moteur actif à la fois — `busy` dérivé du statut réel des runs GitHub.
6. Déterminisme — `RUSTUDIO_DETERMINISTIC=1`, `scene.py` / `Director.luau` = fonction pure de `frame / 30`.
7. Traçabilité — aucun run livré sans `final.mp4` lisible + durée/résolution vérifiées (ffprobe).

---

## Décisions de Forge (Axiomes)

| Date | Décision | Justification |
|------|----------|---------------|
| 2026-12-23 | `audio_clean.mp3` produit une fois par F01, jamais modifié après F02 | Horloge unique, reproductibilité |
| 2026-12-24 | Harness `--play --headless --no-ui --fixed-dt 1/30 --shots` (MCP abandonné) | `--headless --no-ui` ne lance pas le serveur HTTP MCP |
| 2026-12-25 | Contenu Studio figé en Release `studio-content` (78 Mo) | Zéro CDN au runtime, offline |
| 2026-12-25 | **Figer F04-A**, ajouter F04-B (deux moteurs, un routeur) | Plafond visuel de rustudio atteint ; ne pas détruire l'infra validée |
| 2026-12-25 | Option (b) : `bpy` déterministe, DeepSeek = `qa.json` uniquement | Reproductibilité conforme à `AGENTS.md`, DeepSeek ne écrit pas de code de rendu |
| 2026-12-25 | Blender MCP écarté en CI | Socket UI `--background` fragile ; `opencode run` → `bpy` → `blender -b` à la place |
| 2026-12-25 | Cuisine simplifiée 2488→100 meshes (`simplify_glb.py`) | 30,46→21 Mo, import/rendu Blender viable |
| 2026-12-25 | Cookie-cutter tracking depuis `gyutedy/CRUSADER` | Reprise du système `CAMPAIGN_LOG` + `TRANSFER_LOG` + `CUSTOS` éprouvé |

---

## Fil d'Ariane — Log Chronologique

| Date | Frégate | Phase | Action | Validé |
|------|---------|-------|--------|--------|
| 2026-12-23 | — | INIT | Création du repo `gyutedy/RUSTUDIO_SHORT` | ✓ |
| 2026-12-23 | F01 | FORGE | Gemini Chat → `story.v1.json` + `audio_clean.mp3` | ✓ |
| 2026-12-23 | F02 | FORGE | Whisper → `timing.json` (`rustudio.timing.v1`) | ✓ |
| 2026-12-24 | F03 | FORGE | `Town.luau` + `Director.client.luau` + `make_poses.py` + `build_place.py` | ✓ |
| 2026-12-24 | F04-A | FORGE | `render.py` (harness 5 chunks) + `mux.py` + `render.v1.json` | ✓ |
| 2026-12-24 | — | FORGE | 10 visages classiques + `studio-content` Release (78 Mo) | ✓ |
| 2026-12-25 | INFRA | CORRECTIF | `GH_PAT` réparé (token admin) — fin des 401 sur `gh release download` | ✓ |
| 2026-12-25 | F04-A | PROD RÉEL | Run `51762133505` : `final.mp4` 18,58 Mo, 48,7 s, `KEEP`, artefacts en local | ✓ |
| 2026-12-25 | — | BRAINSTORM | Transcript `Kreelux` + `transcritpt.txt` → décision v2 A/B, assets `Content.zip` + `sk/` | ✓ |
| 2026-12-25 | F04-B | FORGE | `F04_B_BLENDER/` (assets, `make_layout.py`, `scene.py`, `render_b.py`, `qa_prompt.md`) | ✓ |
| 2026-12-25 | F04-B | FORGE | `.github/workflows/f04-b-bender.yml` + `custos.py F04B` + routage F00 A/B | ✓ |
| 2026-12-25 | TRACKING | INIT | `TRACKING/` (cookie-cutter CRUSADER) — `CAMPAIGN_LOG` + `TRANSFER_LOG` | ✓ |
| 2026-12-31 | F04-B | VALIDÉ | 1/10 (146 frames) `KEEP` : échelle humaine Roblox, marche, visage, décors recalés — B prête à déployer | ✓ |
| 2026-12-31 | F04-C | FORGE | Extraction `town-story-engine-main.zip` (848 fichiers, 160,8 Mo, `LICENSE` conservée) dans `F04_C_TOWN/` autonome | ✓ |
| 2026-12-31 | F00 | ROUTAGE | `/run F04 A\|B\|C`, `/engine A\|B\|C`, `WORKFLOWS["F04C"]`, `f04-c-town.yml`, `custos F04C` | ✓ |

---

## Documentation par Frégate

### F00 — MASTER_OF_WATCH
- `CODEBASE/gha_bot.py`, `github_actions.py`, `master_commands.py`, `OUT/bot_config.json`.
- Commandes : `/run F02|F03|F04 A|B`, `/engine A|B`, `/gate`, `/oui`, `/non`, `/statut`, `/smoke`.
- `WORKFLOWS` inclut `F04B` → `f04-b-bender.yml` ; `busy_frigate` couvre A et B.

### F01 — CERVEAU
- Gemini Chat : idée + script + voix → `story.v1.json`, `audio_clean.mp3`.
- Contrat : audio produit une fois, jamais édité après F02.

### F02 — GRIMALDUS
- Whisper → `timing.json` (`rustudio.timing.v1` : `meta.fps=30`, `words[]`, `segments[]`, `is_strong`).

### F03 — FULGUR
- `src/Town.luau`, `src/Director.client.luau`, `CODEBASE/make_poses.py`, `build_place.py`, `qa_place.py`.
- `OUT/` : `place.rbxlx`, `poses.json`, `sheet.jpg`.

### F04-A — MACHINA (FIGÉE)
- `CODEBASE/render.py`, `mux.py` (partagé avec B). `OUT/` : `final.mp4`, `contact.jpg`, `render.v1.json`.
- Run de référence `51762133505` — `verdict: KEEP`.

### F04-B — BLENDER
- `F04_B_BLENDER/CODEBASE/` : `make_layout.py`, `scene.py`, `render_b.py`, `qa_prompt.md`, `simplify_glb.py`.
- `F04_B_BLENDER/assets/` : `rigs/` (7 `.blend` + add-on), `faces/` (382 PNG 2K), `decors/` (4 `.glb` simplifiés), `credits.json` (pending).
- `F04_B_BLENDER/OUT_B/` : `layout.json`, `frames_manifest.json`, `final.mp4`, `contact.jpg`, `render.v1.json`.
- `.github/workflows/f04-b-bender.yml` : Blender 4.2 + `opencode-ai`, `inputs.qa`, `inputs.limit_frames`.

---

*Nomenclature et discipline de tracking adaptées de `gyutedy/CRUSADER` (Black Templars).*
