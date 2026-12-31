# SPDX-License-Identifier: GPL-2.0-or-later
"""Native controls and relative application profiles; independent of external projects."""
import math
import re
import uuid

PAD_CHOICES = {
    "click-method": ("Rechtsklick (physisch)", ("default", "fingers", "areas", "none"),
                     ("Systemstandard", "Zwei Finger", "Klickbereiche", "Aus")),
    "tap-button-map": ("Tippen mit mehreren Fingern", ("default", "lrm", "lmr"),
                       ("Systemstandard", "1 links · 2 rechts · 3 Mitte", "1 links · 2 Mitte · 3 rechts")),
    "accel-profile": ("Zeigerbeschleunigung", ("default", "adaptive", "flat"),
                      ("Systemstandard", "Adaptiv", "Linear")),
}
PAD_TOGGLES = {
    "tap-and-drag": "Tippen und Ziehen",
    "tap-and-drag-lock": "Ziehsperre",
    "disable-while-typing": "Beim Tippen auf der Tastatur deaktivieren",
}
PRESETS = {
    "Dateien (Nautilus)": "org.gnome.nautilus",
    "Firefox": "firefox",
    "Firefox (Flatpak)": "org.mozilla.firefox",
    "Brave": "brave-browser",
    "Brave (Flatpak)": "com.brave.browser",
    "Chromium": "chromium",
    "Chrome": "google-chrome",
    "Thunderbird": "thunderbird",
}

def app_id(value):
    value = value.strip().lower().removesuffix(".desktop")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,199}", value):
        raise ValueError("Bitte eine gültige Programm-ID eingeben.")
    return value

def validate_profiles(value):
    if not isinstance(value, dict) or len(value) > 250:
        raise ValueError("Ungültige Programmprofile.")
    result = {}
    for key, pair in value.items():
        if not isinstance(key, str) or not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("Ungültiges Programmprofil.")
        if any(type(x) not in (int, float) or not math.isfinite(x) or not 0.1 <= x <= 3.0 for x in pair):
            raise ValueError("Profilfaktor muss zwischen 0,10 und 3,00 liegen.")
        canonical = app_id(key)
        if canonical in result:
            raise ValueError("Doppelte Programm-ID.")
        result[canonical] = tuple(float(x) for x in pair)
    return result

def compact_dropdown(Gtk, names):
    # Long app IDs and profile paths must not dictate the window width.
    from gi.repository import Pango
    choice = Gtk.DropDown.new_from_strings(names)
    choice.set_hexpand(True)
    factory = Gtk.SignalListItemFactory()
    def setup(_factory, item):
        label = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        label.set_max_width_chars(32)
        item.set_child(label)
    def bind(_factory, item):
        label = item.get_child()
        value = item.get_item().get_string()
        label.set_text(value)
        label.set_tooltip_text(value)
    factory.connect("setup", setup)
    factory.connect("bind", bind)
    choice.set_factory(factory)
    return choice

def add_choice(Gtk, box, settings, key, title, values, names, writer=None):
    row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
    row.append(Gtk.Label(label=title, xalign=0))
    choice = compact_dropdown(Gtk, names)
    choice.set_selected(values.index(settings.get_string(key)) if settings.get_string(key) in values else 0)
    def selected(*_):
        i = choice.get_selected()
        if i < len(values) and settings.get_string(key) != values[i]:
            if writer:
                if not writer(settings, key, values[i], title):
                    external()
            else:
                settings.set_string(key, values[i])
    def external(*_):
        value = settings.get_string(key)
        if value in values:
            choice.set_selected(values.index(value))
    choice.connect("notify::selected", selected)
    settings.connect("changed::"+key, external)
    row.append(choice)
    box.append(row)

