# SPDX-License-Identifier: GPL-2.0-or-later
"""One-step undo for explicit Tracky actions (never external changes)."""
import time

class ChangeHistory:
    def __init__(self):
        self.entries = []
        self.description = ""
        self.last_at = 0.0

    @staticmethod
    def _read(settings, key):
        return settings.get_value(key), settings.get_user_value(key)

    def set(self, settings, key, value, description, coalesce=False):
        if not settings.is_writable(key):
            return False
        previous = self._read(settings, key)
        if previous[0] == value:
            return True
        if not settings.set_value(key, value):
            return False
        current = self._read(settings, key)
        now = time.monotonic()
        if (coalesce and len(self.entries) == 1 and self.entries[0][:2] == (settings, key)
                and self.entries[0][3] == previous and now - self.last_at < .8):
            previous = self.entries[0][2]
        self.entries = [(settings, key, previous, current)]
        self.last_at = now
        self.description = description
        return True

    def reset(self, settings, keys, description):
        entries = []
        for key in keys:
            if not settings.is_writable(key):
                continue
            previous = self._read(settings, key)
            if previous[1] is None:
                continue
            settings.reset(key)
            current = self._read(settings, key)
            if current != previous:
                entries.append((settings, key, previous, current))
        if entries:
            self.entries = entries
            self.last_at = 0.0
            self.description = description
        return bool(entries)

    def record(self, before, description):
        entries = [(settings, key, previous, self._read(settings, key))
                   for settings, key, previous in before
                   if self._read(settings, key) != previous]
        if entries:
            self.entries = entries
            self.last_at = 0.0
            self.description = description

    def undo(self):
        if not self.entries:
            return False, "Keine Änderung zum Rückgängigmachen."
        entries, description = self.entries, self.description
        self.entries = []
        self.description = ""
        # If a Zorin control or another program modified these values since the
        # Tracky action, do not overwrite that newer choice.
        if any(not s.is_writable(k) or self._read(s, k) != current
               for s, k, previous, current in entries):
            return False, "Systemwerte wurden inzwischen geändert. Nichts zurückgesetzt."
        for s, k, previous, current in entries:
            old_user = previous[1]
            if old_user is None:
                s.reset(k)
            elif not s.set_value(k, old_user):
                return False, "Rückgängig nicht vollständig möglich."
        return True, description + " rückgängig gemacht."
