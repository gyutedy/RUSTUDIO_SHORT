# F00 — REFERENCE

## Fichiers
| Fichier | Rôle |
|---|---|
| `CODEBASE/gha_bot.py` | bot Telegram (webhook + poll + deliver), stdlib + httpx |
| `CODEBASE/github_actions.py` | dispatch / suivi / lecture-écriture fichiers / artifacts (stdlib) |
| `CODEBASE/master_commands.py` | table des commandes et gates |
| `OUT/bot_config.json` | état : offset, gate, run_id, last, total_frames, pending |

## Workflows pilotés
| Frégate | Workflow | Inputs |
|---|---|---|
| F02 | `f02-timing.yml` | `run_id`, `fps`, `whisper_model` |
| F03 | `f03-scene.yml` | `run_id`, `fps`, `total_frames` |
| F04 | `f04-render.yml` | `run_id`, `total_frames` |
| SMOKE | `smoke.yml` | `run_id` |

## run_id
`RS_AAAAMMJJ_HHMM` (UTC), mémorisé dans `bot_config.json` jusqu'au gate suivant.

## Séquence canonique
1. F01 (Gemini Chat) produit `story.v1.json` + `audio_clean.mp3`, gate humain local.
2. Envoi de `audio_clean.mp3` au bot → `put_bytes(F01_CERVEAU/OUT/audio_clean.mp3)`.
3. `/run F02` → `/statut` → `/gate` → `/oui`.
4. `/run F03` → `/statut` → `/gate` (planche `sheet.jpg`) → `/oui`.
5. `/run F04` → `/statut` → réception `final.mp4` + lien Release.

## Bot
`@Rustudiowatch_32bot` (id `8859663899`), dédié au projet. Webhook supprimé au départ → `bot_poll.yml` (cron 5 min) suffit ; le Cloudflare Worker `/setup` pose le webhook quand il est déployé.

## Secrets
GitHub Actions : `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_ID`, `GH_PAT`. Aucune clé Gemini : F01 fournit `audio_clean.mp3` prêt (voix + musique). Le token Telegram n'est jamais écrit dans un fichier du dépôt.
Cloudflare Worker : `TG_TOKEN`, `TG_SECRET`, `GH_PAT` (`wrangler secret put`).
Jamais de token dans les fichiers ni le chat. Préfixe `rustudio-`.

## Livraison
Les workflows créent une GitHub Release et déposent un `delivery.json` dans l'artifact.
`deliver()` récupère l'artifact, envoie `timing.json` (F02), la planche (F03) et le lien vidéo (F04).
