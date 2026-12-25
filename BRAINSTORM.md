# BRAINSTORM — Rustudio / In This Town

## Découverte du moment (`transcritpt.txt`)
Tuto « $0 » : **Open Code + DeepSeek V4.1 Flash (gratuit, limité dans le temps) + Blender MCP** → short « In this town » sans Studio ni générateur vidéo. Kit payant « Kreux Lab / Kux Lab », modèles Sketchfab, TTS local Kokoro, word-timings, 18 plans / 20 s, 1 mot à l'écran (mots forts en jaune), flash+SFX sur le clap, auto-QA par captures d'écran.

## Décision d'architecture : deux moteurs, un routeur
On ne détruit rien. **F04 devient un routeur** avec deux sous-frégates :
- **F04-A (rustudio)** — FIGÉ, référence historique, plus de développement.
- **F04-B (DeepSeek + Blender MCP)** — nouveau moteur, à construire plus tard.

Les deux consomment le **même `timing.json`** (`rustudio.timing.v1`, `meta.fps = 30`) comme horloge unique → comparaison pomme à pomme, et le reste de la chaîne (F00→F03) reste inchangé.

---

## F04-A — FIGÉ (lecture seule)

**Rôle** : moteur rustudio historique. On ne touche plus à son code, à ses workflows ni à sa place.

**État validé** (source de vérité : `render.v1.json` du run `51762133505`) :
- `final.mp4` 18,58 Mo, 48,7 s, 1461 frames, 1080×1920 @30 fps, 5 chunks, -14 LUFS, `verdict: KEEP`, `gaps: []`.
- `contact.jpg` 185 Ko, `render.v1.json` 358 o — tous trois en local dans `rustudio/`.
- Chaîne complète F00→F04 opérationnelle via GitHub Actions.
- Secret `GH_PAT` du dépôt réparé (token admin valide, `updated_at 2026-12-25`).

**Limites connues (acceptées, non corrigées)** :
1. Caméra trop près → un bras/torso gris bouche 60–80 % des plans.
2. `BodyColors` + `Decal` faces non appliqués → Noob gris par défaut, pas de visage (`Director.client.luau` corrigé en source mais jamais rebuild dans `place.rbxlx`, Rojo absent).
3. Captions hachées (`EMONDAY;G`, `T'SMY:K`, `RE;RANGER,`) → découpes Whisper + caractères parasites.
4. Bande noire en bas du cadre 1080×1920.

**Règle `AGENTS.md` à passer en v2 quand on codera** : « one capability, one owner; no second render engine » → « un seul routeur F04, sous-frégates A/B exclusives, sortie vers des chemins distincts (`OUT_A/`, `OUT_B/`) pour éviter tout écrasement de `final.mp4` ».

---

## F04-B — Brainstorm de conception (RIEN À CODER MAINTENANT)

### Principe
Reprendre la méthode du transcript : **Open Code + DeepSeek (gratuit) pilote Blender via MCP**, scénario/voix/timing inchangés en amont, rendu par Blender au lieu de rustudio. Pilotage et déclaration des résultats via **Telegram (F00)**.

### Contrat d'entrée (identique à F04-A, non négociable)
| Entrée | Producteur | Format |
|---|---|---|
| `audio_clean.mp3` | F01 | figé après F02, jamais modifié |
| `timing.json` | F02 | `rustudio.timing.v1`, `words[]`, `is_strong`, `meta.total_frames` |
| `story.v1.json` | F01 | idée + script (règle bête → escalate → twist) |

F04-B **ne recalcule jamais le timing** : il lit `timing.json` pour placer claps, flashs, freeze et captions au frame exact.

