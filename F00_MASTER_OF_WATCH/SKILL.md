---
name: f00-master-of-watch
description: >-
  Frégate F00 MASTER OF WATCH de RUSTUDIO. Bot Telegram execute par GitHub Actions
  (webhook instantane via Cloudflare Worker + polling 5 min). Unique point de
  commande : /run F02|F03|F04, /gate /oui /non, /statut, /smoke. Gate humain entre
  chaque frégate, verrou busy lu depuis le statut GitHub reel, aucun secret en clair.
---

# F00 MASTER OF WATCH — le veilleur

Une seule frégate de contrôle. Pilote F02, F03 et F04 **une par une**, depuis Telegram.

## Architecture
```
Telegram → Cloudflare Worker (/tg) → dispatch bot_webhook.yml → gha_bot.py --update "$UPDATE"
                                 ↘ bot_poll.yml (cron 5 min : getUpdates + deliver)
État : F00_MASTER_OF_WATCH/OUT/bot_config.json (commité au repo, aucun secret)
```

## Commandes
`/start` · `/aide` · `/statut` · `/run F02` · `/run F03` · `/run F04` · `/gate` · `/oui` · `/non` · `/smoke`

## Gardes et gates
- `/run F02` refuse si `F01_CERVEAU/OUT/audio_clean.mp3` absent.
- `total_frames` auto lu depuis `F02_GRIMALDUS/OUT/timing.json → meta.total_frames`.
- `/gate` → `/oui` obligatoire avant F03 (timing) et avant F04 (planche).
- `busy` = statut GitHub réel des workflows F02/F03/F04 (verrou non collant).
- Whitelist stricte `TELEGRAM_ALLOWED_USER_ID`, bot dédié au projet, secrets GitHub uniquement.

## Secrets (noms uniquement)
`TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_ID`, `GH_PAT` ; Worker Cloudflare : `TG_TOKEN`, `TG_SECRET`, `GH_PAT`.
