FRIGATES = {
    "F02": "F02_GRIMALDUS — Whisper, audio_clean.mp3 -> timing.json",
    "F03": "F03_FULGUR — Rojo + rustudio + rhr -> place.rbxlx + poses.json + sheet.jpg",
    "F04": "F04-A MACHINA — rustudio (FIGÉ) -> OUT_A/final.mp4",
    "F04B": "F04-B BLENDER — bpy + DeepSeek QA -> OUT_B/final.mp4",
    "F04C": "F04-C TOWN — moteur Town Story autonome -> OUT_C/",
}

GATE_AFTER = "F02"

COMMANDS = {
    "/start": "Présentation du projet RUSTUDIO",
    "/aide": "Liste des commandes",
    "/run": "Lancer : /run F02 | /run F03 | /run F04 A|B|C (A=rustudio figé, B=Blender, C=Town)",
    "/engine": "Choisir le moteur de rendu : /engine A | /engine B | /engine C",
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
    engine = parts[2].upper() if len(parts) > 2 else ""
    if key == "F04" and engine in ("B", "BLENDER"):
        return "F04B", {"engine": "B"}
    if key == "F04" and engine in ("C", "TOWN"):
        return "F04C", {"engine": "C"}
    if key == "F04B":
        return "F04B", {"engine": "B"}
    if key == "F04C":
        return "F04C", {"engine": "C"}
    if key not in FRIGATES:
        return None, {}
    if key == "F04":
        return "F04", {"engine": "A"}
    return key, {}


def needs_gate(key):
    return key.upper() in ("F03", "F04", "F04B", "F04C")


def help_text():
    lines = ["*RUSTUDIO — F00 Master of Watch (v3)*", ""]
    for cmd, desc in COMMANDS.items():
        lines.append(f"{cmd} — {desc}")
    lines.append("")
    lines.append("Frégates pilotées :")
    for key, desc in FRIGATES.items():
        lines.append(f"  {key} — {desc}")
    lines.append("")
    lines.append("Séquence : audio_clean.mp3 → /run F02 → /gate → /oui → /run F03 → /gate → /oui → /run F04 A|B|C")
    return "\n".join(lines)