### Découpage en étapes (calqué sur le tuto, ordre imposé)
1. **Personnages d'abord** : 1 image côte à côte (grand-mère lunettes rouges, narrateur, père, prof, voleur). Correction des visages *avant* de construire quoi que ce soit d'autre.
2. **Lieux** : modèles Sketchfab gratuits (crédits auteurs à mettre en description), ~5 décors, changement rapide pour ne jamais lasser.
3. **Animation par tranches** : jamais le film entier d'un coup (brûle le quota gratuit). Commencer par les 3 premières secondes, valider, puis étendre.
4. **3 règles d'or** :
   - couper tout le temps (~0,9 plan/s : 18 plans / 20 s) ;
   - le personnage dont on parle toujours à l'écran, **visage visible** ;
   - personne ne reste immobile sauf sur le « pause » (c'est ça qui fait la blague).
5. **Auto-QA avant rendu** : capturer un still de **chaque plan**, le regarder, corriger (main dans une table, caméra dans un mur, membre flottant) avant de lancer les 480 images.
6. **Rendu** : ~480 PNG / 20 s (~1 h en local), puis `mux.py` (ffmpeg) → `final.mp4` + `contact.jpg` + `render.v1.json`, **même schéma de sortie que F04-A**.
7. **Edit** : 1 mot à la fois à l'écran, mots forts en jaune, flash + SFX sur chaque clap.

### Décisions ouvertes (à trancher avant de coder)
- **Où tourne Blender MCP ?**
  - *Option locale* : sur la machine de l'utilisateur, pilotée par Telegram via Open Code (fidèle au tuto, ~1 h / 20 s, pas de contrainte runner).
  - *Option CI* : installer Blender + MCP sur un runner GitHub (self-hosted ou `ubuntu-latest` avec apt blender) → automate mais plus lourd et dépend du GPU logiciel.
  - → **Recommandation** : démarrer en **local piloté Telegram**, CI seulement si le besoin se fait sentir.
- **Origine des assets** : kit « Kreux Lab » (payant) vs reconstruction maison + Sketchfab crédits. À décider avec l'utilisateur (« j'ai un moyen de tout mettre sur Telegram, je dirai plus tard »).
- **Modèle LLM** : DeepSeek V4.1 Flash gratuit dans Open Code maintenant ; contrats agnostiques →swap possible sans casser la chaîne.
- **Nommage des sorties** : `F04_MACHINA/OUT_B/` pour ne jamais écraser `OUT/` (F04-A figé).
- **Gates** : garder les gates humains existants (F01→F02, F02→F03, F03→F04) + nouveau gate `/gate b` avant rendu Blender ; `/engine a|b` pour choisir la sous-frégate depuis Telegram.
- **Métrique de comparaison** : même `timing.json` + même `render.v1.json` → comparer A vs B sur durée, résolution, `gaps`, et surtout `contact.jpg` (qualité visuelle).

### Ce qu'on ne refait pas
- F00 (bot Telegram) : on ajoute juste le routage `/engine`, pas de refonte.
- F01 / F02 : scénario + Whisper restent identiques.
- `mux.py`, `pilot.py`, `custos.py`, `render.v1.json` : réutilisés tels quels.

---

## Ce qu'on ne doit pas copier du tuto
- Dépendance à un modèle gratuit éphémère : nos contrats sont déjà agnostiques.
- « $0 » marketing (kit payant, « 1,6M en 4 mois » invérifiable, « construit en un matin » vs « des semaines de correction »).
- Le rendu d'un coup : procéder par tranches + auto-QA.

## Assets récupérés — `Content.zip` (vérifié, 14,56 Mo)
Téléchargé depuis Gumroad (`softgb.gumroad.com/l/robloxstarterrigs`, gratuit `price: 0.0`, par Softy / @ChillingParibes). Deux archives imbriquées :

**`Roblox Starter Rigs v1.2.zip`** (13,66 Mo décompressé) :
- 7 `.blend` : `Starter_Blocky_Rig`, `Starter_2.0_Rig`, `Starter_Boy_Rig`, `Starter_Girl_Rig`, `Starter_Man_Rig`, `Starter_Woman_Rig`, `Starter_Superhero_Rig`.
- Add-on Blender `Roblox Starter Rigs.py` + `__init__.py` : importe les 7 collections via `bpy`, réglages IK/FK, finger bones, Head Type, subdivs, Torso Bendiness.
- `README.txt` : usage perso + commercial OK, **redistribution/revente interdite même modifiée**.

**`Roblox HD Faces.zip`** (15,98 Mo décompressé) :
- **382 PNG**, dont **378 en 2000×2000 (2K)** — la page annonce « 4K », c'est en réalité 2K (suffisant pour 1080×1920).
- Classiques présents : `Classic Roblox Face.png`, `Classic Scared Noob.png`, `Friendly Smile.png`, `Shocked.png`, `Happy Wink.png`, etc.

