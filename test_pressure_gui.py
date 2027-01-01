import os,sys,traceback
assert os.environ.get("GSETTINGS_BACKEND")=="memory"
sys.path.insert(0,sys.argv[1])
import pressure_control
from app import TrackpadApp
from gi.repository import Gtk,GLib
state={"active":False,"value":64,"calls":[]}
class Proc:
    def poll(self):return None if state["active"] else 0
def start(value):
    state.update(active=True,value=value);state["calls"].append(("start",value));return Proc()
def request(cmd):
    state["calls"].append(cmd)
    if cmd.startswith("SET "):state["value"]=int(cmd[4:])
    if cmd=="STOP":state["active"]=False
    return (state["value"],state["value"],899) if state["active"] else None
pressure_control.available=lambda:True
pressure_control.start=start
pressure_control.request=request
app=TrackpadApp();errors=[]
def walk(widget):
    yield widget
    child=widget.get_first_child()
    while child:
        yield from walk(child);child=child.get_next_sibling()
def button(pointer,title):
    return next(w for w in walk(pointer) if isinstance(w,Gtk.Button) and w.get_label()==title)
def begin():
    try:
        pointer=app.page_stack.get_child_by_name("pointer")
        for w in list(walk(pointer)):
            if isinstance(w,Gtk.Expander):w.set_expanded(True)
        scales=[w for w in walk(pointer) if isinstance(w,Gtk.Scale)]
        scale=next(w for w in scales if w.get_adjustment().get_lower()==48.);assert scale.get_value()==64.
        snap=app.settings_snapshot();assert snap["pressure-threshold"]==64.
        scale.set_value(96.);assert app.appearance.get_double("pressure-threshold")==96.
        assert app.history.undo()[0];assert scale.get_value()==64.
        scale.set_value(96.)
        assert app.settings_snapshot()["pressure-threshold"]==96.
        try:app.apply_snapshot({**snap,"pressure-threshold":137.});assert False
        except ValueError:pass
        assert scale.get_value()==96.
        assert not state["active"]
        button(pointer,"Druckmodus starten").emit("clicked")
        assert ("start",96) in state["calls"]
        scale.set_value(88.)
        GLib.timeout_add(1300,finish,pointer)
    except BaseException as ex:
        errors.append(ex);traceback.print_exc();app.quit()
    return False
def finish(pointer):
    try:
        assert "SET 88" in state["calls"]
        button(pointer,"Beenden").emit("clicked")
        assert "STOP" in state["calls"] and not state["active"]
        print("Druckregler: Start/Stop, Einstellung live, Backup, Undo, Grenzwerte bestanden")
    except BaseException as ex:
        errors.append(ex);traceback.print_exc()
    app.quit();return False
app.connect("activate",lambda *_:GLib.timeout_add(350,begin))
app.run([sys.argv[0]])
if errors:sys.exit(1)
