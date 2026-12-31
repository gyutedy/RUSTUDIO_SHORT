# RUSTUDIO — In This Town (v3)

Short vertical 1080x1920 @30fps, "In this town" storyline, orchestrated from Telegram (F00) + Gemini Chat (F01) + GitHub Actions (F02/F03/F04). **F04 is a router with three exclusive render engines**: F04-A (rustudio, frozen), F04-B (Blender + deterministic `bpy`, ready to deploy, untouched), and F04-C (autonomous `town-story-engine`, own folder/assets/LICENSE).

## Frigates
| Frigate | Where | Owns | IN -> OUT |
|---|---|---|---|
| F00_MASTER_OF_WATCH | Cloudflare Worker + GitHub Actions | Telegram commands, gates, dispatch, delivery | update -> bot_config.json |
| F01_CERVEAU | Gemini Chat | story + voice | brief -> story.v1.json + audio_clean.mp3 |
| F02_GRIMALDUS | GitHub Actions | whisper word timing | audio_clean.mp3 -> timing.json |
| F03_FULGUR | GitHub Actions | place + poses + QA (A) | timing.json -> place.rbxlx + poses.json + sheet.jpg |
| F04 (router) | GitHub Actions | chooses A, B or C, exclusive | timing.json -> final.mp4 + render.v1.json |
| F04-A MACHINA | GitHub Actions | rustudio frames + mux + QA (FROZEN) | place + poses -> OUT_A/final.mp4 |
| F04-B BLENDER | GitHub Actions | bpy frames + mux + QA (READY, UNTOUCHED) | timing.json + assets -> OUT_B/final.mp4 |
| F04-C TOWN | GitHub Actions | autonomous town-story-engine | script + own assets -> OUT_C/ |

## Canonical contracts
- `audio_clean.mp3` is produced once by F01 and read by F02 and F04. Never edit after F02.
- `timing.json` (`rustudio.timing.v1`) is the single clock: `meta.fps = 30`, `words[]`, `segments[]`, `is_strong`, `meta.total_frames == round(meta.duration_seconds * 30)`.
- `Director.luau` (A) and `scene.py` (B) are pure functions of `t = frame / 30`. No `os.clock()`, no cumulative physics, no `math.random()`.
- `render.py` caps `shot_path` at 3000 poses per call (100s @30fps) and chunks beyond that.
- A, B and C write to **separate folders** (`F04_MACHINA/OUT/`, `F04_B_BLENDER/OUT_B/`, `F04_C_TOWN/OUT_C/`); never overwrite another engine's output.
- F04-B: DeepSeek (`opencode run`, free Zen model) produces only `layout.json` (camera framing, poses, QA fixes). `scene.py` (`bpy`) renders deterministically from `timing.json` + `layout.json` + frozen assets. DeepSeek never writes render code.
- F04-C is **fully autonomous**: `F04_C_TOWN/` is a self-contained copy of `town-story-engine-main` (own `make_video.py`, `bounce/`, `assets/`, `LICENSE`). Do not modify its files or graft it into B; drive it from `.github/workflows/f04-c-town.yml` and keep `LICENSE` + Sketchfab credits.

## Gates (human, re-armed)
1. F01 -> F02: operator approves script and silences.
2. F02 -> F03: `/gate` then `/oui` after reading `timing.json`.
3. F03 -> F04: `/gate` then `/oui` after reading `sheet.jpg`.

## Rules
- One active frigate at a time; `busy` is derived from real GitHub run status.
- One capability, one owner; **one router F04 with three exclusive sub-engines A/B/C**, never more than one active at once.
- `run_id = RS_YYYYMMDD_HHMM`. Secret names prefixed `rustudio-`.
- Secrets only in GitHub Secrets / Cloudflare Worker secrets, never in files or chat.
- Bot Telegram is dedicated to this project; never reuse another project's token.
- Determinism: `RUSTUDIO_DETERMINISTIC=1` for every render.
- Never claim a video delivered without readable file, verified duration and resolution (ffprobe).
