# SPDX-License-Identifier: GPL-2.0-or-later
"""Optional Firefox scroll preferences, written only on explicit request."""
import configparser
from datetime import datetime
import os
import re
from pathlib import Path
import tempfile

BEGIN = "# BEGIN Apple Trackpad Steuerung Scroll"
END = "# END Apple Trackpad Steuerung Scroll"

def profiles(home=None):
    supplied_home = home is not None
    home = Path.home() if home is None else Path(home)
    config = home / ".config" if supplied_home else Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    roots = [
        config / "mozilla/firefox",
        home / ".mozilla/firefox",
        home / "snap/firefox/common/.config/mozilla/firefox",
        home / "snap/firefox/common/.mozilla/firefox",
        home / ".var/app/org.mozilla.firefox/config/mozilla/firefox",
        home / ".var/app/org.mozilla.firefox/.mozilla/firefox",
    ]
    found = []
    for root in roots:
        ini = root / "profiles.ini"
        if not ini.is_file():
            continue
        config = configparser.ConfigParser(interpolation=None)
        try:
            config.read(ini, encoding="utf-8")
            for section in config.sections():
                if not section.startswith("Profile") or not config.has_option(section, "Path"):
                    continue
                raw = Path(config.get(section, "Path"))
                path = (root / raw if config.getboolean(section, "IsRelative", fallback=True) else raw).resolve()
                if path.is_dir() and all(path != item[1] for item in found):
                    found.append((config.get(section, "Name", fallback=section), path))
        except (OSError, ValueError, configparser.Error):
            continue
    return found

def read_managed(profile):
    target = Path(profile) / "user.js"
    if not target.is_file() or target.is_symlink():
        return (100, 100)
    try:
        text = target.read_text(encoding="utf-8")
        block = text.split(BEGIN, 1)[1].split(END, 1)[0]
        def value(axis):
            match = re.search(r'user_pref\("mousewheel\.default\.delta_multiplier_' + axis +
                              r'",\s*(\d+)\);', block)
            number = int(match.group(1)) if match else 100
            return number if 25 <= number <= 300 else 100
        return value("y"), value("x")
    except (OSError, UnicodeError, IndexError, ValueError):
        return (100, 100)

NATIVE_PREFS = ("apz.gtk.kinetic_scroll.enabled", "apz.overscroll.enabled")

def read_native(profile):
    """Only inspect the two documented preferences; user.js overrides prefs.js."""
    result = {key: True for key in NATIVE_PREFS}
    for name in ("prefs.js", "user.js"):
        target = Path(profile) / name
        if not target.is_file() or target.is_symlink():
            continue
        try:
            with target.open(encoding="utf-8") as f:
                for line in f:
                    for key in NATIVE_PREFS:
                        if key not in line:
                            continue
                        match = re.fullmatch(r'\s*user_pref\("'+re.escape(key)+r'",\s*(true|false)\);\s*', line)
                        if match:
                            result[key] = match.group(1) == "true"
        except (OSError, UnicodeError):
            continue
    return tuple(result[key] for key in NATIVE_PREFS)

def write_scroll(profile, vertical, horizontal, kinetic=None, overscroll=None):
    if not all(type(v) is int and 25 <= v <= 300 for v in (vertical, horizontal)):
        raise ValueError("Scrollwerte müssen zwischen 25 und 300 Prozent liegen.")
    if any(v is not None and type(v) is not bool for v in (kinetic, overscroll)):
        raise ValueError("Ungültiger Firefox-Schalter.")
    profile = Path(profile)
    if not profile.is_dir():
        raise ValueError("Firefox-Profil nicht gefunden.")
    target = profile / "user.js"
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError("user.js ist keine normale Datei.")
    original = target.read_bytes() if target.exists() else b""
    text = original.decode("utf-8")
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == BEGIN]
    ends = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == END]
    if starts or ends:
        if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
            raise ValueError("Der vorhandene Trackpad-Abschnitt ist unvollständig.")
        lines = lines[:starts[0]] + lines[ends[0] + 1:]
    text = "".join(lines)
    if text and not text.endswith("\n"):
        text += "\n"
    existing = read_native(profile)
    opts = [existing[0] if kinetic is None else kinetic, existing[1] if overscroll is None else overscroll]
    block = (f'{BEGIN}\n'
             f'user_pref("mousewheel.default.delta_multiplier_y", {vertical});\n'
             f'user_pref("mousewheel.default.delta_multiplier_x", {horizontal});\n')
    # The explicit save writes only these two documented native settings, preserving other user.js lines.
    for key, v in zip(NATIVE_PREFS, opts):
        block += f'user_pref("{key}", {str(v).lower()});\n'
    block += f'{END}\n' 
    backup = None
    if target.exists():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup = profile / ("user.js.trackpad-" + stamp + ".bak")
        with backup.open("xb") as f:
            f.write(original)
    mode = target.stat().st_mode & 0o777 if target.exists() else 0o600
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=profile, prefix=".trackpad-", delete=False) as f:
            temporary = Path(f.name)
            f.write((text + block).encode("utf-8"))
        os.chmod(temporary, mode)
        os.replace(temporary, target)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
    return backup