def add_profiles(Gtk, Gio, GLib, box, settings, note, bridge=None, writer=None):
    from slider_guard import protect_scale
    note(box, "Programme übernehmen das globale Tempo. Nur Ausnahmen anpassen. 1,00× = globales Tempo.")
    names = dict(PRESETS)
    for info in Gio.AppInfo.get_all():
        identifier = info.get_id()
        if identifier and info.should_show():
            try:
                ident = app_id(identifier)
            except ValueError:
                continue
            if ident not in names.values():
                names[f"{info.get_display_name()} ({ident})"] = ident
    pairs = sorted(names.items(), key=lambda item: item[0].lower())
    choice = compact_dropdown(Gtk, ["Programm auswählen …"]+[name for name, _ in pairs])
    box.append(choice)
    entry = Gtk.Entry(placeholder_text="Programm-ID (z. B. firefox)")
    box.append(entry)
    quick = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    slower = Gtk.Button(label="Zu schnell", hexpand=True)
    faster = Gtk.Button(label="Zu langsam", hexpand=True)
    quick.append(slower); quick.append(faster)
    box.append(quick)
    scales = []
    for label in ("Horizontal", "Vertikal"):
        row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.append(Gtk.Label(label=label, xalign=0, hexpand=True))
        value = Gtk.Label(label="1,00×")
        header.append(value)
        row.append(header)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.1, 3.0, 0.05)
        protect_scale(scale)
        scale.set_value(1.0)
        scale.set_draw_value(False)
        scale.connect("value-changed", lambda w, v=value: v.set_text(f"{w.get_value():.2f}×"))
        row.append(scale)
        box.append(row)
        scales.append(scale)
    status = Gtk.Label(xalign=0, wrap=True)
    def quick_adjust(factor):
        try:
            app_id(entry.get_text())
        except ValueError:
            return
        for scale in scales:
            scale.set_value(max(.1, min(3., scale.get_value() * factor)))
        status.set_text("Noch nicht aktiv. Profil übernehmen speichert die Änderung.")
    slower.connect("clicked", lambda *_: quick_adjust(1.0 / 1.15))
    faster.connect("clicked", lambda *_: quick_adjust(1.15))
    slower.set_sensitive(False)
    faster.set_sensitive(False)
    if bridge is not None:
        picker = Gtk.Button(label="Fenster erkennen (4 Sekunden)")
        box.insert_child_after(picker, entry)
        pending = [None]
        def finish(message):
            pending[0] = None
            bridge.set_string("profile-pick-request", "")
            bridge.set_string("profile-pick-result", "")
            picker.set_sensitive(True)
            status.set_text(message)
        def timed_out(token):
            if pending[0] == token:
                finish("Kein Fenster erkannt. Bitte ein Wayland-Fenster wählen oder die Programmliste verwenden. Nach Aktualisierung der GNOME-Erweiterung eventuell neu anmelden.")
            return GLib.SOURCE_REMOVE
        def result(*_):
            response = bridge.get_string("profile-pick-result")
            token, _, ident = response.partition("|")
            if not response or token != pending[0]:
                return
            try:
                entry.set_text(app_id(ident))
            except ValueError:
                finish("Kein geeignetes Wayland-Fenster erkannt. Bitte erneut versuchen oder aus der Liste wählen.")
                return
            finish("Programm erkannt. Tempo einstellen und Profil übernehmen.")
        def pick(*_):
            token = uuid.uuid4().hex
            pending[0] = token
            picker.set_sensitive(False)
            bridge.set_string("profile-pick-result", "")
            status.set_text("Jetzt das gewünschte Fenster anklicken. Nach vier Sekunden wird seine Programm-ID ermittelt.")
            if not bridge.set_string("profile-pick-request", token):
                finish("Fenstererkennung nicht verfügbar. Bitte aus der Programmliste wählen.")
                return
            Gio.Settings.sync()
            GLib.timeout_add_seconds(8, timed_out, token)
        picker.connect("clicked", pick)
        bridge.connect("changed::profile-pick-result", result)
    listing = Gtk.Label(xalign=0, wrap=True, selectable=True)
    def profiles():
        return settings.get_value("app-factors").unpack()
    last_saved = [None]
    def refresh(*_):
        current = profiles()
        listing.set_text("\n".join(f"{key}: {x:.2f}× / {y:.2f}×" for key,(x,y) in sorted(current.items()))
                         or "Noch keine individuellen Profile.")
        try:
            key = app_id(entry.get_text())
        except ValueError:
            return
        if last_saved[0] != (key, tuple(current.get(key, (1.0, 1.0)))):
            load()
    def load(*_):
        try:
            key = app_id(entry.get_text())
        except ValueError:
            slower.set_sensitive(False)
            faster.set_sensitive(False)
            last_saved[0] = None
            return
        slower.set_sensitive(True)
        faster.set_sensitive(True)
        values = tuple(profiles().get(key, (1.0,1.0)))
        last_saved[0] = (key, values)
        for scale, v in zip(scales, values):
            scale.set_value(v)
    def choose(*_):
        index = choice.get_selected()
        if 1 <= index <= len(pairs):
            entry.set_text(pairs[index-1][1])
        elif index == 0:
            entry.set_text("")
    choice.connect("notify::selected", choose)
    entry.connect("changed", load)
    def save(remove=False):
        try:
            key = app_id(entry.get_text())
            current = profiles()
            if remove:
                current.pop(key, None)
            else:
                current[key] = tuple(s.get_value() for s in scales)
            checked = validate_profiles(current)
            value = GLib.Variant("a{s(dd)}", checked)
            success = writer(settings, "app-factors", value, "Programmprofil") if writer else settings.set_value("app-factors", value)
            if not success:
                raise ValueError("Profil konnte nicht gespeichert werden.")
            Gio.Settings.sync()
            status.set_text(f"{key}: {'Standardtempo' if remove else 'Profil übernommen.'}")
            load()
        except (ValueError, TypeError) as error:
            status.set_text(str(error))
    buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    apply = Gtk.Button(label="Profil übernehmen")
    remove = Gtk.Button(label="Standardtempo")
    apply.connect("clicked", lambda *_: save())
    remove.connect("clicked", lambda *_: save(True))
    buttons.append(apply); buttons.append(remove)
    box.append(buttons); box.append(status)
    note(box, "Gespeicherte IDs (horizontal / vertikal):")
    box.append(listing)
    settings.connect("changed::app-factors", refresh)
    refresh()
    note(box, "Experimentell: Programm-ID kann je nach Paket abweichen. Firefox-Zusatzfaktor möglichst auf 100 % lassen, damit sich Faktoren nicht doppeln.")


