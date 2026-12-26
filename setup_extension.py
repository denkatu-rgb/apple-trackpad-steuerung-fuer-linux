#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-or-later
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from datetime import datetime
from gi.repository import Gio

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))
UUID = "trackpad-window-drag@codex.local"
DEST = DATA / "gnome-shell/extensions" / UUID
BACKUPS = DATA / "trackpad-steuerung-backups"

def main():
    version = subprocess.run(["gnome-shell", "--version"], capture_output=True, text=True, timeout=10)
    if version.returncode or not version.stdout.strip().startswith("GNOME Shell 46."):
        raise SystemExit("Diese Erweiterung benötigt GNOME Shell 46.")
    if not shutil.which("glib-compile-schemas"):
        raise SystemExit("glib-compile-schemas fehlt.")
    DEST.parent.mkdir(parents=True, exist_ok=True)
    BACKUPS.mkdir(parents=True, exist_ok=True)
    settings = Gio.Settings.new("org.gnome.shell")
    enabled = list(settings.get_strv("enabled-extensions"))
    backup = BACKUPS / ("flatpak-bridge-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        stage = Path(tmp) / UUID
        shutil.copytree(ROOT / "extension", stage)
        subprocess.run(["glib-compile-schemas", "--strict", str(stage / "schemas")], check=True)
        if DEST.exists():
            shutil.copytree(DEST, backup)
        try:
            if DEST.exists(): shutil.rmtree(DEST)
            shutil.copytree(stage, DEST)
            if UUID not in enabled:
                if not settings.set_strv("enabled-extensions", enabled + [UUID]):
                    raise RuntimeError("GNOME-Aktivierung fehlgeschlagen.")
                Gio.Settings.sync()
        except Exception:
            if DEST.exists(): shutil.rmtree(DEST)
            if backup.exists(): shutil.copytree(backup, DEST)
            raise
    return str(backup) if backup.exists() else None

if __name__ == "__main__":
    main()
