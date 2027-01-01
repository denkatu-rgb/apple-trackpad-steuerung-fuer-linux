# SPDX-License-Identifier: GPL-2.0-or-later
import os,sys,traceback
assert os.environ.get("GSETTINGS_BACKEND")=="memory"
sys.path.insert(0,sys.argv[1])
from app import TrackpadApp,speed_level,speed_range
from personal_center import MODE,SPEED,STRENGTH,to_position,to_value
from gi.repository import Gtk,GLib
app=TrackpadApp()
errors=[]
def walk(widget):
    yield widget
    child=widget.get_first_child()
    while child:
        yield from walk(child);child=child.get_next_sibling()
def children(widget,cls):
    return [w for w in walk(widget) if isinstance(w,cls)]
def button(widget,title):
    return next(w for w in children(widget,Gtk.Button) if w.get_label()==title)
def assert_close(a,b):assert abs(a-b)<1e-8,(a,b)
def verify():
    try:
        pointer=app.page_stack.get_child_by_name("pointer")
        for w in list(walk(pointer)):
            if isinstance(w,Gtk.Expander):w.set_expanded(True)
        pad=app.pad
        local=app.appearance
        scroll=app.scroll_settings
        assert speed_level(0)=="1" and speed_level(100)=="10" and speed_level(50)=="5,5"
        assert speed_range(.5,.5,3.)=="1" and speed_range(3.,.5,3.)=="10"
        speed=.82
        strength=.73
        pad.set_double("speed",speed)
        has_mac={"mac-pointer-enabled","mac-pointer-strength"}<=app.scroll_keys
        if has_mac:
            scroll.set_double("mac-pointer-strength",strength)
        scales=children(pointer,Gtk.Scale)
        speed_scale=scales[0]
        assert not local.get_boolean(MODE)
        assert_close(speed_scale.get_value(),to_position(speed,-1.,1.,0.,False))
        prior_snapshot=app.settings_snapshot()
        capture=button(pointer,"Aktuelle Werte als Mitte")
        capture.emit("clicked")
        assert local.get_boolean(MODE)
        assert_close(local.get_double(SPEED),speed)
        assert_close(pad.get_double("speed"),speed)
        assert_close(speed_scale.get_value(),50.)
        if has_mac:
            strength_scale=next(w for w in scales[1:] if w.get_adjustment().get_upper()==100.)
            assert_close(local.get_double(STRENGTH),strength)
            assert_close(scroll.get_double("mac-pointer-strength"),strength)
            assert_close(strength_scale.get_value(),50.)
        assert app.history.undo()[0]
        assert not local.get_boolean(MODE)
        assert_close(local.get_double(SPEED),prior_snapshot[SPEED])
        assert_close(pad.get_double("speed"),speed)
        capture.emit("clicked")
        speed_scale.set_value(51.)
        moved=to_value(51.,-1.,1.,speed)
        assert_close(pad.get_double("speed"),moved)
        assert abs(moved-speed)<.005
        pad.set_double("speed",.93)
        assert_close(speed_scale.get_value(),to_position(.93,-1.,1.,speed))
        assert_close(pad.get_double("speed"),.93)
        speed_scale.set_value(0.)
        assert_close(pad.get_double("speed"),-1.)
        speed_scale.set_value(100.)
        assert_close(pad.get_double("speed"),1.)
        capture.emit("clicked")
        assert_close(local.get_double(SPEED),1.)
        assert_close(speed_scale.get_value(),50.)
        speed_scale.set_value(75.)
        assert_close(pad.get_double("speed"),1.)
        assert_close(speed_scale.get_value(),50.)
        speed_scale.set_value(0.)
        assert_close(pad.get_double("speed"),-1.)
        local.set_boolean(MODE,False)
        assert_close(pad.get_double("speed"),-1.)
        assert_close(speed_scale.get_value(),0.)
        # Capture uses only current values, not hardcoded personal data.
        pad.set_double("speed",.21)
        capture.emit("clicked")
        assert_close(local.get_double(SPEED),.21)
        old=app.settings_snapshot()
        assert old[MODE] is True and old[SPEED]==.21
        bad={**old,SPEED:2.,"speed":.1}
        try:app.apply_snapshot(bad);assert False
        except ValueError:pass
        assert_close(pad.get_double("speed"),.21)
        legacy={k:v for k,v in old.items() if k not in (MODE,SPEED,STRENGTH)}
        app.apply_snapshot(legacy)
        assert local.get_boolean(MODE) and local.get_double(SPEED)==.21
        button(pointer,"Persönliche Mitte zurücksetzen").emit("clicked")
        assert not local.get_boolean(MODE) and local.get_double(SPEED)==0.
        assert_close(pad.get_double("speed"),.21)
        assert app.history.undo()[0]
        assert local.get_boolean(MODE) and local.get_double(SPEED)==.21
        assert_close(pad.get_double("speed"),.21)
        print("Persönliche Mitte: exakte Referenzen, voller Bereich, feinere Zone, externe Sync, Extrem-Mitte, Aus, Reset/Undo, Backup/Altformat OK"+(" inkl. Mac-Kurvenstärke" if has_mac else " (ohne optionales Mac-Schema)"),flush=True)
    except BaseException as e:
        errors.append(e);traceback.print_exc()
    app.quit();return False
app.connect("activate",lambda *_:GLib.timeout_add(350,verify))
app.run([sys.argv[0]])
if errors: sys.exit(1)
