#!/usr/bin/python3
import gi
import json
import math
import re
import subprocess
from pathlib import Path
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib

SCHEMA = "org.gnome.shell.extensions.trackpad-window-drag"
TOUCHPAD = "org.gnome.desktop.peripherals.touchpad"

class TrackpadApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.trackpadsteuerung.Trackpad.Native",
                         flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_activate(self):
        if self.props.active_window:
            self.props.active_window.present()
            return
        source = Gio.SettingsSchemaSource.new_from_directory(
            str(Path(__file__).resolve().parent / "extension" / "schemas"),
            Gio.SettingsSchemaSource.get_default(), False)
        self.drag = Gio.Settings.new_full(source.lookup(SCHEMA, False), None, None)
        self.pad = Gio.Settings.new(TOUCHPAD)
        scroll_schema = Gio.SettingsSchemaSource.get_default().lookup("org.gnome.mutter.trackpad-scroll", True)
        self.scroll_settings = Gio.Settings.new_full(scroll_schema, None, None) if scroll_schema else None
        win = Gtk.ApplicationWindow(application=self, title="Trackpad-Steuerung")
        win.set_default_size(520, 440)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        outer.set_margin_top(24)
        outer.set_margin_bottom(24)
        outer.set_margin_start(24)
        outer.set_margin_end(24)
        scroll = Gtk.ScrolledWindow()
        scroll.set_child(outer)
        win.set_child(scroll)
        title = Gtk.Label(label="Trackpad-Steuerung 1.0", xalign=0)
        title.add_css_class("title-1")
        outer.append(title)
        self.status = Gtk.Label(xalign=0, wrap=True)
        outer.append(self.status)
        self.setup_button = Gtk.Button(label="GNOME-Erweiterung einrichten", halign=Gtk.Align.START)
        self.setup_button.connect("clicked", self.setup_extension)
        outer.append(self.setup_button)
        self.refresh_status()
        GLib.timeout_add_seconds(5, self.refresh_status)
        self.add_slider(outer, "Fenster ziehen", 
                        "Drei Finger an Titelleiste, Ecke oder Kante. Höhere Werte beschleunigen Ziehen und Größenänderung.",
                        self.drag, "drag-speed", 0.5, 3.0, 0.1, lambda v: f"{v:.1f}×")
        self.add_slider(outer, "Mauszeiger",
                        "Zeigergeschwindigkeit für Touchpads in GNOME.",
                        self.pad, "speed", -1.0, 1.0, 0.05, lambda v: f"{v:+.2f}")
        if self.scroll_settings:
            self.add_slider(outer, "Scrolltempo vertikal (experimentell)",
                            "Benötigt den gepatchten Mutter 46.2.",
                            self.scroll_settings, "vertical-factor", 0.25, 3.0, 0.05, lambda v: f"{v:.2f}×")
            self.add_slider(outer, "Scrolltempo horizontal (experimentell)",
                            "Benötigt den gepatchten Mutter 46.2.",
                            self.scroll_settings, "horizontal-factor", 0.25, 3.0, 0.05, lambda v: f"{v:.2f}×")
        for key, label in [("natural-scroll", "Natürliches Scrollen"),
                           ("tap-to-click", "Tippen zum Klicken"),
                           ("two-finger-scrolling-enabled", "Zwei-Finger-Scrollen")]:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            text = Gtk.Label(label=label, xalign=0, hexpand=True)
            toggle = Gtk.Switch(valign=Gtk.Align.CENTER)
            self.pad.bind(key, toggle, "active", Gio.SettingsBindFlags.DEFAULT)
            row.append(text)
            row.append(toggle)
            outer.append(row)
        reset = Gtk.Button(label="Ziehgeschwindigkeit zurücksetzen", halign=Gtk.Align.START)
        reset.connect("clicked", lambda *_: self.drag.reset("drag-speed"))
        outer.append(reset)
        note = Gtk.Label(label="Zoom und Scrollverhalten können zusätzlich von der Anwendung abhängen.",
                         xalign=0, wrap=True)
        note.add_css_class("dim-label")
        outer.append(note)
        backup_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        save = Gtk.Button(label="Einstellungen sichern")
        load = Gtk.Button(label="Einstellungen laden")
        save.connect("clicked", lambda *_: self.choose_settings_file(True))
        load.connect("clicked", lambda *_: self.choose_settings_file(False))
        backup_row.append(save)
        backup_row.append(load)
        outer.append(backup_row)
        self.file_status = Gtk.Label(xalign=0, wrap=True)
        outer.append(self.file_status)
        win.present()

    def settings_snapshot(self):
        data = {
            "format": "trackpad-steuerung",
            "version": 1,
            "drag-speed": self.drag.get_double("drag-speed"),
            "speed": self.pad.get_double("speed"),
            "natural-scroll": self.pad.get_boolean("natural-scroll"),
            "tap-to-click": self.pad.get_boolean("tap-to-click"),
            "two-finger-scrolling-enabled": self.pad.get_boolean("two-finger-scrolling-enabled"),
        }
        if self.scroll_settings:
            for key in ("vertical-factor", "horizontal-factor"):
                data[key] = self.scroll_settings.get_double(key)
        return data

    def apply_snapshot(self, data):
        if not isinstance(data, dict) or data.get("format") != "trackpad-steuerung" or data.get("version") != 1:
            raise ValueError("Unbekanntes Sicherungsformat.")
        for key, low, high in [("drag-speed", 0.5, 3.0), ("speed", -1.0, 1.0)]:
            v = data.get(key)
            if type(v) not in (int, float) or not math.isfinite(v) or not low <= v <= high:
                raise ValueError("Ungültiger Wert für " + key)
        keys = ["natural-scroll", "tap-to-click", "two-finger-scrolling-enabled"]
        if any(type(data.get(k)) is not bool for k in keys):
            raise ValueError("Ungültige Schalterwerte.")
        scroll_keys = [key for key in ("vertical-factor", "horizontal-factor") if key in data]
        if scroll_keys and not self.scroll_settings:
            raise ValueError("Diese Sicherung benötigt das experimentelle Scrollmodul.")
        for key in scroll_keys:
            value = data[key]
            if type(value) not in (int, float) or not math.isfinite(value) or not 0.25 <= value <= 3.0:
                raise ValueError("Ungültiger Wert für " + key)
        for key in scroll_keys:
            self.scroll_settings.set_double(key, float(data[key]))
        self.drag.set_double("drag-speed", float(data["drag-speed"]))
        self.pad.set_double("speed", float(data["speed"]))
        for key in keys:
            self.pad.set_boolean(key, data[key])
        Gio.Settings.sync()

    def choose_settings_file(self, save):
        action = Gtk.FileChooserAction.SAVE if save else Gtk.FileChooserAction.OPEN
        dialog = Gtk.FileChooserNative.new(
            "Trackpad-Einstellungen sichern" if save else "Trackpad-Einstellungen laden",
            self.get_active_window(), action, "_Speichern" if save else "_Öffnen", "_Abbrechen")
        if save:
            dialog.set_current_name("Trackpad-Einstellungen.json")
        def responded(chooser, response):
            if response == Gtk.ResponseType.ACCEPT:
                try:
                    file = chooser.get_file()
                    path = file.get_path() if file else None
                    if not path:
                        raise ValueError("Bitte eine lokale Datei wählen.")
                    if save:
                        Path(path).write_text(json.dumps(self.settings_snapshot(), indent=2) + "\n", encoding="utf-8")
                        self.file_status.set_text("Einstellungen wurden gesichert.")
                    else:
                        data = json.loads(Path(path).read_text(encoding="utf-8"))
                        self.apply_snapshot(data)
                        self.file_status.set_text("Einstellungen wurden übernommen.")
                except (OSError, ValueError, TypeError) as error:
                    self.file_status.set_text("Datei konnte nicht verarbeitet werden: " + str(error))
            chooser.destroy()
        dialog.connect("response", responded)
        dialog.show()

    def setup_extension(self, *_):
        try:
            import setup_extension
            backup = setup_extension.main()
            message = "Erweiterung eingerichtet. Bitte abmelden und erneut anmelden."
            if backup:
                message += " Die vorherige Version wurde gesichert."
            self.status.set_text(message)
            self.setup_button.set_visible(False)
        except Exception as error:
            self.status.set_text("Einrichtung fehlgeschlagen: " + str(error))

    def refresh_status(self):
        try:
            result = subprocess.run(
                ["gnome-extensions", "info", "trackpad-window-drag@codex.local"],
                capture_output=True, text=True, timeout=3)
            match = re.search(r"^\s*Version:\s*(\d+)", result.stdout, re.MULTILINE)
            if result.returncode != 0 or not match:
                message = "GNOME hat die Erweiterung noch nicht geladen. Bitte ab- und wieder anmelden."
            elif int(match.group(1)) < 4:
                message = "GNOME verwendet noch eine ältere Erweiterung. Bitte einmal ab- und wieder anmelden, um die aktuelle Version zu laden."
            elif not re.search(r"^\s*State:\s*ACTIVE\b", result.stdout, re.MULTILINE):
                message = "GNOME meldet die Erweiterung nicht als aktiv. Bitte einmal ab- und wieder anmelden."
            else:
                message = "Die Erweiterung mit Geschwindigkeitsregler ist aktiv."
        except (OSError, subprocess.TimeoutExpired):
            message = "Der Status der GNOME-Erweiterung konnte nicht geprüft werden."
        try:
            import json
            import os
            data_home = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))
            path = data_home / "gnome-shell/extensions/trackpad-window-drag@codex.local"
            metadata = json.loads((path / "metadata.json").read_text())
            installed = metadata.get("version", 0) >= 4 and (path / "settingsBridge.js").is_file()
        except (OSError, ValueError, TypeError):
            installed = False
        enabled = "trackpad-window-drag@codex.local" in Gio.Settings.new("org.gnome.shell").get_strv("enabled-extensions")
        self.setup_button.set_visible(not installed or not enabled)
        if installed and not enabled:
            message = "Bitte die Erweiterung über die Schaltfläche aktivieren."
        if not installed:
            message = "Bitte die GNOME-Erweiterung einmal über die Schaltfläche einrichten."
        self.status.set_text(message)
        self.status.add_css_class("dim-label")
        return GLib.SOURCE_CONTINUE

    def add_slider(self, box, title, description, settings, key, low, high, step, fmt):
        label = Gtk.Label(label=title, xalign=0)
        label.add_css_class("title-3")
        box.append(label)
        desc = Gtk.Label(label=description, xalign=0, wrap=True)
        desc.add_css_class("dim-label")
        box.append(desc)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, step)
        scale.set_draw_value(False)
        scale.set_hexpand(True)
        value = Gtk.Label()
        value.set_width_chars(7)
        scale.set_value(settings.get_double(key))
        value.set_text(fmt(scale.get_value()))
        def changed(widget):
            v = widget.get_value()
            value.set_text(fmt(v))
            if abs(settings.get_double(key) - v) > 0.00001:
                settings.set_double(key, v)
        def external(*_):
            v = settings.get_double(key)
            if abs(scale.get_value() - v) > 0.00001:
                scale.set_value(v)
            value.set_text(fmt(v))
        scale.connect("value-changed", changed)
        settings.connect("changed::" + key, external)
        row.append(scale)
        row.append(value)
        box.append(row)

if __name__ == "__main__":
    TrackpadApp().run(None)
