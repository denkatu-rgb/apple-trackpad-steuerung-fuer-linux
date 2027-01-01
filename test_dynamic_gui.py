import os,sys,traceback
assert os.environ.get("GSETTINGS_BACKEND")=="memory"
sys.path.insert(0,sys.argv[1])
from app import TrackpadApp
from gi.repository import Gtk,GLib
app=TrackpadApp();errors=[]
def walk(widget):
    yield widget
    child=widget.get_first_child()
    while child:
        yield from walk(child);child=child.get_next_sibling()
def test():
    try:
        p=app.page_stack.get_child_by_name("scrolling")
        for w in list(walk(p)):
            if isinstance(w,Gtk.Expander):w.set_expanded(True)
        present={"dynamic-scroll-enabled","dynamic-scroll-strength"} <= app.scroll_keys
        switches=[w for w in walk(p) if isinstance(w,Gtk.Switch) and "Schnelle Fingerbewegungen" in (w.get_tooltip_text() or "")]
        if not present:
            assert not switches and "dynamic-scroll-enabled" not in app.settings_snapshot()
            print("Alte Schema-Version: Dynamikschalter bleibt verborgen")
            return False
        assert len(switches)==1
        switch=switches[0]
        slider=next(w for w in walk(p) if isinstance(w,Gtk.Scale) and w.get_adjustment().get_upper()==2.)
        assert not switch.get_active() and not slider.get_sensitive() and slider.get_value()==1.
        old=app.settings_snapshot()
        switch.set_active(True)
        assert app.scroll_settings.get_boolean("dynamic-scroll-enabled") and slider.get_sensitive()
        slider.set_value(.5)
        assert app.settings_snapshot()["dynamic-scroll-strength"]==.5
        assert app.history.undo()[0] and slider.get_value()==1.
        app.apply_snapshot(old)
        assert not switch.get_active() and not slider.get_sensitive()
        try:app.apply_snapshot({**old,"dynamic-scroll-strength":2.1});assert False
        except ValueError:pass
        print("Dynamik-Schalter, Stärke, Undo, Backup, Grenzwerte und Altschema geprüft.")
    except BaseException as ex:
        errors.append(ex);traceback.print_exc()
    finally:app.quit()
    return False
app.connect("activate",lambda *_:GLib.timeout_add(350,test))
app.run([sys.argv[0]])
if errors:sys.exit(1)
