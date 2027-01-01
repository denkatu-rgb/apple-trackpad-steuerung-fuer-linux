#!/usr/bin/python3
import gi
import json
import math
import os
import re
import subprocess
from pathlib import Path
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib, Gdk, Pango
from slider_guard import protect_scale
from change_history import ChangeHistory
from elastic_scroll import ElasticScroll
from profile_assistant import ProfileAssistant, InventoryViewer
from inventory_baseline import InventoryMonitor
from personal_center import MODE as CENTER_MODE, SPEED as CENTER_SPEED, STRENGTH as CENTER_STRENGTH, KEYS as CENTER_KEYS, to_value, to_position, capture_reference
from settings_storage import settings_path, load_snapshot, save_snapshot
import pressure_control
from scroll_preferences import PAD_CHOICES, PAD_TOGGLES, validate_profiles, add_choice, add_profiles, add_coast_apps, validate_coast_apps

SCHEMA = "org.gnome.shell.extensions.trackpad-window-drag"
TOUCHPAD = "org.gnome.desktop.peripherals.touchpad"

def speed_level(position):
    """Human-friendly display only; preserves the exact backend value."""
    result=1.+9.*max(0.,min(100.,position))/100.
    return f"{result:.1f}".replace(".",",").removesuffix(",0")

