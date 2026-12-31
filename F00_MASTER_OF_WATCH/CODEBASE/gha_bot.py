#!/usr/bin/env python3
import io
import json
import os
import time
import zipfile
from datetime import datetime, timezone

import httpx

from github_actions import GithubActions, human_status

CONFIG_PATH = "F00_MASTER_OF_WATCH/OUT/bot_config.json"
DEFAULT_REPO = "gyutedy/RUSTUDIO_SHORT"
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED = os.environ.get("TELEGRAM_ALLOWED_USER_ID", "")
API = f"https://api.telegram.org/bot{TOKEN}"
AUDIO_PATH = "F01_CERVEAU/OUT/audio_clean.mp3"
TIMING_PATH = "F02_GRIMALDUS/OUT/timing.json"


def tg(method, params=None, timeout=30):
    try:
        with httpx.Client(timeout=timeout) as c:
            r = c.post(f"{API}/{method}", json=params or {})
            return r.json()
    except Exception as exc:
        print(f"[tg] {method}: {exc!r}", flush=True)
        return {}


def send(chat_id, text):
    print(f"[tg] -> {str(text)[:140]}", flush=True)
    body = str(text)[:3900]
    base = {"chat_id": chat_id, "text": body, "disable_web_page_preview": True}
    try:
        with httpx.Client(timeout=20) as c:
            r = c.post(f"{API}/sendMessage", json=base)
            ok = False
            try:
                ok = bool(r.json().get("ok"))
            except Exception:
                pass
            if not ok and "http" not in body:
                c.post(f"{API}/sendMessage", json={**base, "parse_mode": "Markdown"})
    except Exception as exc:
        print("[tg] sendMessage:", exc, flush=True)


def send_doc(chat_id, filename, data, caption=""):
    fields = {"chat_id": str(chat_id)}
    if caption:
        fields["caption"] = caption[:1000]
    try:
        with httpx.Client(timeout=180) as c:
            c.post(f"{API}/sendDocument", data=fields,
                   files={"document": (filename, data, "application/octet-stream")})
    except Exception as exc:
        print("[tg] sendDocument:", exc, flush=True)


def send_photo(chat_id, filename, data, caption=""):
    fields = {"chat_id": str(chat_id)}
    if caption:
        fields["caption"] = caption[:1000]
    try:
        with httpx.Client(timeout=120) as c:
            c.post(f"{API}/sendPhoto", data=fields, files={"photo": (filename, data)})
    except Exception as exc:
        print("[tg] sendPhoto:", exc, flush=True)


def download_telegram_file(file_id):
    g = tg("getFile", {"file_id": file_id})
    path = (g.get("result") or {}).get("file_path")
    if not path:
        raise RuntimeError("getFile sans file_path")
    with httpx.Client(timeout=180) as c:
        r = c.get(f"https://api.telegram.org/file/bot{TOKEN}/{path}")
        r.raise_for_status()
        return r.content


def gh_client():
    return GithubActions(
        os.environ.get("GITHUB_TOKEN", ""),
        os.environ.get("GITHUB_REPO", DEFAULT_REPO),
        os.environ.get("GITHUB_REF") or "main",
        os.environ.get("GITHUB_PREFIX", ""),
    )


def load_config(gh):
    return gh.read_json_file(CONFIG_PATH) or {}


def save_config(gh, cfg):
    gh.put_file(CONFIG_PATH, json.dumps(cfg, ensure_ascii=False, indent=2), "ci(bot): state")


def new_run_id():
    return "RS_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")


def add_pending(cfg, run_id, frigate, chat_id):
    cfg.setdefault("pending", []).append(
        {"run_id": run_id, "frigate": frigate, "chat_id": chat_id}
    )


def release_link(zf):
    try:
        name = next(n for n in zf.namelist() if n.endswith("delivery.json"))
        d = json.loads(zf.read(name))
        return str(d.get("zip") or d.get("media") or "")
    except Exception:
        return ""


