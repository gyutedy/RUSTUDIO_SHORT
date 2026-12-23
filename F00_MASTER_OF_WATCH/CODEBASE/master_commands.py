FRIGATES = {
    "F02": "F02_GRIMALDUS — Whisper, audio_clean.mp3 -> timing.json",
    "F03": "F03_FULGUR — Rojo + rustudio + rhr -> place.rbxlx + poses.json + sheet.jpg",
    "F04": "F04_MACHINA — shot_path + ffmpeg -> final.mp4",
}

GATE_AFTER = "F02"

COMMANDS = {
    "/start": "Présentation du projet RUSTUDIO",
    "/aide": "Liste des commandes",
    "/run": "Lancer une frégate : /run F02 | /run F03 | /run F04",
    "/gate": "Afficher ce qu'il faut valider",
    "/oui": "Valider le gate courant",
    "/non": "Rejeter le gate courant",
    "/statut": "État des frégates et du gate",
    "/smoke": "Lancer le test 5 s (smoke.yml)",
}


def parse_run(text):
    parts = text.strip().split()
    if len(parts) < 2 or parts[0].lower() != "/run":
        return None, {}
    key = parts[1].upper()
    if key not in FRIGATES:
        return None, {}
    return key, {}


def needs_gate(key):
    return key.upper() in ("F03", "F04")


def help_text():
    lines = ["*RUSTUDIO — F00 Master of Watch*", ""]
    for cmd, desc in COMMANDS.items():
        lines.append(f"{cmd} — {desc}")
    lines.append("")
    lines.append("Frégates pilotées :")
    for key, desc in FRIGATES.items():
        lines.append(f"  {key} — {desc}")
    lines.append("")
    lines.append("Séquence : audio_clean.mp3 → /run F02 → /gate → /oui → /run F03 → /gate → /oui → /run F04")
    return "\n".join(lines)
