# RUSTUDIO — In This Town (v1)

Shorts Roblox-style « In this town » 1080x1920 @30fps, 100% en code (rustudio + Luau), pilotés depuis Telegram (F00) + Gemini Chat (F01) + GitHub Actions (F02/F03/F04). Voir `AGENTS.md` pour les règles et `F00_MASTER_OF_WATCH/REFERENCE.md` pour la séquence complète.

## Démarrage
1. Créer le dépôt public `gyutedy/RUSTUDIO_SHORT` et pousser ce dossier.
2. Secrets GitHub : `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_ID`, `GH_PAT` (repo + workflow). Aucune clé Gemini : F01 fournit les assets audio prêts à l'emploi.
3. Bot Telegram dédié **`@Rustudiowatch_32bot`** (id `8859663899`, webhook supprimé → polling `bot_poll.yml` actif). Pour passer en webhook instantané : `cloudflare/tg_worker.js` (`wrangler secret put TG_TOKEN / TG_SECRET / GH_PAT`, puis GET `/setup`). Le token ne doit jamais être écrit dans un fichier : uniquement dans le secret GitHub `TELEGRAM_BOT_TOKEN`.
4. Lancer `/smoke`, puis F01 (Gemini Chat) → envoi `audio_clean.mp3` → `/run F02` → `/gate` `/oui` → `/run F03` → `/gate` `/oui` → `/run F04`.