def deliver(gh, run_id, frigate, chat_id, st):
    concl = st.get("conclusion")
    url = st.get("html_url", "")
    if concl != "success":
        send(chat_id, f"❌ *{frigate}* échec ({concl}).\n{url}")
        return

    arts = []
    for _ in range(20):
        arts = gh.list_artifacts(run_id)
        if arts:
            break
        time.sleep(3)
    if not arts:
        send(chat_id, f"⚠️ *{frigate}* OK mais aucun artifact.\n{url}")
        return

    pref = {"F02": "timing-json", "F03": "scene", "F04": "final", "F04B": "final_b", "F04C": "final_c"}.get(frigate, "")
    art = next((a for a in arts if pref and a.get("name", "").startswith(pref)), None)
    art = art or max(arts, key=lambda a: a.get("size_in_bytes", 0))
    raw = gh.download_artifact_zip(art["id"])
    if not raw:
        send(chat_id, f"⚠️ *{frigate}* : artifact illisible.\n{url}")
        return

    zf = zipfile.ZipFile(io.BytesIO(raw))
    link = release_link(zf)
    msg = f"✅ *{frigate}* prêt"
    if link:
        msg += f"\n🔗 {link}"
    msg += f"\n{url}"
    send(chat_id, msg)

    if frigate == "F02":
        try:
            name = next(n for n in zf.namelist() if n.endswith("timing.json"))
            send_doc(chat_id, "timing.json", zf.read(name), caption="F02 — timing.json")
        except Exception as exc:
            print("[deliver] timing:", exc, flush=True)
    elif frigate == "F03":
        imgs = [n for n in zf.namelist() if n.lower().endswith((".jpg", ".png"))
                and "sheet" in n.lower()]
        for n in imgs[:2]:
            data = zf.read(n)
            if len(data) <= 9 * 1024 * 1024:
                send_photo(chat_id, os.path.basename(n), data, caption="planche F03")
    elif frigate in ("F04", "F04B", "F04C"):
        imgs = [n for n in zf.namelist() if n.lower().endswith((".jpg", ".png"))
                and "contact" in n.lower()]
        for n in imgs[:1]:
            data = zf.read(n)
            if len(data) <= 9 * 1024 * 1024:
                send_photo(chat_id, os.path.basename(n), data, caption=f"{frigate} — contact")
        vids = [n for n in zf.namelist() if n.lower().endswith(".mp4")]
        if vids:
            send(chat_id, f"🎬 Vidéo : {os.path.basename(vids[0])}")


def handle_run(text, chat_id, gh, cfg):
    import master_commands as m

    key, inputs = m.parse_run(text)
    if not key:
        send(chat_id, "Usage : /run F02 | /run F03 | /run F04 A|B")
        return
    if m.needs_gate(key) and cfg.get("gate") != "valide":
        send(chat_id, "⛔ Gate non validé. Fais /gate puis /oui.")
        return
    running = gh.busy_frigate()
    if running:
        send(chat_id, f"⏳ {running} tourne déjà. Attends la fin (/statut).")
        return

    run_id = cfg.get("run_id") or new_run_id()
    if key == "F02":
        if not gh.file_exists(AUDIO_PATH):
            send(chat_id, f"⛔ `{AUDIO_PATH}` introuvable.\n→ Envoie d'abord audio_clean.mp3 au bot.")
            return
        rid = gh.dispatch("F02", {"run_id": run_id, "fps": "30",
                                  "whisper_model": cfg.get("whisper_model", "medium")})
        cfg.update(run_id=run_id, last="F02", gate="ouvert")
        add_pending(cfg, rid, "F02", chat_id)
        send(chat_id, f"🔧 *F02 GRIMALDUS* lancé · run `{run_id}`\nRun : {rid}")
        return

    if key == "F03":
        total_frames = inputs.get("total_frames") or cfg.get("total_frames")
        if not total_frames:
            tj = gh.read_json_file(TIMING_PATH)
            if tj:
                total_frames = (tj.get("meta") or {}).get("total_frames")
        if not total_frames:
            send(chat_id, "⚠️ `total_frames` introuvable. Lance d'abord /run F02.")
            return
        rid = gh.dispatch("F03", {"run_id": run_id, "fps": "30",
                                  "total_frames": str(total_frames)})
        cfg.update(run_id=run_id, last="F03", gate="ouvert", total_frames=int(total_frames))
        add_pending(cfg, rid, "F03", chat_id)
        send(chat_id, f"🎬 *F03 FULGUR* lancé — {total_frames} frames · run `{run_id}`\nRun : {rid}")
        return

    if key in ("F04", "F04B", "F04C"):
        total_frames = cfg.get("total_frames") or 0
        engine = inputs.get("engine") or cfg.get("engine", "A")
        frigate = {"B": "F04B", "C": "F04C"}.get(engine, "F04")
        disp = {"run_id": run_id, "total_frames": str(total_frames)}
        if frigate == "F04B":
            disp["qa"] = "false"
            disp["limit_frames"] = "0"
        elif frigate == "F04C":
            disp["mode"] = "demo"
            disp["clip"] = ""
        rid = gh.dispatch(frigate, disp)
        cfg.update(run_id=run_id, last=frigate, engine=engine, gate="valide")
        add_pending(cfg, rid, frigate, chat_id)
        label = {"F04B": "F04-B BLENDER", "F04C": "F04-C TOWN"}.get(frigate, "F04-A MACHINA")
        send(chat_id, f"🎞️ *{label}* lancé · run `{run_id}`\nRun : {rid}")


