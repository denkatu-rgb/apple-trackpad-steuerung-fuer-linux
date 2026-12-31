# SPDX-License-Identifier: GPL-2.0-or-later
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, Pango
from firefox_scroll import profiles, read_managed, write_scroll, read_native
from slider_guard import protect_scale
from scroll_preferences import compact_dropdown

def add_zoom_scroll(app, box):
    def heading(text):
        label = Gtk.Label(label=text, xalign=0)
        label.add_css_class("title-3")
        box.append(label)
    def note(text):
        label = Gtk.Label(label=text, xalign=0, wrap=True)
        label.add_css_class("dim-label")
        box.append(label)

    heading("Zoom und Scrollen")
    note("Vorhandene Zoomgesten in Browsern und Apps bleiben unverändert.")
    apps = Gio.Settings.new("org.gnome.desktop.a11y.applications")
    magnifier = Gio.Settings.new("org.gnome.desktop.a11y.magnifier")
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    row.append(Gtk.Label(label="GNOME-Bildschirmlupe", xalign=0, hexpand=True))
    toggle = Gtk.Switch(valign=Gtk.Align.CENTER)
    app.bind_toggle(toggle, apps, "screen-magnifier-enabled", "Bildschirmlupe")
    row.append(toggle)
    box.append(row)
    note("Optional. Vergrößert den Bildschirm. Die Zwei-Finger-Geste in Apps bleibt davon getrennt.")
    app.add_slider(box, "Lupenfaktor", "Vergrößerung der GNOME-Bildschirmlupe.",
                   magnifier, "mag-factor", 0.1, 32.0, 0.1, lambda v: f"{v:.1f}×")

    heading("Zoom ausprobieren")
    note("Testfeld in dieser App. Mit zwei Fingern auseinander- oder zusammenziehen.")
    sample = Gtk.Label(label="Tracky", xalign=0, wrap=True)
    sample.set_margin_top(12)
    sample.set_margin_bottom(12)
    frame = Gtk.Frame()
    frame.set_size_request(-1, 100)
    frame.set_child(sample)
    box.append(frame)
    base = [1.0, 1.0]
    def show_scale(value):
        value = max(0.7, min(2.5, value))
        base[1] = value
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_scale_new(value))
        sample.set_attributes(attrs)
    gesture = Gtk.GestureZoom.new()
    def begin(*_):
        base[0] = base[1]
    def changed(_gesture, scale):
        show_scale(base[0] * scale)
    gesture.connect("begin", begin)
    gesture.connect("scale-changed", changed)
    frame.add_controller(gesture)
    reset = Gtk.Button(label="Testzoom zurücksetzen", halign=Gtk.Align.START)
    reset.connect("clicked", lambda *_: show_scale(1.0))
    box.append(reset)

def add_browser_scroll(app, box):
    def heading(text):
        label = Gtk.Label(label=text, xalign=0)
        label.add_css_class("title-3")
        box.append(label)
    def note(text):
        label = Gtk.Label(label=text, xalign=0, wrap=True)
        label.add_css_class("dim-label")
        box.append(label)
    from browser_edge import find_brave, launch_brave
    heading("Brave · Randfedern")
    note("Die eingebaute Chromium-Randfederung aktiviert ein zusätzlicher Startmodus. Normales Browserprofil bleibt erhalten; Brave vorher vollständig schließen. Kein automatischer Eingriff in Browserdaten.")
    brave = find_brave()
    edge_status = Gtk.Label(xalign=0, wrap=True)
    edge_button = Gtk.Button(label="Brave mit Randfedern starten", halign=Gtk.Align.START)
    edge_button.set_sensitive(brave is not None)
    if brave is None: edge_status.set_text("Brave nicht gefunden.")
    def start_brave(*_):
        try:
            launch_brave(brave)
            edge_status.set_text("Brave mit Randfedern gestartet.")
        except (OSError, ValueError) as error:
            edge_status.set_text(str(error))
    edge_button.connect("clicked", start_brave)
    box.append(edge_button); box.append(edge_status)

    heading("Firefox · Scrolltempo")
    note("Optional für Firefox. Die Werte können auch das Mausrad beeinflussen. "
         "Für systemweites Scrolltempo siehe den Reiter Scrollen. Firefox hat eigene Ausroll- und Randfederung; beides ist in modernen Versionen standardmäßig eingeschaltet.")
    found = profiles()
    if not found:
        note("Kein Firefox-Profil gefunden. Nach dem ersten Firefox-Start die App erneut öffnen.")
        return
    names = [name + " · " + str(path.parent) for name, path in found]
    choice = compact_dropdown(Gtk, names)
    box.append(choice)
    values = []
    for label in ("Vertikal", "Horizontal"):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        row.append(Gtk.Label(label=label, xalign=0))
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 25, 300, 5)
        protect_scale(scale)
        scale.set_value(100)
        scale.set_hexpand(True)
        value = Gtk.Label(label="100 %")
        scale.set_draw_value(False)
        scale.connect("value-changed", lambda w, v=value: v.set_text(f"{round(w.get_value())} %"))
        row.append(scale)
        row.append(value)
        box.append(row)
        values.append(scale)
    kinetic = Gtk.CheckButton(label="Firefox: eigenes Ausrollen")
    overscroll = Gtk.CheckButton(label="Firefox: Randfedern")
    box.append(kinetic); box.append(overscroll)
    note("Die beiden Schalter verwenden die native Firefox-Funktion. Kein zusätzliches Tracky-Ausrollen in Firefox, damit es nicht doppelt arbeitet.")
    def load_values(*_):
        index = choice.get_selected()
        if index < len(found):
            for scale, value in zip(values, read_managed(found[index][1])):
                scale.set_value(value)
            k, o = read_native(found[index][1]); kinetic.set_active(k); overscroll.set_active(o)
    choice.connect("notify::selected", load_values)
    load_values()
    note("Firefox vollständig schließen. Erst beim nächsten Firefox-Start greifen die Werte. "
         "Vorhandene user.js wird vor dem Schreiben gesichert.")
    closed = Gtk.CheckButton(label="Firefox ist vollständig geschlossen")
    box.append(closed)
    apply = Gtk.Button(label="Firefox-Werte speichern", halign=Gtk.Align.START)
    apply.set_sensitive(False)
    closed.connect("toggled", lambda w: apply.set_sensitive(w.get_active()))
    box.append(apply)
    status = Gtk.Label(xalign=0, wrap=True)
    box.append(status)
    def save(*_):
        try:
            index = choice.get_selected()
            if index >= len(found):
                raise ValueError("Bitte ein Profil wählen.")
            backup = write_scroll(found[index][1], *(round(s.get_value()) for s in values), kinetic=kinetic.get_active(), overscroll=overscroll.get_active())
            status.set_text("Gespeichert. Firefox kann wieder gestartet werden." +
                            (" Sicherung: " + str(backup) if backup else ""))
            closed.set_active(False)
        except (OSError, ValueError, UnicodeError) as error:
            status.set_text("Speichern fehlgeschlagen: " + str(error))
    apply.connect("clicked", save)
