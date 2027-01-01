import os,sys,traceback
assert os.environ.get("GSETTINGS_BACKEND")=="memory"
sys.path.insert(0,sys.argv[1])
import pressure_control
pressure_control.available=lambda:False
from app import TrackpadApp
from gi.repository import Gtk,GLib
app=TrackpadApp()
errors=[]
def walk(widget):
    yield widget
    child=widget.get_first_child()
    while child:
        yield from walk(child);child=child.get_next_sibling()
def verify():
    try:
        pointer=app.page_stack.get_child_by_name("pointer")
        for w in list(walk(pointer)):
            if isinstance(w,Gtk.Expander):w.set_expanded(True)
        key="mac-pointer-trackpad2-tempo"
        scales=[w for w in walk(pointer) if isinstance(w,Gtk.Scale)]
        reset=[w for w in walk(pointer) if isinstance(w,Gtk.Button) and w.get_label()=="Zusatztempo zurücksetzen"]
        if key not in app.scroll_keys:
            assert len(scales)==2 and not reset
            assert key not in app.settings_snapshot()
            print("Older schema: extra slider safely absent")
            return False
        assert len(scales)==3 and len(reset)==1
        scale=next(w for w in scales if w.get_adjustment().get_lower()==0.5)
        assert scale.get_value()==1 and not scale.get_sensitive()
        app.pad.set_string("accel-profile","adaptive")
        app.scroll_settings.set_boolean("mac-pointer-enabled",True)
        assert scale.get_sensitive()
        native=app.pad.get_double("speed")
        scale.set_value(2.4)
        assert abs(app.scroll_settings.get_double(key)-2.4)<1e-8
        assert app.pad.get_double("speed")==native
        assert app.history.undo()[0]
        assert abs(scale.get_value()-1)<1e-8
        scale.set_value(3)
        snap=app.settings_snapshot()
        assert snap[key]==3
        try: app.apply_snapshot({**snap,key:3.1}); assert False
        except ValueError: pass
        assert scale.get_value()==3
        reset[0].emit("clicked")
        assert scale.get_value()==1
        app.apply_snapshot(snap)
        assert scale.get_value()==3
        legacy={k:v for k,v in snap.items() if k!=key}
        app.scroll_settings.set_double(key,1.8)
        app.apply_snapshot(legacy)
        assert abs(scale.get_value()-1.8)<1e-8
        app.pad.set_string("accel-profile","flat")
        assert not scale.get_sensitive()
        assert app.scroll_settings.get_double(key)==1.8
        print("Extra tempo: UI range, native unaffected, undo, reset, backup, old backup, native flat tested")
    except BaseException as e:
        errors.append(e);traceback.print_exc()
    finally: app.quit()
    return False
app.connect("activate",lambda *_:GLib.timeout_add(350,verify))
app.run([sys.argv[0]])
if errors: sys.exit(1)