def handle(text, chat_id, gh, cfg):
    import master_commands as m

    cmd = (text or "").strip().split()
    cmd = cmd[0].split("@")[0].lower() if cmd else ""

    if cmd in ("/start", "/aide", "/help", ""):
        send(chat_id, m.help_text())
    elif cmd in ("/statut", "/status"):
        lines = ["*Statut RUSTUDIO v3*", f"Gate : {cfg.get('gate', 'ouvert')}",
                 f"Moteur F04 : {cfg.get('engine', 'A')} (A=rustudio figé, B=Blender, C=Town)",
                 f"Dernière frégate : {cfg.get('last', '—')}",
                 f"Dernier run_id : {cfg.get('run_id', '—')}", ""]
        try:
            lines.append(f"Occupé : {gh.busy_frigate() or 'non'}")
            for fr in ("F02", "F03", "F04", "F04B", "F04C"):
                lines.append(f"{fr} : {human_status(gh.latest_for(fr))}")
        except Exception as exc:
            lines.append(f"(GitHub indisponible : {str(exc)[:120]})")
        send(chat_id, "\n".join(lines))
    elif cmd == "/gate":
        last = cfg.get("last", "")
        if last == "F02":
            nxt, body = "F03", "Valide `timing.json` (mots, strong, durée)."
        elif last == "F03":
            nxt, body = "F04", "Valide `sheet.jpg` (cadrage et éclairage)."
        else:
            nxt, body = "la suite", "Rien à valider — lance d'abord /run F02."
        send(chat_id, f"*Gate humain*\n{body}\n\n/oui pour autoriser {nxt}, ou /non.")
    elif cmd == "/oui":
        cfg["gate"] = "valide"
        send(chat_id, "✅ Gate validé.")
    elif cmd == "/non":
        cfg["gate"] = "ouvert"
        send(chat_id, "❌ Gate rejeté.")
    elif cmd == "/engine":
        parts = (text or "").strip().split()
        eng = parts[1].upper() if len(parts) > 1 else ""
        if eng in ("A", "B", "C"):
            cfg["engine"] = eng
            label = {"A": "rustudio figé", "B": "Blender", "C": "Town Story"}[eng]
            send(chat_id, f"✅ Moteur F04 = {eng} ({label}).")
        else:
            send(chat_id, "Usage : /engine A | /engine B | /engine C")
    elif cmd == "/smoke":
        if gh.busy_frigate():
            send(chat_id, "⏳ Une frégate tourne déjà.")
            return
        rid = gh.dispatch("SMOKE", {"run_id": new_run_id()})
        send(chat_id, f"🧪 *SMOKE* lancé (test 5 s) : {rid}")
    elif cmd == "/run":
        handle_run(text, chat_id, gh, cfg)
    else:
        send(chat_id, "Commande inconnue. Tape /aide.")


def process_update(update, gh, cfg):
    msg = update.get("message") or {}
    if not msg:
        return
    uid = int((msg.get("from") or {}).get("id", 0))
    if ALLOWED and str(uid) not in [x.strip() for x in ALLOWED.split(",") if x.strip()]:
        return
    chat = int((msg.get("chat") or {}).get("id", uid))
    text = msg.get("text", "") or ""

    doc = msg.get("document") or msg.get("audio") or msg.get("voice") or {}
    if doc:
        try:
            data = download_telegram_file(doc["file_id"])
            ok = gh.put_bytes(AUDIO_PATH, data, f"audio_clean.mp3 ({len(data) / 1e6:.2f} Mo)")
            send(chat, f"✅ Audio enregistré ({len(data) / 1e6:.2f} Mo) — {'OK' if ok else 'échec'}.")
        except Exception as exc:
            send(chat, f"❌ Audio erreur : {str(exc)[:200]}")
        return

    handle(text, chat, gh, cfg)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", default="")
    args = ap.parse_args()
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN absent")
    gh = gh_client()
    cfg = load_config(gh)

    if args.update:
        process_update(json.loads(args.update), gh, cfg)
        save_config(gh, cfg)
        print("[bot] update webhook traité", flush=True)
        return

    changed = False
    for item in list(cfg.get("pending", [])):
        st = gh.run_status(item["run_id"])
        if st.get("status") == "completed":
            try:
                deliver(gh, item["run_id"], item["frigate"], item["chat_id"], st)
            except Exception as exc:
                print("[deliver] erreur:", repr(exc), flush=True)
                send(item["chat_id"], f"❌ Livraison : {str(exc)[:200]}")
            cfg["pending"].remove(item)
            changed = True

    offset = int(cfg.get("offset") or 0)
    first = tg("getUpdates", {"offset": offset, "timeout": 5,
                              "allowed_updates": ["message"]}, timeout=15)
    if first.get("ok"):
        for _ in range(20):
            updates = (first if _ == 0 else tg(
                "getUpdates", {"offset": offset, "timeout": 5,
                               "allowed_updates": ["message"]}, timeout=15)).get("result") or []
            if not updates:
                break
            changed = True
            for update in updates:
                offset = max(offset, int(update.get("update_id", 0)) + 1)
                try:
                    process_update(update, gh, cfg)
                except Exception as exc:
                    print("[process]:", repr(exc), flush=True)
    else:
        print(f"[bot] getUpdates ignoré : {str(first.get('description'))[:90]}", flush=True)
    cfg["offset"] = offset
    if changed:
        save_config(gh, cfg)
    print(f"[bot] offset={offset} pending={len(cfg.get('pending', []))}", flush=True)


if __name__ == "__main__":
    main()
