#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-or-later
import json
import os
from pathlib import Path
import shutil
import subprocess
from datetime import datetime
import sys
from gi.repository import Gio

UUID = "trackpad-window-drag@codex.local"
VERSION = 8
DATA = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))
STATE = Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local/state")))
DEST = DATA / "gnome-shell/extensions" / UUID
SYSTEM = Path("/usr/share/gnome-shell/extensions") / UUID
BACKUPS = DATA / "trackpad-steuerung-backups"
MARKER = STATE / "trackpad-steuerung" / ("initialized-" + str(VERSION))

def main():
    version = subprocess.run(["gnome-shell", "--version"], capture_output=True, text=True, timeout=10)
    if version.returncode or not version.stdout.strip().startswith("GNOME Shell 46."):
        raise RuntimeError("Diese Erweiterung benötigt GNOME Shell 46.")
    metadata = json.loads((SYSTEM / "metadata.json").read_text())
    if metadata.get("version") != VERSION:
        raise RuntimeError("Die Systemerweiterung wurde nicht vollständig installiert.")
    settings = Gio.Settings.new("org.gnome.shell")
    enabled = list(settings.get_strv("enabled-extensions"))
    backup = None
    if DEST.exists():
        BACKUPS.mkdir(parents=True, exist_ok=True)
        backup = BACKUPS / ("user-extension-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        shutil.move(str(DEST), str(backup))
    try:
        if UUID not in enabled:
            if not settings.set_strv("enabled-extensions", enabled + [UUID]):
                raise RuntimeError("GNOME-Aktivierung fehlgeschlagen.")
            Gio.Settings.sync()
    except Exception:
        if backup:
            DEST.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(backup), str(DEST))
        raise
    return str(backup) if backup else None

def initialize():
    if "GNOME" not in os.environ.get("XDG_CURRENT_DESKTOP", "").upper() and \
       "ZORIN" not in os.environ.get("XDG_CURRENT_DESKTOP", "").upper():
        return
    if os.environ.get("XDG_SESSION_TYPE") != "wayland" or MARKER.exists():
        return
    main()
    MARKER.parent.mkdir(parents=True, exist_ok=True)
    MARKER.write_text("initialized\n")

if __name__ == "__main__":
    if "--initialize" in sys.argv:
        initialize()
    else:
        main()
