import os,sys,traceback
assert os.environ.get("GSETTINGS_BACKEND")=="memory"
sys.path.insert(0,sys.argv[1])
import pressure_control
from app import TrackpadApp
from gi.repository import Gtk,GLib
state={"enabled":True,"value":93,"calls":[]}
def auto(cmd):
    state["calls"].append(cmd)
    if cmd.startswith("SET "):state["value"]=int(cmd[4:])
    elif cmd=="ON":state["enabled"]=True
    elif cmd=="OFF":state["enabled"]=False
    return state["enabled"],state["value"],"active" if state["enabled"] else "off",state["value"] if state["enabled"] else 0
pressure_control.available=lambda:True
pressure_control.auto_request=auto
pressure_control.request=lambda c:None
app=TrackpadApp();errors=[]
def walk(widget):
    yield widget
    child=widget.get_first_child()
    while child:
        yield from walk(child);child=child.get_next_sibling()
def begin():
    try:
        # Keep a nonpreset value without silently rounding to a preset.
        app.appearance.set_double("pressure-threshold",93.482)
        pointer=app.page_stack.get_child_by_name("pointer")
        presets={w.get_label():w for w in walk(pointer) if isinstance(w,Gtk.ToggleButton) and w.get_label() in ("Leicht","Mittel","Stark")}
        assert set(presets)=={"Leicht","Mittel","Stark"}
        assert not any(w.get_active() for w in presets.values())
        assert app.appearance.get_double("pressure-threshold")==93.482
        presets["Stark"].set_active(True)
        assert app.appearance.get_double("pressure-threshold")==128.
        assert app.history.undo()[0]
        assert app.appearance.get_double("pressure-threshold")==93.482
        presets["Mittel"].set_active(True)
        assert app.appearance.get_double("pressure-threshold")==96.
        GLib.timeout_add(1100,finish,pointer)
    except BaseException as ex:
        errors.append(ex);traceback.print_exc();app.quit()
    return False
def finish(pointer):
    try:
        assert "SET 96" in state["calls"]
        switch=next(w for w in walk(pointer) if isinstance(w,Gtk.Switch) and w.get_parent().get_first_child().get_label()=="Automatisch einschalten")
        assert switch.get_active()
        switch.set_active(False);assert not state["enabled"]
        switch.set_active(True);assert state["enabled"]
        assert app.props.active_window.get_width()==460
        print("Drei Stufen, individuelle Altwerte, Undo, Automatik AN/AUS und kompakte Fensterbreite geprüft.")
    except BaseException as ex:
        errors.append(ex);traceback.print_exc()
    app.quit();return False
app.connect("activate",lambda *_:GLib.timeout_add(350,begin))
app.run([sys.argv[0]])
if errors:sys.exit(1)
