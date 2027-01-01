# SPDX-License-Identifier: GPL-2.0-or-later
"""Run against extracted package using a private D-Bus and memory settings."""
import os, sys, traceback
assert os.environ.get("GSETTINGS_BACKEND") == "memory"
assert os.environ.get("XDG_CURRENT_DESKTOP") == "TRACKY-TEST"
sys.path.insert(0,sys.argv[1])
from app import TrackpadApp
from gi.repository import Gtk, Gio, GLib

app=TrackpadApp()
error=[]
def walk(widget):
    yield widget
    child=widget.get_first_child()
    while child:
        yield from walk(child)
        child=child.get_next_sibling()
def children(widget, cls):
    return [w for w in walk(widget) if isinstance(w, cls)]
def button(widget,title):
    return next(w for w in children(widget,Gtk.Button) if w.get_label()==title)

def verify():
    try:
        win=app.props.active_window
        stack=app.page_stack
        names=[stack.get_pages().get_item(i).get_name() for i in range(stack.get_pages().get_n_items())]
        assert names==["pointer","scrolling","gestures","profiles"],names
        assert win.get_width()<=500 and win.get_height()<=480,(win.get_width(),win.get_height())
        print("Fenster",win.get_width(),win.get_height(),flush=True)
        pad=app.pad
        pointer=stack.get_child_by_name("pointer")
        for w in list(walk(pointer)):
            if isinstance(w,Gtk.Expander):w.set_expanded(True)
        accel=children(pointer,Gtk.DropDown)[0]
        pointer_scale=children(pointer,Gtk.Scale)[0]
        prev=pad.get_double("speed")
        pointer_scale.set_value(75.)
        assert abs(pad.get_double("speed")-.5)<1e-6
        win.lookup_action("undo").activate(None)
        assert abs(pad.get_double("speed")-prev)<1e-6
        pad.set_double("speed",.7)
        assert abs(pointer_scale.get_value()-85.)<1e-6
        accel.set_selected(2)
        assert pad.get_string("accel-profile")=="flat"
        pad.set_string("accel-profile","adaptive")
        assert accel.get_selected()==1
        assert not app.history.undo()[0]
        assert pad.get_string("accel-profile")=="adaptive"

        snap=app.settings_snapshot()
        assert snap["profile-assistant-enabled"] is False
        bad_assistant={**snap,"profile-assistant-enabled":"true","speed":.9}
        try: app.apply_snapshot(bad_assistant); assert False
        except ValueError: pass
        assert abs(pad.get_double("speed")-.7)<1e-6
        legacy_assistant={k:v for k,v in snap.items() if k!="profile-assistant-enabled"}
        app.appearance.set_boolean("profile-assistant-enabled",True)
        app.apply_snapshot(legacy_assistant)
        assert app.appearance.get_boolean("profile-assistant-enabled")
        app.apply_snapshot(snap)
        assert not app.appearance.get_boolean("profile-assistant-enabled")
        assert snap["elastic-enabled"] is False
        assert snap["elastic-edge-px"]==90. and snap["elastic-return-ms"]==80.
        invalid={**snap,"elastic-edge-px":161.,"speed":.9}
        try: app.apply_snapshot(invalid); assert False
        except ValueError: pass
        assert abs(pad.get_double("speed")-.7)<1e-6
        before=app.history_snapshot()
        changed={**snap,"elastic-enabled":True,"elastic-edge-px":75.,"elastic-return-ms":100.}
        app.apply_snapshot(changed)
        assert app.appearance.get_boolean("elastic-enabled")
        assert app.appearance.get_double("elastic-edge-px")==75.
        app.history.record(before,"Randfedern-Backup")
        assert app.history.undo()[0]
        assert not app.appearance.get_boolean("elastic-enabled")
        assert app.appearance.get_double("elastic-edge-px")==90.
        # Older backup files have no local appearance keys; don't overwrite.
        app.appearance.set_double("elastic-return-ms",110.)
        legacy={k:v for k,v in snap.items() if not k.startswith("elastic-")}
        app.apply_snapshot(legacy)
        assert app.appearance.get_double("elastic-return-ms")==110.
        app.apply_snapshot(snap)
        has_mac={"mac-pointer-enabled","mac-pointer-strength"} <= app.scroll_keys
        if has_mac:
            assert snap["mac-pointer-enabled"] is False
            assert snap["mac-pointer-strength"]==1.
            curve_toggle=next(w for w in children(pointer,Gtk.Switch) if "Optionales experimentelles Mutter-Modul" in (w.get_tooltip_text() or ""))
            curve_slider=next(w for w in children(pointer,Gtk.Scale)[1:] if w.get_adjustment().get_upper()==100.)
            curve_toggle.set_active(True)
            curve_slider.set_value(60.)
            assert app.scroll_settings.get_boolean("mac-pointer-enabled")
            assert abs(app.scroll_settings.get_double("mac-pointer-strength")-.6)<1e-6
            assert app.settings_snapshot()["mac-pointer-enabled"] is True
            invalid={**snap,"mac-pointer-strength":1.5,"speed":.9}
            try: app.apply_snapshot(invalid); assert False
            except ValueError: pass
            assert abs(pad.get_double("speed")-.7)<1e-6
            app.apply_snapshot(snap)
            assert not app.scroll_settings.get_boolean("mac-pointer-enabled") and app.scroll_settings.get_double("mac-pointer-strength")==1.
            assert not curve_toggle.get_active() and curve_slider.get_value()==100.
        else:
            invalid={**snap,"mac-pointer-enabled":False,"mac-pointer-strength":.6,"speed":.9}
            try: app.apply_snapshot(invalid); assert False
            except ValueError: pass
            assert abs(pad.get_double("speed")-.7)<1e-6

        stack.set_visible_child_name("scrolling")
        scrolling=stack.get_visible_child()
        exp=children(scrolling,Gtk.Expander)
        assert exp and all(not w.get_expanded() for w in exp)
        for w in exp: w.set_expanded(True)
        assert len(children(scrolling,Gtk.Scale))>=5
        stack.set_visible_child_name("gestures")
        gestures=stack.get_visible_child()
        for w in children(gestures,Gtk.Expander): w.set_expanded(True)
        assert len(children(gestures,Gtk.Scale))>=3

        stack.set_visible_child_name("profiles")
        profiles=stack.get_visible_child()
        for w in children(profiles,Gtk.Expander):w.set_expanded(True)
        entry=children(profiles,Gtk.Entry)[0]
        slower=button(profiles,"Zu schnell")
        faster=button(profiles,"Zu langsam")
        assert not slower.get_sensitive() and not faster.get_sensitive()
        before=app.scroll_settings.get_value("app-factors").unpack()
        entry.set_text("firefox")
        assert slower.get_sensitive() and faster.get_sensitive()
        slower.emit("clicked")
        assert app.scroll_settings.get_value("app-factors").unpack()==before
        button(profiles,"Profil übernehmen").emit("clicked")
        x,y=app.scroll_settings.get_value("app-factors").unpack()["firefox"]
        assert .85<x<.9 and abs(x-y)<1e-10
        win.lookup_action("undo").activate(None)
        assert app.scroll_settings.get_value("app-factors").unpack()==before
        assert all(abs(w.get_value()-1.)<1e-10 for w in children(profiles,Gtk.Scale)[:2])
        picker=button(profiles,"Fenster erkennen (4 Sekunden)")
        picker.emit("clicked")
        token=app.drag.get_string("profile-pick-request")
        assert len(token)==32
        app.drag.set_string("profile-pick-result",token+"|org.mozilla.firefox")
        assert entry.get_text()=="org.mozilla.firefox"

        win.lookup_action("test").activate(None)
        assert app.test_window.get_visible()
        app.test_window.close()
        win.lookup_action("backup").activate(None)
        assert app.setup_window.get_visible()
        app.setup_window.close()
        print("4 Reiter, Fenstergröße, Synchronisierung, Rückgängig, Profile, Fensterauswahl, Testfenster und Sicherungsfenster OK",flush=True)
    except BaseException as e:
        error.append(e); traceback.print_exc()
    app.quit()
    return False
def activate(_):
    GLib.timeout_add(500,verify)
app.connect("activate",activate)
app.run([sys.argv[0]])
if error: sys.exit(1)
