# SPDX-License-Identifier: GPL-2.0-or-later
"""Run only with memory GSettings and the experimental Mutter schema available."""
import os
assert os.environ.get("GSETTINGS_BACKEND") == "memory"
import sys
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib
from scroll_preferences import add_profiles
source = Gio.SettingsSchemaSource.new_from_directory(sys.argv[1], Gio.SettingsSchemaSource.get_default(), False)
bridge = Gio.Settings.new_full(source.lookup("org.gnome.shell.extensions.trackpad-window-drag", False), None, None)
scroll = Gio.Settings.new("org.gnome.mutter.trackpad-scroll")
app = Gtk.Application(application_id="org.tracky.ProfilePickerSmoke")
def activate(_):
    win = Gtk.ApplicationWindow(application=app)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    win.set_child(box)
    add_profiles(Gtk, Gio, GLib, box, scroll, lambda b, text:b.append(Gtk.Label(label=text)), bridge)
    def walk(w):
        yield w
        child=w.get_first_child()
        while child:
            yield from walk(child)
            child=child.get_next_sibling()
    items=list(walk(box))
    picker=next(w for w in items if isinstance(w,Gtk.Button) and (w.get_label() or "").startswith("Fenster erkennen"))
    entry=next(w for w in items if isinstance(w,Gtk.Entry))
    scales=[w for w in items if isinstance(w,Gtk.Scale)]
    apply=next(w for w in items if isinstance(w,Gtk.Button) and w.get_label()=="Profil übernehmen")
    picker.emit("clicked")
    token=bridge.get_string("profile-pick-request")
    assert len(token)==32 and not picker.get_sensitive()
    bridge.set_string("profile-pick-result", "wrong|firefox")
    assert entry.get_text()==""
    bridge.set_string("profile-pick-result", token+"|org.mozilla.firefox")
    assert entry.get_text()=="org.mozilla.firefox" and picker.get_sensitive()
    assert bridge.get_string("profile-pick-result")=="" and bridge.get_string("profile-pick-request")==""
    assert scroll.get_value("app-factors").unpack()=={}
    scales[1].set_value(.65)
    apply.emit("clicked")
    assert scroll.get_value("app-factors").unpack()=={"org.mozilla.firefox":(1.,.65)}
    print("Picker request, wrong nonce, valid result, ephemeral clearing, explicit saving passed",flush=True)
    win.present()
    GLib.timeout_add(300, lambda:(app.quit(),False)[1])
app.connect("activate",activate)
app.run([sys.argv[0]])
