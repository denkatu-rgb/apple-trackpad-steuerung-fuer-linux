import os,sys,traceback
assert os.environ.get("GSETTINGS_BACKEND")=="memory"
sys.path.insert(0,sys.argv[1])
import pressure_control
from app import TrackpadApp
from gi.repository import Gtk,GLib
state={"level":2,"calls":[]}
pressure_control.available=lambda:True
pressure_control.sound_available=lambda:True
pressure_control.auto_request=lambda c:(True,64,"active",64)
def sound(value=None,automatic=False):
    if value is not None:state.update(level=value);state["calls"].append((automatic,value))
    return state["level"],state["level"]
pressure_control.sound_request=sound
app=TrackpadApp();errors=[]
def walk(widget):
    yield widget
    child=widget.get_first_child()
    while child:
        yield from walk(child);child=child.get_next_sibling()
def test():
    try:
        p=app.page_stack.get_child_by_name("pointer")
        choice=next(w for w in walk(p) if isinstance(w,Gtk.DropDown) and w.get_tooltip_text() and "haptische Rückmeldung" in w.get_tooltip_text())
        assert choice.get_selected()==2
        snap=app.settings_snapshot()
        choice.set_selected(0)
        assert app.appearance.get_int("click-feedback")==0 and (True,0) in state["calls"]
        assert app.history.undo()[0] and choice.get_selected()==2
        assert state["level"]==2
        choice.set_selected(1)
        assert state["level"]==1 and app.settings_snapshot()["click-feedback"]==1
        legacy={k:v for k,v in snap.items() if k!="click-feedback"}
        app.apply_snapshot(legacy)
        assert choice.get_selected()==1
        try:app.apply_snapshot({**snap,"click-feedback":3});assert False
        except ValueError:pass
        assert choice.get_selected()==1
        app.apply_snapshot(snap)
        assert choice.get_selected()==2
        print("Klickgeräusch Aus, Leise, Normal: Live-Änderung, Undo, Sicherung und alte Sicherung geprüft.")
    except BaseException as ex:
        errors.append(ex);traceback.print_exc()
    app.quit();return False
app.connect("activate",lambda *_:GLib.timeout_add(350,test))
app.run([sys.argv[0]])
if errors:sys.exit(1)