def speed_range(value,low,high):
    return speed_level(100.*(value-low)/(high-low))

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
        appearance_source = Gio.SettingsSchemaSource.new_from_directory(
            str(Path(__file__).resolve().parent / "ui-schemas"), Gio.SettingsSchemaSource.get_default(), False)
        self.appearance = Gio.Settings.new_full(appearance_source.lookup("org.tracky.appearance", False), None, None)
        self.pad = Gio.Settings.new(TOUCHPAD)
        scroll_schema = Gio.SettingsSchemaSource.get_default().lookup("org.gnome.mutter.trackpad-scroll", True)
        self.scroll_settings = Gio.Settings.new_full(scroll_schema, None, None) if scroll_schema else None
        self.scroll_keys = set(scroll_schema.list_keys()) if scroll_schema else set()
        self.ramp_max = 300.0
        if "start-ramp-ms" in self.scroll_keys:
            kind, limits = scroll_schema.get_key("start-ramp-ms").get_range().unpack()
            if kind == "range":
                self.ramp_max = min(6000.0, float(limits[1]))
        try:
            import setup_extension
            setup_extension.initialize()
        except (OSError, RuntimeError, subprocess.SubprocessError, ValueError):
            pass  # The setup button remains available if initialization fails.
        win = Gtk.ApplicationWindow(application=self, title="Tracky · Trackpad-Steuerung")
        win.set_default_size(460, 400)
        win.set_size_request(350, 260)
        self.history = ChangeHistory()
        self.setup_window = None
        self.test_window = None
        self.undo_action = Gio.SimpleAction.new("undo", None)
        self.undo_action.set_enabled(False)
        self.undo_action.connect("activate", lambda *_: self.undo_change())
        win.add_action(self.undo_action)
        for name, callback in (("backup", self.open_backup), ("test", self.open_test)):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", callback)
            win.add_action(action)
        self.set_accels_for_action("win.undo", ["<Control>z"])
        headerbar = Gtk.HeaderBar()
        title = Gtk.Label(label="Tracky")
        title.add_css_class("title-3")
        headerbar.set_title_widget(title)
        undo = Gtk.Button(icon_name="edit-undo-symbolic")
        undo.set_action_name("win.undo")
        undo.set_tooltip_text("Letzte Änderung in Tracky rückgängig machen")
        headerbar.pack_start(undo)
        menu = Gio.Menu()
        menu.append("Einstellungen sichern / laden", "win.backup")
        menu.append("Trackpad ausprobieren", "win.test")
        menu.append("Letzte Änderung rückgängig", "win.undo")
        menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu)
        menu_button.set_tooltip_text("Weitere Funktionen")
        headerbar.pack_end(menu_button)
        win.set_titlebar(headerbar)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        switcher = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, halign=Gtk.Align.CENTER)
        switcher.add_css_class("linked")
        switcher.set_margin_top(7)
        switcher.set_margin_bottom(7)
        stack = Gtk.Stack(vexpand=True, hexpand=True)
        stack.set_hhomogeneous(False)
        stack.set_vhomogeneous(False)
        tabs = {}
        for key, title in (("pointer", "Zeiger"), ("scrolling", "Scrollen"), ("gestures", "Gesten"), ("profiles", "Profile")):
            button = Gtk.ToggleButton(label=title)
            if tabs:
                button.set_group(next(iter(tabs.values())))
            tabs[key] = button
            button.connect("toggled", lambda widget, name=key: widget.get_active() and stack.set_visible_child_name(name))
            switcher.append(button)
        def select_tab(*_):
            current = stack.get_visible_child_name()
            if current in tabs:
                tabs[current].set_active(True)
        stack.connect("notify::visible-child-name", select_tab)
        root.append(switcher)
        root.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        root.append(stack)
        root.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        self.footer = Gtk.Label(label="Änderungen wirken direkt in Zorin.", xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.footer.set_margin_start(10)
        self.footer.set_margin_end(10)
        self.footer.set_margin_top(4)
        self.footer.set_margin_bottom(4)
        self.footer.add_css_class("dim-label")
        root.append(self.footer)
        win.set_child(root)

        provider = Gtk.CssProvider()
        provider.load_from_data(b"""
            .tracky-group {
                border: 1px solid alpha(currentColor, 0.18);
                border-radius: 12px;
                background-color: alpha(currentColor, 0.035);
            }
            .tracky-heading { font-weight: bold; }
            .tracky-elastic-content { border: none; padding: 0; margin: 0; }
            .tracky-spring-active > overshoot {
                background-image: none; background-color: transparent; box-shadow: none;
            }
        """)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        def body_box():
            body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
            for side in ("top", "bottom", "start", "end"):
                getattr(body, "set_margin_" + side)(10)
            return body

        def scrolled(body):
            return ElasticScroll(body, self.appearance).outer

        def page(key, title):
            body = body_box()
            stack.add_titled(scrolled(body), key, title)
            return body

        def note(box, text):
            label = Gtk.Label(label=text, xalign=0, wrap=True)
            label.add_css_class("dim-label")
            box.append(label)
            return label

        def group(box, title):
            body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
            body.add_css_class("tracky-group")
            for side in ("top", "bottom", "start", "end"):
                getattr(body, "set_margin_" + side)(0)
            inside = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
            for side in ("top", "bottom", "start", "end"):
                getattr(inside, "set_margin_" + side)(9)
            heading = Gtk.Label(label=title, xalign=0, wrap=True)
            heading.add_css_class("tracky-heading")
            inside.append(heading)
            body.append(inside)
            box.append(body)
            return inside

        def advanced(box, title):
            expander = Gtk.Expander(label=title, expanded=False)
            expander.set_child(body_box())
            box.append(expander)
            return expander.get_child()

        def toggle_row(box, settings, key, title, description=None):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            text = Gtk.Label(label=title, xalign=0, hexpand=True, wrap=True)
            toggle = Gtk.Switch(valign=Gtk.Align.CENTER)
            if description:
                text.set_tooltip_text(description)
                toggle.set_tooltip_text(description)
            self.bind_toggle(toggle, settings, key, title)
            row.append(text)
            row.append(toggle)
            box.append(row)

        def reset_button(box, settings, keys, title):
            reset = Gtk.Button(label=title, halign=Gtk.Align.START)
            reset.connect("clicked", lambda *_: self.reset_settings(settings, keys, title))
            box.append(reset)

        pointer = page("pointer", "Zeiger")
        native = group(pointer, "Zeigerbewegung · Zorin")
        self.add_centered_slider(native, "Zeigergeschwindigkeit", "Zeigergeschwindigkeit für Touchpads in GNOME. Anzeige 1–10; interne Werte bleiben unverändert.",
                                 self.pad,"speed",CENTER_SPEED,-1.,1.,.05,lambda v:speed_range(v,-1.,1.))
        pointer_more = advanced(pointer, "Erweitert · Beschleunigung und Feinabstimmung")
        pointer_more_exp = pointer.get_last_child()
        accel_key = "accel-profile"
        add_choice(Gtk, pointer_more, self.pad, accel_key, *PAD_CHOICES[accel_key], writer=self.write_string)
        note(pointer_more, "Adaptiv: langsame Bewegungen präzise, schnelle weiter. Linear: gleichmäßiger Maßstab.")
        reset_button(pointer_more, self.pad, ("speed", "accel-profile"), "Zorin-Standard wiederherstellen")
        personal=group(pointer_more,"Persönliche Regler-Mitte")
        toggle_row(personal,self.appearance,CENTER_MODE,"Persönliche Mitte verwenden",
                   "Nur die Regleranzeige ändert sich. Die Istwerte in Zorin bleiben gleich.")
        capture=Gtk.Button(label="Aktuelle Werte als Mitte",halign=Gtk.Align.START)
        capture.connect("clicked",lambda *_:self.capture_pointer_center())
        personal.append(capture)
        note(personal,"Die aktuellen Zeigerwerte werden zur persönlichen 50%-Marke. Feinere Schritte rund um die Mitte; der volle Bereich bleibt erhalten.")
        reset_button(personal,self.appearance,CENTER_KEYS,"Persönliche Mitte zurücksetzen")
        note(pointer_more, "Zorin und Tracky nutzen dieselben Zeigereinstellungen. Änderungen werden in beide Richtungen übernommen.")
        if {"mac-pointer-enabled", "mac-pointer-strength"} <= self.scroll_keys:
            mac = group(pointer_more, "Mac-ähnliche Kurve · Experimentell")
            toggle_row(mac, self.scroll_settings, "mac-pointer-enabled", "Mac-ähnliche Zeigerkurve",
                       "Optionales experimentelles Mutter-Modul; linearer Modus hat Vorrang.")
            self.add_centered_slider(mac, "Kurvenstärke", "0 % = normal, 100 % = Mac-ähnlich. Zeiger bleibt im nativen linearen Modus linear.",
                                     self.scroll_settings,"mac-pointer-strength",CENTER_STRENGTH,0.,1.,.05,
                                     lambda v:f"{v:.0%}")
            if "mac-pointer-trackpad2-tempo" in self.scroll_keys:
                extra_key = "mac-pointer-trackpad2-tempo"
                tempo = self.add_slider(native, "Zusatztempo · Trackpad 2",
                                        "Nur Lightning-Trackpad 2 mit aktiver Mac-Kurve. Anzeige 1–10; der interne Faktor bleibt 0,5–3×.",
                                        self.scroll_settings, extra_key, 0.5, 3.0, 0.05,
                                        lambda v:speed_range(v,.5,3.))
                def refresh_tempo(*_):
                    tempo.set_sensitive(self.scroll_settings.get_boolean("mac-pointer-enabled") and
                                        self.pad.get_string("accel-profile") in ("adaptive", "default"))
                self.scroll_settings.connect("changed::mac-pointer-enabled", refresh_tempo)
                self.pad.connect("changed::accel-profile", refresh_tempo)
                refresh_tempo()
                reset_button(mac, self.scroll_settings, (extra_key,), "Zusatztempo zurücksetzen")
            note(mac, "Adaptiv oder Systemstandard verwenden. Linear hat Vorrang und deaktiviert die Wirkung der Kurve.")
            reset_button(mac, self.scroll_settings, ("mac-pointer-enabled", "mac-pointer-strength"), "Mac-Kurve zurücksetzen")
        else:
            note(pointer_more, "Mac-ähnliche Zeigerkurve benötigt das passende separate Mutter-Modul.")
        pressure = group(pointer, "Klickdruck · Trackpad 2")
        if pressure_control.available():
            choices = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0, homogeneous=True)
            choices.add_css_class("linked")
            preset_buttons = {}
            changing = [False]
            for label, value in (("Leicht",64),("Mittel",96),("Stark",128)):
                b=Gtk.ToggleButton(label=label,hexpand=True)
                if preset_buttons:b.set_group(next(iter(preset_buttons.values())))
                preset_buttons[value]=b
                def choose(widget, value=value):
                    if widget.get_active() and not changing[0]:
                        self.write_value(self.appearance,"pressure-threshold",GLib.Variant("d",float(value)),"Klickdruck")
                b.connect("toggled",choose)
                choices.append(b)
            pressure.append(choices)
            sound_supported=pressure_control.sound_available()
            sound_key="click-feedback"
            if sound_supported:
                sound_row=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8)
                sound_row.append(Gtk.Label(label="Klickgeräusch",xalign=0,hexpand=True))
                sound_choice=Gtk.DropDown.new_from_strings(["Aus","Leise","Normal"])
                sound_choice.set_selected(self.appearance.get_int(sound_key))
                sound_row.append(sound_choice)
                pressure.append(sound_row)
                def choose_sound(widget,*_):
                    value=widget.get_selected()
                    if value in (0,1,2) and self.appearance.get_int(sound_key)!=value:
                        self.write_value(self.appearance,sound_key,GLib.Variant("i",value),"Klickgeräusch")
                sound_choice.connect("notify::selected",choose_sound)
                def sound_changed(*_):
                    val=self.appearance.get_int(sound_key)
                    if sound_choice.get_selected()!=val:sound_choice.set_selected(val)
                    if pressure_control.sound_request(val,automatic=True) is None:
                        pressure_control.sound_request(val)
                self.appearance.connect("changed::"+sound_key,sound_changed)
                sound_choice.set_tooltip_text("Aus unterdrückt nur die haptische Rückmeldung. Klicken und Ziehen funktionieren weiterhin.")
            pressure_text=note(pressure,"")
            def update_presets(*_):
                changing[0]=True
                v=self.appearance.get_double("pressure-threshold")
                for n,b in preset_buttons.items():b.set_active(abs(v-n)<.01)
                pressure_text.set_text("Individuell · %.0f"%v if all(abs(v-n)>=.01 for n in preset_buttons) else "")
                pressure_text.set_visible(all(abs(v-n)>=.01 for n in preset_buttons))
                changing[0]=False
            self.appearance.connect("changed::pressure-threshold",update_presets)
            def persist_pressure(*_):
                v=round(self.appearance.get_double("pressure-threshold"))
                auto=pressure_control.auto_request(f"SET {v}")
                if auto is None:pressure_control.request(f"SET {v}")
            self.appearance.connect("changed::pressure-threshold",persist_pressure)
            update_presets()
            mode_row=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8)
            mode_row.append(Gtk.Label(label="Automatisch einschalten",xalign=0,hexpand=True))
            automatic=Gtk.Switch(valign=Gtk.Align.CENTER)
            mode_row.append(automatic)
            pressure.append(mode_row)
            mode_row.set_visible(False)
            pressure_status=note(pressure,"Druckmodus nicht aktiv.")
            controls=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=6)
            pressure_start=Gtk.Button(label="Druckmodus starten",hexpand=True)
            pressure_stop=Gtk.Button(label="Beenden",sensitive=False)
            controls.append(pressure_start)
            controls.append(pressure_stop)
            pressure.append(controls)
            details=advanced(pressure,"Fein einstellen")
            self.add_slider(details,"Klick-Druck","Höhere Werte benötigen mehr Druck.",self.appearance,
                            "pressure-threshold",48.,136.,1.,lambda v:f"{v:.0f}")
            note(details,"Lightning-Trackpad 2 über USB oder Bluetooth (Zusatzmodul 0.6). Der bisherige Wert bleibt unverändert, bis du eine Stufe wählst. Bei Sperre, Standby oder Trennen wird der normale Klickmodus wiederhergestellt; bei Bluetooth-Ausfall ggf. Trackpad aus- und einschalten.")
            self.pressure_process=None
            self.pressure_error=None
            def change_auto(widget,*_):
                if changing[0]:return
                result=pressure_control.auto_request("ON" if widget.get_active() else "OFF")
                if result is None:pressure_status.set_text("Automatischer Druckdienst nicht erreichbar.")
            automatic.connect("notify::active",change_auto)
            def start_pressure(*_):
                if self.pressure_process and self.pressure_process.poll() is None:return
                self.pressure_error=None
                try:
                    self.pressure_process=pressure_control.start(round(self.appearance.get_double("pressure-threshold")))
                    pressure_status.set_text("Start läuft · bitte Finger wegnehmen und Freigabe bestätigen.")
                    pressure_start.set_sensitive(False)
                    pressure_stop.set_sensitive(False)
                except (OSError,ValueError):
                    self.pressure_error="Start fehlgeschlagen."
                    pressure_status.set_text(self.pressure_error)
            def stop_pressure(*_):
                pressure_control.request("STOP")
                pressure_stop.set_sensitive(False)
                pressure_status.set_text("Druckmodus wird beendet.")
            def refresh_pressure():
                if not win.get_visible():return False
                auto=pressure_control.auto_request("STATUS")
                mode_row.set_visible(auto is not None)
                controls.set_visible(auto is None)
                wanted=round(self.appearance.get_double("pressure-threshold"))
                if auto is not None:
                    enabled,pending,state,actual=auto
                    changing[0]=True
                    automatic.set_active(enabled)
                    changing[0]=False
                    if wanted!=pending:pressure_control.auto_request(f"SET {wanted}")
                    if sound_supported:
                        sound=pressure_control.sound_request(automatic=True)
                        if sound and sound[1]!=self.appearance.get_int(sound_key):
                            pressure_control.sound_request(self.appearance.get_int(sound_key),automatic=True)
                    wire=pressure_control.transport() if state=="active" else None
                    active_label="Aktiv · "+({"usb":"USB","bluetooth":"Bluetooth"}.get(wire,"bleibt automatisch eingeschaltet"))
                    pressure_status.set_text({"active":active_label,"off":"Aus · normaler Klickmodus","waiting":"Wartet auf angeschlossenes Trackpad","starting":"Startet · Finger kurz wegnehmen","error":"Sicherheitsstopp · aus- und wieder einschalten"}[state])
                    return True
                status=pressure_control.request("STATUS")
                if status:
                    self.pressure_error=None
                    actual,pending,seconds=status
                    if wanted!=pending:pressure_control.request(f"SET {wanted}")
                    if sound_supported:
                        sound=pressure_control.sound_request()
                        if sound and sound[1]!=self.appearance.get_int(sound_key):pressure_control.sound_request(self.appearance.get_int(sound_key))
                    pressure_status.set_text("Aktiv · manuell")
                    pressure_start.set_sensitive(False)
                    pressure_stop.set_sensitive(True)
                elif self.pressure_process and self.pressure_process.poll() is None:
                    pressure_status.set_text("Start läuft · bitte Finger wegnehmen und Freigabe bestätigen.")
                    pressure_start.set_sensitive(False)
                    pressure_stop.set_sensitive(False)
                else:
                    failed=bool(self.pressure_process and self.pressure_process.poll()!=0)
                    if failed and self.pressure_process.stderr:
                        message=self.pressure_process.stderr.read(512).decode("utf-8","replace").strip()
                        self.pressure_process.stderr.close()
                        self.pressure_error="Druckmodus beendet: "+(message.splitlines()[-1][:160] if message else "Start fehlgeschlagen.")
                        self.pressure_process=None
                    pressure_status.set_text(self.pressure_error or "Druckmodus nicht aktiv.")
                    pressure_start.set_sensitive(True)
                    pressure_stop.set_sensitive(False)
                return True
            pressure_start.connect("clicked",start_pressure)
            pressure_stop.connect("clicked",stop_pressure)
            GLib.timeout_add(800,refresh_pressure)
        else:
            note(pressure, "Die Klick-Druckstärke benötigt das freiwillige Druck-Zusatzmodul. Das übrige Tracky bleibt ohne dieses Modul nutzbar.")
        pointer.reorder_child_after(pointer_more_exp, pointer.get_last_child())
        test = Gtk.Button(label="Zeiger und Scrollen ausprobieren", halign=Gtk.Align.START)
        test.set_action_name("win.test")
        pointer.append(test)

        scrolling = page("scrolling", "Scrollen")
        native_scroll = group(scrolling, "Scrollen · Zorin")
        toggle_row(native_scroll, self.pad, "natural-scroll", "Natürliches Scrollen")
        toggle_row(native_scroll, self.pad, "two-finger-scrolling-enabled", "Zwei-Finger-Scrollen")
        if self.scroll_settings:
            basic = group(scrolling, "Scrolltempo")
            self.add_slider(basic, "Vertikal", "Systemweiter Faktor mit gepatchtem Mutter 46.2 / Wayland.",
                            self.scroll_settings, "vertical-factor", 0.02, 3.0, 0.01, lambda v: f"{v:.2f}×")
            if {"dynamic-scroll-enabled","dynamic-scroll-strength"} <= self.scroll_keys:
                toggle_row(basic,self.scroll_settings,"dynamic-scroll-enabled","Dynamisches Scrollen",
                           "Schnelle Fingerbewegungen beschleunigen stärker, langsame bleiben präzise.")
            more = advanced(scrolling, "Erweitert · Horizontal, Anlauf und Ausrollen")
            if {"dynamic-scroll-enabled","dynamic-scroll-strength"} <= self.scroll_keys:
                dynamic=self.add_slider(more,"Dynamik","0 % = bisheriges Verhalten. 100 % = empfohlene Dynamik; bis 200 % für kräftigere schnelle Wischbewegungen.",
                                        self.scroll_settings,"dynamic-scroll-strength",0.,2.,.05,lambda v:f"{v:.0%}")
                def refresh_dynamic(*_):
                    dynamic.set_sensitive(self.scroll_settings.get_boolean("dynamic-scroll-enabled"))
                self.scroll_settings.connect("changed::dynamic-scroll-enabled",refresh_dynamic)
                refresh_dynamic()
            self.add_slider(more, "Horizontal", "Systemweiter Faktor mit gepatchtem Mutter 46.2 / Wayland.",
                            self.scroll_settings, "horizontal-factor", 0.02, 3.0, 0.01, lambda v: f"{v:.2f}×")
            if "start-ramp-ms" in self.scroll_keys:
                self.add_slider(more, "Sanfter Anlauf", "0 ms = direkt. Längere Werte lassen die Bewegung sanfter auf die volle Geschwindigkeit anwachsen. Keine künstliche Wartezeit.",
                                self.scroll_settings, "start-ramp-ms", 0.0, self.ramp_max, 10.0, lambda v: f"{v:.0f} ms")
            else:
                note(more, "Sanfter Anlauf benötigt das passende experimentelle Scrollmodul.")
            if {"coast-tau-ms", "coast-strength", "coast-apps"} <= self.scroll_keys:
                self.add_slider(more, "Ausroll-Abklingzeit", "0 = aus. 224 ms entspricht der gemessenen Mac-Referenz; die Bewegung läuft bis zu etwa fünf Zeitkonstanten aus.",
                                self.scroll_settings, "coast-tau-ms", 0.0, 1000.0, 10.0, lambda v: f"{v:.0f} ms")
                self.add_slider(more, "Ausrollstärke", "Startgeschwindigkeit relativ zur letzten Fingerbewegung. 2,4× ist die gemessene Mac-Referenz.",
                                self.scroll_settings, "coast-strength", 0.0, 3.0, 0.05, lambda v: f"{v:.2f}×")
                note(more, "Ausrollen ist standardmäßig aus. Testprogramme unter Profile wählen.")
            note(more, "Programme können trotz gleichem Faktor unterschiedlich schnell scrollen.")
            reset_button(more, self.scroll_settings,
                         tuple(key for key in ("vertical-factor", "horizontal-factor", "start-ramp-ms", "coast-tau-ms", "coast-strength", "coast-apps", "dynamic-scroll-enabled", "dynamic-scroll-strength") if key in self.scroll_keys),
                         "Scrolltempo zurücksetzen")
        else:
            note(scrolling, "Systemweites Scrolltempo setzt das separate experimentelle Mutter-Modul voraus. Die App verändert keine Systembibliotheken.")
        from zoom_scroll import add_zoom_scroll, add_browser_scroll
        browser = advanced(scrolling, "Browser · Scrolltempo und Randfedern")
        add_browser_scroll(self, browser)

        gestures = page("gestures", "Gesten")
        clicking = group(gestures, "Klicken und Tippen")
        toggle_row(clicking, self.pad, "tap-to-click", "Tippen zum Klicken")
        for key, (title, values, names) in PAD_CHOICES.items():
            if key != accel_key:
                add_choice(Gtk, clicking, self.pad, key, title, values, names, writer=self.write_string)
        for key, title in PAD_TOGGLES.items():
            toggle_row(clicking, self.pad, key, title)
        dragging = advanced(gestures, "Ziehen mit drei Fingern")
        toggle_row(dragging, self.drag, "file-drag-enabled", "Drei Finger in GNOME Dateien ziehen",
                   "Experimentell. Über einer Datei oder einem Ordner mit drei Fingern ziehen und zum Ablegen loslassen.")
        toggle_row(dragging, self.drag, "desktop-drag-enabled", "Drei Finger auf dem Desktop ziehen",
                   "Experimentell für Zorin Desktop Icons und DING.")
        toggle_row(dragging, self.drag, "follow-window-pointer", "Zeiger beim Fensterziehen mitführen")
        self.add_slider(dragging, "Fenster ziehen", "Drei Finger an Titelleiste, Ecke oder Kante. Höhere Werte beschleunigen Ziehen und Größenänderung.",
                        self.drag, "drag-speed", 0.5, 3.0, 0.1, lambda v:speed_range(v,.5,3.))
        reset_button(dragging, self.drag, ("drag-speed",), "Ziehgeschwindigkeit zurücksetzen")
        swipes = advanced(gestures, "Vier-Finger-Gesten")
        toggle_row(swipes, self.drag, "four-finger-enabled", "Vier-Finger-Swipes")
        self.add_slider(swipes, "Empfindlichkeit", "Kleinere Werte lösen die Geste nach einer kürzeren Bewegung aus.",
                        self.drag, "four-finger-threshold", 20.0, 160.0, 4.0, lambda v: f"{v:.0f}")
        note(swipes, "Aufwärts: Übersicht · Abwärts: Fenster · Links/Rechts: Arbeitsfläche")
        add_zoom_scroll(self, advanced(gestures, "Zoom und Bildschirmlupe"))

        profiles = page("profiles", "Profile")
        if "app-factors" in self.scroll_keys:
            assistant = group(profiles, "Automatischer Profilabgleich")
            toggle_row(assistant,self.appearance,"profile-assistant-enabled","Neue Programme erkennen",
                       "Aktiviert nur die ungemessenen Vorschläge. Aus schaltet keine bereits übernommenen Profile ab.")
            note(assistant,"Ähnliche Programme erhalten passende Vorschläge. Vorhandene Profile bleiben unangetastet.")
            self.profile_assistant_button = Gtk.Button(label="Programme erfassen und Vorschläge prüfen",halign=Gtk.Align.START)
            self.profile_assistant_button.connect("clicked",self.open_profile_assistant)
            assistant.append(self.profile_assistant_button)
            review_all=Gtk.Button(label="Programme erneut abgleichen",halign=Gtk.Align.START)
            review_all.connect("clicked",lambda *_:self.open_profile_assistant(review_all=True))
            review_all.set_sensitive(self.appearance.get_boolean("profile-assistant-enabled"))
            self.appearance.connect("changed::profile-assistant-enabled",lambda *_:review_all.set_sensitive(self.appearance.get_boolean("profile-assistant-enabled")))
            assistant.append(review_all)
            self.inventory_view_button=Gtk.Button(label="Alle erfassten Programme ansehen",halign=Gtk.Align.START)
            self.inventory_view_button.connect("clicked",self.open_inventory_view)
            assistant.append(self.inventory_view_button)
            self.inventory_status=note(assistant,"Noch keine Inventur.")
            self.inventory_monitor=InventoryMonitor(Gio,GLib,self.appearance,self.inventory_status,self.profile_assistant_button)
            win.connect("close-request",lambda *_:(self.inventory_monitor.close(),False)[1])
            add_profiles(Gtk, Gio, GLib, advanced(profiles, "Erweitert · Scrolltempo pro Programm"), self.scroll_settings, note, self.drag, writer=self.write_value)
        else:
            note(profiles, "Automatische Programmprofile benötigen das neue experimentelle Mutter-Modul. Die normale App bleibt unabhängig davon verwendbar.")
        if {"coast-tau-ms", "coast-strength", "coast-apps"} <= self.scroll_keys:
            add_coast_apps(Gtk, advanced(profiles, "Ausrollen pro Programm · Experimentell"), self.scroll_settings, note, writer=self.write_value)
        else:
            note(profiles, "Ausrollen benötigt das neue experimentelle Scrollmodul.")

        setup = body_box()
        self.setup_content = scrolled(setup)
        self.status = Gtk.Label(label="Modulstatus wird beim Öffnen geprüft.", xalign=0, wrap=True)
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
        note(setup, "Tracky / Apple Trackpad Steuerung für Linux 1.0.30 · Testversion")
        note(setup, "Reglerschutz: Scrollen nach 0,3 s Verweilen, Klicken und Ziehen sofort.")
        stack.set_visible_child_name("pointer")
        self.page_stack = stack
        win.present()

    def capture_pointer_center(self):
        scroll=self.scroll_settings if {"mac-pointer-enabled","mac-pointer-strength"} <= self.scroll_keys else None
        success=capture_reference(self.appearance,self.pad,scroll,self.history)
        self.update_history("Persönliche Mitte gemerkt · Istwerte unverändert." if success else "Persönliche Mitte nicht speicherbar.")

    def update_history(self, message=None):
        self.undo_action.set_enabled(bool(self.history.entries))
        if message:
            self.footer.set_text(message)

    def write_value(self, settings, key, value, description, coalesce=False):
        success = self.history.set(settings, key, value, description, coalesce)
        self.update_history((description + " gespeichert.") if success else "Änderung nicht möglich.")
        return success

    def write_string(self, settings, key, value, description):
        return self.write_value(settings, key, GLib.Variant("s", value), description)

    def bind_toggle(self, toggle, settings, key, description):
        toggle.set_active(settings.get_boolean(key))
        def changed(widget, *_):
            value = widget.get_active()
            if settings.get_boolean(key) != value:
                if not self.write_value(settings, key, GLib.Variant("b", value), description):
                    widget.set_active(settings.get_boolean(key))
        def external(*_):
            toggle.set_active(settings.get_boolean(key))
        toggle.connect("notify::active", changed)
        settings.connect("changed::"+key, external)
        toggle.set_sensitive(settings.is_writable(key))
        settings.connect("writable-changed::"+key, lambda *_: toggle.set_sensitive(settings.is_writable(key)))

    def reset_settings(self, settings, keys, title):
        changed = self.history.reset(settings, keys, title)
        self.update_history("Standardwerte wiederhergestellt." if changed else "Bereits Standardwerte.")

    def undo_change(self):
        success, message = self.history.undo()
        self.update_history(message)

    def open_profile_assistant(self,*_,review_all=False):
        if not self.appearance.get_boolean("profile-assistant-enabled") or "app-factors" not in self.scroll_keys:
            return
        current=getattr(self,"profile_assistant",None)
        if current is not None and current.window.get_visible():
            current.present()
            return
        self.profile_assistant=ProfileAssistant(Gtk,Gio,GLib,self.scroll_settings,self.appearance,
                                               self.props.active_window,self.write_value,review_all=review_all)
        self.profile_assistant.present()
        self.profile_assistant.start_scan()

    def open_inventory_view(self,*_):
        current=getattr(self,"inventory_view",None)
        if current is not None and current.window.get_visible():
            current.present()
            return
        self.inventory_view=InventoryViewer(Gtk,Gio,GLib,self.scroll_settings,self.appearance,
            self.props.active_window,provider=self.inventory_monitor.provider,on_view=self.inventory_monitor.manually_viewed)
        self.inventory_view.present()
        self.inventory_view.scan()

    def open_backup(self, *_):
        if self.setup_window is None:
            self.setup_window = Gtk.Window(title="System und Sicherung", transient_for=self.props.active_window,
                                           modal=True, default_width=460, default_height=400)
            self.setup_window.set_hide_on_close(True)
            self.setup_window.set_child(self.setup_content)
        self.setup_window.present()
        self.refresh_status()

    def open_test(self, *_):
        if self.test_window is not None:
            self.test_window.present()
            return
        win = Gtk.Window(title="Trackpad ausprobieren", transient_for=self.props.active_window,
                         modal=True, default_width=400, default_height=320)
        self.test_window = win
        win.set_hide_on_close(True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        for side in ("top", "bottom", "start", "end"):
            getattr(box, "set_margin_" + side)(12)
        note = Gtk.Label(label="Tippe oder klicke die Ziele. Scrolle danach mit zwei Fingern in der Liste.", xalign=0, wrap=True)
        box.append(note)
        targets = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        result = Gtk.Label(label="Noch kein Ziel gewählt.", xalign=0)
        for name in ("Links", "Mitte", "Rechts"):
            button = Gtk.Button(label=name, hexpand=True)
            button.connect("clicked", lambda _, n=name: result.set_text(n + " getroffen."))
            targets.append(button)
        box.append(targets)
        box.append(result)
        listing = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        for i in range(1, 81):
            line = Gtk.Label(label=f"{i:02} · Scroll-Testzeile", xalign=0)
            line.set_margin_top(5)
            line.set_margin_bottom(5)
            listing.append(line)
        test_scroll = ElasticScroll(listing,self.appearance)
        box.append(test_scroll.outer)
        win.set_child(box)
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
        data[CENTER_MODE] = self.appearance.get_boolean(CENTER_MODE)
        data[CENTER_SPEED] = self.appearance.get_double(CENTER_SPEED)
        data[CENTER_STRENGTH] = self.appearance.get_double(CENTER_STRENGTH)
        data["profile-assistant-enabled"] = self.appearance.get_boolean("profile-assistant-enabled")
        data["pressure-threshold"] = self.appearance.get_double("pressure-threshold")
        data["click-feedback"] = self.appearance.get_int("click-feedback")
        data["elastic-enabled"] = self.appearance.get_boolean("elastic-enabled")
        data["elastic-edge-px"] = self.appearance.get_double("elastic-edge-px")
        data["elastic-return-ms"] = self.appearance.get_double("elastic-return-ms")
        for key in PAD_CHOICES:
            data[key] = self.pad.get_string(key)
        for key in PAD_TOGGLES:
            data[key] = self.pad.get_boolean(key)
        if self.scroll_settings:
            for key in ("vertical-factor", "horizontal-factor", "start-ramp-ms", "coast-tau-ms", "coast-strength"):
                if key in self.scroll_keys:
                    data[key] = self.scroll_settings.get_double(key)
            if {"dynamic-scroll-enabled","dynamic-scroll-strength"} <= self.scroll_keys:
                data["dynamic-scroll-enabled"]=self.scroll_settings.get_boolean("dynamic-scroll-enabled")
                data["dynamic-scroll-strength"]=self.scroll_settings.get_double("dynamic-scroll-strength")
            if "app-factors" in self.scroll_keys:
                data["app-factors"] = self.scroll_settings.get_value("app-factors").unpack()
            if "coast-apps" in self.scroll_keys:
                data["coast-apps"] = self.scroll_settings.get_strv("coast-apps")
            if {"mac-pointer-enabled", "mac-pointer-strength"} <= self.scroll_keys:
                data["mac-pointer-enabled"] = self.scroll_settings.get_boolean("mac-pointer-enabled")
                data["mac-pointer-strength"] = self.scroll_settings.get_double("mac-pointer-strength")
            if "mac-pointer-trackpad2-tempo" in self.scroll_keys:
                data["mac-pointer-trackpad2-tempo"] = self.scroll_settings.get_double("mac-pointer-trackpad2-tempo")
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
        for key, (_, values, _) in PAD_CHOICES.items():
            if key in data and data[key] not in values:
                raise ValueError("Ungültiger Wert für " + key)
        for key in PAD_TOGGLES:
            if key in data and type(data[key]) is not bool:
                raise ValueError("Ungültiger Wert für " + key)
        ranges = {"vertical-factor": (0.02,3.0), "horizontal-factor": (0.02,3.0), "start-ramp-ms": (0.0,self.ramp_max), "coast-tau-ms": (0.0,1000.0), "coast-strength": (0.0,3.0), "mac-pointer-strength": (0.0,1.0), "mac-pointer-trackpad2-tempo": (0.5,3.0), "dynamic-scroll-strength": (0.,2.)}
        if {"mac-pointer-enabled", "mac-pointer-strength"}.intersection(data):
            if not {"mac-pointer-enabled", "mac-pointer-strength"} <= self.scroll_keys:
                raise ValueError("Diese Sicherung benötigt das zusätzliche Mac-Zeigermodul.")
            if "mac-pointer-enabled" in data and type(data["mac-pointer-enabled"]) is not bool:
                raise ValueError("Ungültiger Mac-Zeigerschalter.")
        if "dynamic-scroll-enabled" in data:
            if "dynamic-scroll-enabled" not in self.scroll_keys or type(data["dynamic-scroll-enabled"]) is not bool:
                raise ValueError("Ungültiger Dynamik-Schalter oder fehlendes Scrollmodul.")
        scroll_keys = [key for key in ranges if key in data]
        if any(key not in self.scroll_keys for key in scroll_keys):
            raise ValueError("Diese Sicherung benötigt das passende experimentelle Scrollmodul.")
        for key in scroll_keys:
            value = data[key]
            low, high = ranges[key]
            if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
                raise ValueError("Ungültiger Wert für " + key)
        coast_data = None
        if "coast-apps" in data:
            if "coast-apps" not in self.scroll_keys:
                raise ValueError("Diese Sicherung benötigt das neue Ausrollmodul.")
            coast_data = validate_coast_apps(data["coast-apps"])
        profile_data = None
        if "app-factors" in data:
            if "app-factors" not in self.scroll_keys:
                raise ValueError("Diese Sicherung benötigt das neue Scrollmodul.")
            profile_data = validate_profiles(data["app-factors"])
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
        for key in ("profile-assistant-enabled","elastic-enabled",CENTER_MODE):
            if key in data and type(data[key]) is not bool:
                raise ValueError("Ungültiger Tracky-Schalter: "+key)
        for key, low, high in (("elastic-edge-px",20.,160.),("elastic-return-ms",40.,200.),("pressure-threshold",48.,136.),(CENTER_SPEED,-1.,1.),(CENTER_STRENGTH,0.,1.)):
            if key in data:
                value=data[key]
                if type(value) not in (int,float) or not math.isfinite(value) or not low<=value<=high:
                    raise ValueError("Ungültiger Tracky-Reglerwert: "+key)
        if "click-feedback" in data:
            if type(data["click-feedback"]) is not int or data["click-feedback"] not in (0,1,2):
                raise ValueError("Ungültiges Klickgeräusch")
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
        if "mac-pointer-enabled" in data:
            self.scroll_settings.set_boolean("mac-pointer-enabled", data["mac-pointer-enabled"])
        if "dynamic-scroll-enabled" in data:
            self.scroll_settings.set_boolean("dynamic-scroll-enabled",data["dynamic-scroll-enabled"])
        if profile_data is not None:
            self.scroll_settings.set_value("app-factors", GLib.Variant("a{s(dd)}", profile_data))
        if coast_data is not None:
            self.scroll_settings.set_strv("coast-apps", coast_data)
        for key in PAD_CHOICES:
            if key in data:
                self.pad.set_string(key, data[key])
        for key in PAD_TOGGLES:
            if key in data:
                self.pad.set_boolean(key, data[key])
        self.drag.set_double("drag-speed", float(data["drag-speed"]))
        self.pad.set_double("speed", float(data["speed"]))
        for key in keys:
            self.pad.set_boolean(key, data[key])
        for key in ("profile-assistant-enabled","elastic-enabled",CENTER_MODE):
            if key in data:
                self.appearance.set_boolean(key,data[key])
        for key in ("elastic-edge-px","elastic-return-ms","pressure-threshold",CENTER_SPEED,CENTER_STRENGTH):
            if key in data:
                self.appearance.set_double(key,float(data[key]))
        if "click-feedback" in data:self.appearance.set_int("click-feedback",data["click-feedback"])
        Gio.Settings.sync()

    def history_snapshot(self):
        groups = [
            (self.appearance, ("profile-assistant-enabled","elastic-enabled","elastic-edge-px","elastic-return-ms","pressure-threshold","click-feedback",*CENTER_KEYS)),
            (self.pad, ("speed", "natural-scroll", "tap-to-click", "two-finger-scrolling-enabled", *PAD_CHOICES, *PAD_TOGGLES)),
            (self.drag, ("drag-speed", "follow-window-pointer", "four-finger-enabled", "four-finger-threshold", "file-drag-enabled", "desktop-drag-enabled")),
            (Gio.Settings.new("org.gnome.desktop.a11y.applications"), ("screen-magnifier-enabled",)),
            (Gio.Settings.new("org.gnome.desktop.a11y.magnifier"), ("mag-factor",)),
        ]
        if self.scroll_settings:
            groups.append((self.scroll_settings, tuple(k for k in ("vertical-factor", "horizontal-factor", "start-ramp-ms", "coast-tau-ms", "coast-strength", "app-factors", "coast-apps", "mac-pointer-enabled", "mac-pointer-strength", "mac-pointer-trackpad2-tempo", "dynamic-scroll-enabled", "dynamic-scroll-strength") if k in self.scroll_keys)))
        return [(settings, key, self.history._read(settings, key)) for settings, keys in groups for key in keys]

    def process_settings_file(self, save):
        try:
            path = settings_path(self.backup_path.get_text())
            if save:
                previous = save_snapshot(path, self.settings_snapshot())
                text = "Einstellungen gesichert: " + str(path)
                if previous:
                    text += "\nVorherige Sicherung: " + previous.name
            else:
                before = self.history_snapshot()
                self.apply_snapshot(load_snapshot(path))
                self.history.record(before, "Einstellungen geladen")
                self.update_history("Sicherung übernommen.")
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
        dialog.open(self.setup_window or self.get_active_window(), None, selected)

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
            "Zeiger: " + speed_level(to_position(self.pad.get_double("speed"),-1.,1.,
                                                self.appearance.get_double(CENTER_SPEED),self.appearance.get_boolean(CENTER_MODE))) +
            "  ·  Ziehen: " + speed_range(self.drag.get_double("drag-speed"),.5,3.) +
            "\nTippen: " + yes(self.pad.get_boolean("tap-to-click")) +
            "  ·  Zwei-Finger-Scrollen: " + yes(self.pad.get_boolean("two-finger-scrolling-enabled")) +
            "\nNatürliches Scrollen: " + yes(self.pad.get_boolean("natural-scroll")) +
            "  ·  Ordnerziehen: " + yes(self.drag.get_boolean("file-drag-enabled")) +
            "  ·  Desktopziehen: " + yes(self.drag.get_boolean("desktop-drag-enabled")))

    def refresh_status(self):
        if self.setup_window is None or not self.setup_window.get_visible():
            return GLib.SOURCE_CONTINUE
        uuid = "trackpad-window-drag@codex.local"
        system = Path("/usr/share/gnome-shell/extensions") / uuid / "metadata.json"
        enabled = uuid in Gio.Settings.new("org.gnome.shell").get_strv("enabled-extensions")
        try:
            version = json.loads(system.read_text()).get("version", 0)
            result = subprocess.run(["gnome-extensions", "info", uuid],
                capture_output=True, text=True, timeout=3, env={**os.environ, "LC_ALL": "C"})
            loaded = re.search(r"^\s*Version:\s*(\d+)", result.stdout, re.MULTILINE)
            active = re.search(r"^\s*State:\s*ACTIVE\b", result.stdout, re.MULTILINE)
            ready = version == 9 and enabled and loaded and int(loaded.group(1)) == 9 and active
        except (OSError, ValueError, subprocess.TimeoutExpired):
            ready = False
        self.setup_button.set_visible(not ready)
        if ready:
            self.status.set_text("GNOME-Erweiterung 9 ist aktiv.")
        elif enabled:
            self.status.set_text("Erweiterung ist vorgemerkt. Bitte bei Bedarf abmelden und erneut anmelden.")
        else:
            self.status.set_text("Erweiterung noch nicht aktiv. Einrichtung starten oder beim nächsten GNOME-Login automatisch einrichten lassen.")
        self.status.add_css_class("dim-label")
        return GLib.SOURCE_CONTINUE

    def add_centered_slider(self, box, title, description, settings, key, center_key, low, high, absolute_step, fmt):
        block=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=2)
        header=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=6)
        label=Gtk.Label(label=title,xalign=0,hexpand=True,wrap=True)
        label.set_tooltip_text(description)
        value=Gtk.Label(xalign=1)
        header.append(label);header.append(value);block.append(header)
        scale=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0.,100.,.5)
        scale.set_draw_value(False)
        scale.set_round_digits(-1)
        scale.set_hexpand(True)
        protect_scale(scale)
        label.set_mnemonic_widget(scale)
        block.append(scale)
        explanation=Gtk.Label(xalign=0,wrap=True)
        explanation.add_css_class("dim-label")
        block.append(explanation)
        box.append(block)
        updating=[False]
        old_mode=[None]
        def config():
            return self.appearance.get_boolean(CENTER_MODE),self.appearance.get_double(center_key)
        def external(*_):
            enabled,reference=config()
            actual=settings.get_double(key)
            updating[0]=True
            try:
                if old_mode[0]!=enabled:
                    scale.clear_marks()
                    scale.add_mark(0.,Gtk.PositionType.BOTTOM,"Langsam" if key=="speed" else fmt(low))
                    scale.add_mark(100.,Gtk.PositionType.BOTTOM,"Schnell" if key=="speed" else fmt(high))
                    if enabled:
                        scale.add_mark(50.,Gtk.PositionType.BOTTOM,"Mitte")
                    scale.get_adjustment().set_step_increment(.5 if enabled else absolute_step*100/(high-low))
                    scale.get_adjustment().set_page_increment(5. if enabled else 10.)
                    old_mode[0]=enabled
                scale.set_value(to_position(actual,low,high,reference,enabled))
                value.set_text(speed_level(scale.get_value()) if key=="speed" else fmt(actual))
                if enabled:
                    text=""
                    if abs(reference-low)<1e-10:text="Links kein weiterer Wertebereich."
                    elif abs(reference-high)<1e-10:text="Rechts kein weiterer Wertebereich."
                    explanation.set_text(text)
                    explanation.set_visible(bool(text))
                else:
                    explanation.set_visible(False)
            finally:
                updating[0]=False
        def changed(widget):
            if updating[0]:
                return
            enabled,reference=config()
            actual=settings.get_double(key)
            desired=to_value(widget.get_value(),low,high,reference,enabled)
            if abs(desired-actual)>1e-8:
                if not self.write_value(settings,key,GLib.Variant("d",desired),title,coalesce=True):
                    external()
            elif enabled and abs(actual-reference)<1e-10 and abs(widget.get_value()-50.)>1e-8:
                # The exhausted side at an endpoint is visually flat; snap
                # equal values back to the personal middle, no backend write.
                external()
        scale.connect("value-changed",changed)
        settings.connect("changed::"+key,external)
        self.appearance.connect("changed::"+CENTER_MODE,external)
        self.appearance.connect("changed::"+center_key,external)
        external()
        return scale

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
        updating = [False]
        def changed(widget):
            v = widget.get_value()
            value.set_text(fmt(v))
            if not updating[0] and abs(settings.get_double(key) - v) > 0.00001:
                if not self.write_value(settings, key, GLib.Variant("d", v), title, coalesce=True):
                    external()
        def external(*_):
            v = settings.get_double(key)
            updating[0] = True
            try:
                if abs(scale.get_value() - v) > 0.00001:
                    scale.set_value(v)
                value.set_text(fmt(v))
            finally:
                updating[0] = False
        scale.connect("value-changed", changed)
        settings.connect("changed::" + key, external)
        block.append(scale)
        box.append(block)
        return scale

if __name__ == "__main__":
    TrackpadApp().run(None)
