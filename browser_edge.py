# SPDX-License-Identifier: GPL-2.0-or-later
"""Opt-in launch with Chromium's built-in elastic overscroll, no profile edits."""
from pathlib import Path
import os
import shutil
import subprocess

COMMANDS = ("brave-origin", "brave-browser", "brave-browser-stable", "brave")
FLATPAK_ID = "com.brave.Browser"
FLAGS = ("--ozone-platform=wayland", "--enable-features=ElasticOverscroll", "--enable-threaded-compositing")

def flatpak_installed():
    if not shutil.which("flatpak"):
        return False
    try:
        return subprocess.run(["flatpak", "info", "--show-ref", FLATPAK_ID],
                              capture_output=True, timeout=5, check=False).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False

def find_brave():
    native = next((path for name in COMMANDS if (path := shutil.which(name))), None)
    if native:
        return native
    if flatpak_installed():
        return FLATPAK_ID
    return None

def flatpak_running():
    if not shutil.which("flatpak"):
        return False
    # Fail closed if Flatpak cannot enumerate its running instances.
    try:
        result = subprocess.run(["flatpak", "ps", "--columns=application"],
                                text=True, capture_output=True, timeout=5, check=True)
        return FLATPAK_ID in result.stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        return True

def brave_running(proc=Path('/proc')):
    if flatpak_running():
        return True
    for entry in proc.iterdir():
        if not entry.name.isdecimal(): continue
        try:
            if entry.stat().st_uid != os.getuid(): continue
            if (entry / 'comm').read_text().strip() in ("brave", "brave-origin", "brave-browser", "brave-browser-s"):
                return True
        except OSError:
            continue
    return False

def launch_brave(path):
    if not path or path != find_brave():
        raise ValueError("Brave ist nicht verfügbar.")
    if os.environ.get("XDG_SESSION_TYPE") != "wayland":
        raise ValueError("Der getestete Randfederungsmodus benötigt eine Wayland-Sitzung.")
    if brave_running():
        raise ValueError("Bitte Brave vollständig schließen, auch das Testfenster oder Hintergrundprozesse.")
    cmd = ["flatpak", "run", FLATPAK_ID] if path == FLATPAK_ID else [path]
    return subprocess.Popen([*cmd, *FLAGS], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
