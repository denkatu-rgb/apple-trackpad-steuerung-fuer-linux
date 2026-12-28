#!/usr/bin/python3
import gi
import json
import math
import os
import re
import subprocess
from pathlib import Path
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib
from slider_guard import protect_scale
from settings_storage import settings_path, load_snapshot, save_snapshot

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
        try:
            import setup_extension
            setup_extension.initialize()
        except (OSError, RuntimeError, subprocess.SubprocessError, ValueError):
            pass  # The setup button remains available if initialization fails.
        win = Gtk.ApplicationWindow(application=self, title="Apple Trackpad Steuerung · 1.0.8")
        win.set_default_size(480, 440)
        win.set_size_request(360, 270)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.set_margin_top(10)
        switcher = Gtk.StackSwitcher(halign=Gtk.Align.CENTER)
        switcher.set_margin_bottom(8)
        stack = Gtk.Stack(vexpand=True, hexpand=True)
        stack.set_hhomogeneous(False)
        stack.set_vhomogeneous(False)
        switcher.set_stack(stack)
        root.append(switcher)
        root.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        root.append(stack)
        win.set_child(root)

        def page(key, title):
            body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            for side in ("top", "bottom", "start", "end"):
                getattr(body, "set_margin_" + side)(14)
            scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
            scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scroll.set_propagate_natural_height(False)
            scroll.set_child(body)
            stack.add_titled(scroll, key, title)
            return body

        def note(box, text):
            label = Gtk.Label(label=text, xalign=0, wrap=True)
            label.add_css_class("dim-label")
            box.append(label)

        def toggle_row(box, settings, key, title, description=None):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            text = Gtk.Label(label=title, xalign=0, hexpand=True, wrap=True)
            toggle = Gtk.Switch(valign=Gtk.Align.CENTER)
            if description:
                text.set_tooltip_text(description)
                toggle.set_tooltip_text(description)
            settings.bind(key, toggle, "active", Gio.SettingsBindFlags.DEFAULT)
            row.append(text)
            row.append(toggle)
            box.append(row)

        pointer = page("pointer", "Zeiger & Scrollen")
        self.add_slider(pointer, "Mauszeiger", "Zeigergeschwindigkeit für Touchpads in GNOME.",
                        self.pad, "speed", -1.0, 1.0, 0.05, lambda v: f"{v:+.2f}")
        if self.scroll_settings:
            self.add_slider(pointer, "Scrolltempo vertikal", "Systemweiter Faktor mit gepatchtem Mutter 46.2 / Wayland.",
                            self.scroll_settings, "vertical-factor", 0.02, 3.0, 0.01, lambda v: f"{v:.2f}×")
            self.add_slider(pointer, "Scrolltempo horizontal", "Systemweiter Faktor mit gepatchtem Mutter 46.2 / Wayland.",
                            self.scroll_settings, "horizontal-factor", 0.02, 3.0, 0.01, lambda v: f"{v:.2f}×")
            note(pointer, "Experimentelles Modul. Programme können trotz gleichem Faktor unterschiedlich schnell scrollen.")
            reset_scroll = Gtk.Button(label="Scrolltempo zurücksetzen", halign=Gtk.Align.START)
            def reset_scroll_values(*_):
                for key in ("vertical-factor", "horizontal-factor"):
                    self.scroll_settings.reset(key)
            reset_scroll.connect("clicked", reset_scroll_values)
            pointer.append(reset_scroll)
        else:
            note(pointer, "Systemweites Scrolltempo setzt das separate experimentelle Mutter-Modul voraus. Die App verändert keine Systembibliotheken.")
        for key, title in [("natural-scroll", "Natürliches Scrollen"),
                           ("tap-to-click", "Tippen zum Klicken"),
                           ("two-finger-scrolling-enabled", "Zwei-Finger-Scrollen")]:
            toggle_row(pointer, self.pad, key, title)
        note(pointer, "Reglerschutz: Scrollen nach 0,3 s Verweilen, Klicken und Ziehen sofort.")

        gestures = page("gestures", "Gesten")
        toggle_row(gestures, self.drag, "file-drag-enabled", "Drei Finger in GNOME Dateien ziehen",
                   "Experimentell. Über einer Datei oder einem Ordner mit drei Fingern ziehen und zum Ablegen loslassen.")
        toggle_row(gestures, self.drag, "desktop-drag-enabled", "Drei Finger auf dem Desktop ziehen",
                   "Experimentell für Zorin Desktop Icons und DING.")
        toggle_row(gestures, self.drag, "follow-window-pointer", "Zeiger beim Fensterziehen mitführen")
        self.add_slider(gestures, "Fenster ziehen", "Drei Finger an Titelleiste, Ecke oder Kante. Höhere Werte beschleunigen Ziehen und Größenänderung.",
                        self.drag, "drag-speed", 0.5, 3.0, 0.1, lambda v: f"{v:.1f}×")
        reset = Gtk.Button(label="Ziehgeschwindigkeit zurücksetzen", halign=Gtk.Align.START)
        reset.connect("clicked", lambda *_: self.drag.reset("drag-speed"))
        gestures.append(reset)
        gestures.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        toggle_row(gestures, self.drag, "four-finger-enabled", "Vier-Finger-Swipes")
        self.add_slider(gestures, "Empfindlichkeit der Vier-Finger-Gesten", "Kleinere Werte lösen die Geste nach einer kürzeren Bewegung aus.",
                        self.drag, "four-finger-threshold", 20.0, 160.0, 4.0, lambda v: f"{v:.0f}")
        note(gestures, "Aufwärts: Übersicht · Abwärts: Fenster · Links/Rechts: Arbeitsfläche")

        zoom = page("zoom", "Zoom & Firefox")
        from zoom_scroll import add_zoom_scroll
        add_zoom_scroll(self, zoom)

        setup = page("setup", "System & Sicherung")
        self.status = Gtk.Label(xalign=0, wrap=True)
        setup.append(self.status)
        self.setup_button = Gtk.Button(label="GNOME-Erweiterung einrichten", halign=Gtk.Align.START)
        self.setup_button.connect("clicked", self.setup_extension)
        setup.append(self.setup_button)
        overview_title = Gtk.Label(label="Aktuelle Systemeinstellungen", xalign=0)
        overview_title.add_css_class("title-3")
        setup.append(overview_title)
        self.overview = Gtk.Label(xalign=0, wrap=True)
        setup.append(self.overview)
        for settings in (self.pad, self.drag):
            settings.connect("changed", self.update_overview)
        self.update_overview()
        self.refresh_status()
        GLib.timeout_add_seconds(5, self.refresh_status)
        backup_label = Gtk.Label(label="Sicherungsdatei", xalign=0)
        setup.append(backup_label)
        document_dir = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS)
        folder = Path(document_dir) if document_dir and Path(document_dir).is_dir() else Path.home()
        path_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.backup_path = Gtk.Entry(hexpand=True)
        self.backup_path.set_width_chars(18)
        self.backup_path.set_text(str(folder / "Trackpad-Einstellungen.json"))
        self.backup_path.set_tooltip_text("Pfad der JSON-Sicherung. Kann direkt bearbeitet werden.")
        backup_label.set_mnemonic_widget(self.backup_path)
        choose = Gtk.Button(label="Datei wählen")
        choose.connect("clicked", self.browse_settings_file)
        path_row.append(self.backup_path)
        path_row.append(choose)
        setup.append(path_row)
        backup_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        save = Gtk.Button(label="Einstellungen sichern")
        load = Gtk.Button(label="Einstellungen laden")
        save.connect("clicked", lambda *_: self.process_settings_file(True))
        load.connect("clicked", lambda *_: self.process_settings_file(False))
        backup_row.append(save)
        backup_row.append(load)
        setup.append(backup_row)
        self.file_status = Gtk.Label(xalign=0, wrap=True, selectable=True)
        setup.append(self.file_status)
        note(setup, "Sichern schreibt direkt in die angegebene Datei. Eine bestehende Trackpad-Sicherung wird zusätzlich archiviert.")
        note(setup, "Apple Trackpad Steuerung für Linux 1.0.8 · Testversion")
        stack.set_visible_child_name("pointer")
        self.page_stack = stack
        win.present()

    def settings_snapshot(self):
        data = {
            "format": "trackpad-steuerung",
            "version": 1,
            "drag-speed": self.drag.get_double("drag-speed"),
            "follow-window-pointer": self.drag.get_boolean("follow-window-pointer"),
            "four-finger-enabled": self.drag.get_boolean("four-finger-enabled"),
            "four-finger-threshold": self.drag.get_double("four-finger-threshold"),
            "file-drag-enabled": self.drag.get_boolean("file-drag-enabled"),
            "desktop-drag-enabled": self.drag.get_boolean("desktop-drag-enabled"),
            "screen-magnifier-enabled": Gio.Settings.new("org.gnome.desktop.a11y.applications").get_boolean("screen-magnifier-enabled"),
            "magnifier-factor": Gio.Settings.new("org.gnome.desktop.a11y.magnifier").get_double("mag-factor"),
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
            if type(value) not in (int, float) or not math.isfinite(value) or not 0.02 <= value <= 3.0:
                raise ValueError("Ungültiger Wert für " + key)
        for key in ("file-drag-enabled", "desktop-drag-enabled", "follow-window-pointer", "four-finger-enabled"):
            if key in data and type(data[key]) is not bool:
                raise ValueError("Ungültiger Wert für " + key)
        if "four-finger-threshold" in data:
            value = data["four-finger-threshold"]
            if type(value) not in (int, float) or not math.isfinite(value) or not 20 <= value <= 160:
                raise ValueError("Ungültige Vier-Finger-Empfindlichkeit")
        if "screen-magnifier-enabled" in data and type(data["screen-magnifier-enabled"]) is not bool:
            raise ValueError("Ungültiger Lupenschalter")
        if "magnifier-factor" in data:
            value = data["magnifier-factor"]
            if type(value) not in (int, float) or not math.isfinite(value) or not 0.1 <= value <= 32:
                raise ValueError("Ungültiger Lupenfaktor")
        if "magnifier-factor" in data:
            Gio.Settings.new("org.gnome.desktop.a11y.magnifier").set_double("mag-factor", data["magnifier-factor"])
        if "screen-magnifier-enabled" in data:
            Gio.Settings.new("org.gnome.desktop.a11y.applications").set_boolean("screen-magnifier-enabled", data["screen-magnifier-enabled"])
        for key in ("file-drag-enabled", "desktop-drag-enabled", "follow-window-pointer", "four-finger-enabled"):
            if key in data:
                self.drag.set_boolean(key, data[key])
        if "four-finger-threshold" in data:
            self.drag.set_double("four-finger-threshold", data["four-finger-threshold"])
        for key in scroll_keys:
            self.scroll_settings.set_double(key, float(data[key]))
        self.drag.set_double("drag-speed", float(data["drag-speed"]))
        self.pad.set_double("speed", float(data["speed"]))
        for key in keys:
            self.pad.set_boolean(key, data[key])
        Gio.Settings.sync()

    def process_settings_file(self, save):
        try:
            path = settings_path(self.backup_path.get_text())
            if save:
                previous = save_snapshot(path, self.settings_snapshot())
                text = "Einstellungen gesichert: " + str(path)
                if previous:
                    text += "\nVorherige Sicherung: " + previous.name
            else:
                self.apply_snapshot(load_snapshot(path))
                text = "Einstellungen übernommen: " + str(path)
            self.file_status.set_text(text)
        except (OSError, ValueError, TypeError, UnicodeError) as error:
            self.file_status.set_text("Datei konnte nicht verarbeitet werden: " + str(error))

    def browse_settings_file(self, *_):
        # Optional click-to-browse; ordinary backup does not depend on portals.
        if getattr(self, "file_dialog", None) is not None:
            return
        dialog = Gtk.FileDialog(title="Trackpad-Sicherungsdatei auswählen", modal=True)
        self.file_dialog = dialog
        try:
            path = settings_path(self.backup_path.get_text())
            if path.parent.is_dir():
                dialog.set_initial_folder(Gio.File.new_for_path(str(path.parent)))
        except ValueError:
            pass
        def selected(source, result):
            try:
                file = source.open_finish(result)
                path = file.get_path() if file else None
                if path:
                    self.backup_path.set_text(path)
            except GLib.Error as error:
                if not error.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
                    self.file_status.set_text("Dateiauswahl fehlgeschlagen. Du kannst den Pfad direkt eingeben.")
            finally:
                self.file_dialog = None
        dialog.open(self.get_active_window(), None, selected)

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

    def update_overview(self, *_):
        yes = lambda value: "ein" if value else "aus"
        self.overview.set_text(
            "Zeiger: " + f'{self.pad.get_double("speed"):+.2f}' +
            "  ·  Ziehen: " + f'{self.drag.get_double("drag-speed"):.1f}×' +
            "\nTippen: " + yes(self.pad.get_boolean("tap-to-click")) +
            "  ·  Zwei-Finger-Scrollen: " + yes(self.pad.get_boolean("two-finger-scrolling-enabled")) +
            "\nNatürliches Scrollen: " + yes(self.pad.get_boolean("natural-scroll")) +
            "  ·  Ordnerziehen: " + yes(self.drag.get_boolean("file-drag-enabled")) +
            "  ·  Desktopziehen: " + yes(self.drag.get_boolean("desktop-drag-enabled")))

    def refresh_status(self):
        uuid = "trackpad-window-drag@codex.local"
        system = Path("/usr/share/gnome-shell/extensions") / uuid / "metadata.json"
        enabled = uuid in Gio.Settings.new("org.gnome.shell").get_strv("enabled-extensions")
        try:
            version = json.loads(system.read_text()).get("version", 0)
            result = subprocess.run(["gnome-extensions", "info", uuid],
                capture_output=True, text=True, timeout=3, env={**os.environ, "LC_ALL": "C"})
            loaded = re.search(r"^\s*Version:\s*(\d+)", result.stdout, re.MULTILINE)
            active = re.search(r"^\s*State:\s*ACTIVE\b", result.stdout, re.MULTILINE)
            ready = version == 8 and enabled and loaded and int(loaded.group(1)) == 8 and active
        except (OSError, ValueError, subprocess.TimeoutExpired):
            ready = False
        self.setup_button.set_visible(not ready)
        if ready:
            self.status.set_text("GNOME-Erweiterung 8 ist aktiv.")
        elif enabled:
            self.status.set_text("Erweiterung ist vorgemerkt. Bitte bei Bedarf abmelden und erneut anmelden.")
        else:
            self.status.set_text("Erweiterung noch nicht aktiv. Einrichtung starten oder beim nächsten GNOME-Login automatisch einrichten lassen.")
        self.status.add_css_class("dim-label")
        return GLib.SOURCE_CONTINUE

    def add_slider(self, box, title, description, settings, key, low, high, step, fmt):
        block = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        label = Gtk.Label(label=title, xalign=0, hexpand=True, wrap=True)
        label.set_tooltip_text(description)
        value = Gtk.Label(xalign=1)
        value.set_width_chars(7)
        header.append(label)
        header.append(value)
        block.append(header)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, step)
        scale.set_draw_value(False)
        protect_scale(scale)
        scale.set_hexpand(True)
        label.set_mnemonic_widget(scale)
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
        block.append(scale)
        box.append(block)
        return scale

if __name__ == "__main__":
    TrackpadApp().run(None)