COAST_TARGETS = {
    "Brave / Brave Origin": ("brave", "brave-browser", "brave-origin", "com.brave.browser", "com.brave.origin"),
    "Chromium / Chrome": ("chromium", "chromium-browser", "google-chrome", "org.chromium.chromium", "com.google.chrome"),
    "Dateien (Nautilus)": ("org.gnome.nautilus", "nautilus"),
}

def validate_coast_apps(value):
    allowed = {ident for group in COAST_TARGETS.values() for ident in group}
    if not isinstance(value, (list, tuple)) or any(not isinstance(ident, str) or ident not in allowed for ident in value):
        raise ValueError("Ungültige Ausroll-Testprogramme.")
    return sorted(set(value))


def add_coast_apps(Gtk, box, settings, note, writer=None):
    box.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
    note(box, "Experimentelles Ausrollen (nur native Wayland-Fenster). Zunächst einzeln testen; Firefox behält sein eigenes Ausrollen. Änderungen können sofort deaktiviert werden.")
    def selected():
        return set(settings.get_strv("coast-apps"))
    for name, ids in COAST_TARGETS.items():
        toggle = Gtk.CheckButton(label=name)
        updating = [False]
        def refresh(*_, b=toggle, group=ids, lock=updating):
            lock[0] = True
            b.set_active(bool(selected().intersection(group)))
            lock[0] = False
        def changed(b, group=ids, lock=updating, restore=refresh):
            if lock[0]: return
            current = selected()
            if b.get_active(): current.update(group)
            else: current.difference_update(group)
            values = validate_coast_apps(list(current))
            if writer:
                from gi.repository import GLib
                if not writer(settings, "coast-apps", GLib.Variant("as", values), "Ausroll-Profil"):
                    restore()
            else:
                settings.set_strv("coast-apps", values)
        refresh()
        toggle.connect("toggled", changed)
        settings.connect("changed::coast-apps", refresh)
        box.append(toggle)