**Impact F04-B** : vrais personnages riggés + 382 visages 2K → remplace avantageusement le Noob gris de F04-A. Reste à récupérer : **Blender** + **Blender MCP officiel** (`blender.org/lab/mcp-server/`) + **décors Sketchfab**. Kokoro écarté (F01/Gemini fournit déjà `audio_clean.mp3` + `timing.json`).

## Décors Sketchfab récupérés (`brainstorming roblox/sk/`, tous GLB v2 valides)
| Fichier | Taille | Meshes / Mats / Textures | Rôle |
|---|---|---|---|
| `low_poly_city_v2.glb` ⭐ | 3,89 Mo | 1 / 1 / 1 | **Plan d'ouverture `street`/`aerial` à `0.0 s`** (« In this town… ») |
| `modern_house_low_poly.glb` (+ `.blend` source dans `modern-house-low-poly.zip`) | 1,63 Mo | 3 / 2 / 1 | Maison |
| `classroom_model_1.glb` | 20,43 Mo | 88 / 32 / 16 | Classe |
| `low_poly_kitchen_with_surprise.glb` | 30,46 Mo | **2488** / 100 / 0 | Cuisine (⚠️ très lourd à importer/rendre) |

- Plan d'ouverture confirmé par les exemples `in-this-town-skill` : `0.0 s` = `street` ou `aerial` sur la 1ʳᵉ phrase « In this town, … », puis conséquence à `~1–2 s`.
- Manquants pour la version complète du tuto : **magasin**, **salon**, **pigeon**.
- **À récupérer** : auteur + licence (CC0/CC-BY) + URL Sketchfab de chaque modèle pour les crédits de description (obligatoire en CC-BY).

---

## Implémenté (build v2)
Choix de l'utilisateur : **(b) squelette `bpy` déterministe** (DeepSeek = cadrage/poses/QA uniquement), **cuisine simplifiée**, routage Telegram A/B maintenant, crédits + « moyen de tout mettre sur Telegram » plus tard.

- `AGENTS.md` v2 : routeur F04, sous-frégates A (figé) / B exclusives, `OUT_A/` vs `OUT_B/`.
- `F04_B_BLENDER/` :
  - `assets/rigs/` : 7 `.blend` + add-on + README (depuis `Content.zip`).
  - `assets/faces/` : 382 PNG 2K (exception `!F04_B_BLENDER/assets/faces/*.png` dans `.gitignore`).
  - `assets/decors/` : 4 `.glb` (ville ⭐, maison, classe, **cuisine simplifiée** 2488→100 meshes / 30,46→21 Mo via `CODEBASE/simplify_glb.py`), + `credits.json` (pending).
  - `CODEBASE/make_layout.py` → `rustudio.layout.v1` (27 plans depuis `timing.json`, plan 0 = ville, caméra ≥ 9 studs).
  - `CODEBASE/scene.py` → rendu `bpy` pur de `frame / 30`, importe rigs/faces/décors, poses déterministes.
  - `CODEBASE/render_b.py` → chunks (150 frames) + `frames_manifest.json` compatible `mux.py`.
  - `CODEBASE/qa_prompt.md` → prompt `opencode run` (DeepSeek V4.1 Flash Free), sortie `qa.json` uniquement.
- `.github/workflows/f04-b-bender.yml` : `setup-blender@v5` (4.2) + `opencode-ai`, QA optionnelle (`inputs.qa`), smoke (`inputs.limit_frames`), `mux.py` partagé, validation `pilot.py`/`custos.py --frigate F04B`, artefact `final_b`, release `F04B_<run_id>`.
- F00 : `WORKFLOWS["F04B"]`, `busy_frigate`, `/run F04 A|B`, `/engine A|B`, livraison `contact.jpg` + `final.mp4` de la bonne sous-frégate.
- `tools/custos.py` : `F04B` → `F04_B_BLENDER/OUT_B`.
- `GH_PAT` du dépôt réparé (token admin valide).

## Prochaine étape
1. Commit + push de la v2 (assets inclus, `git add -f` si besoin).
2. Smoke B : dispatch `f04-b-bender.yml` avec `limit_frames=90`, `qa=false` → vérifier `contact.jpg` (visage visible, caméra ≥ 9, pas de membre dans un mur).
3. Si le smoke est bon : `qa=true` (DeepSeek) puis rendu complet (~1461 frames).
4. Plus tard : crédits Sketchfab + « moyen de tout mettre sur Telegram ».
