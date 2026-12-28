# SPDX-License-Identifier: GPL-2.0-or-later
"""Local, atomic settings-file I/O; no file chooser required."""
from datetime import datetime
from pathlib import Path
import json
import os
import shutil
import tempfile


def settings_path(text):
    if not text or not text.strip():
        raise ValueError("Bitte einen Dateipfad eingeben.")
    path = Path(text.strip()).expanduser()
    if not path.is_absolute():
        path = Path.home() / path
    if path.suffix.lower() != '.json':
        raise ValueError("Bitte eine .json-Datei angeben.")
    if path.is_symlink():
        raise ValueError("Symbolische Verknüpfungen werden nicht als Sicherungsdatei verwendet.")
    return path


def load_snapshot(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Bitte eine vorhandene lokale Sicherungsdatei wählen.")
    if path.stat().st_size > 1024 * 1024:
        raise ValueError("Sicherungsdatei ist zu groß.")
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('format') != 'trackpad-steuerung' or data.get('version') != 1:
        raise ValueError("Die Datei ist keine Trackpad-Einstellungssicherung.")
    return data


def save_snapshot(path, snapshot):
    if path.is_symlink():
        raise ValueError("Symbolische Verknüpfungen werden nicht überschrieben.")
    if not path.parent.is_dir():
        raise ValueError("Der angegebene Ordner existiert nicht.")
    previous = None
    if path.exists():
        # Never overwrite an unrelated file. Preserve the previous settings.
        load_snapshot(path)
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        previous = path.with_name(path.stem + '.backup-' + stamp + path.suffix)
        with path.open('rb') as original, previous.open('xb') as copy:
            shutil.copyfileobj(original, copy)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.' + path.name + '.', delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(snapshot, stream, indent=2, ensure_ascii=False)
            stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return previous
