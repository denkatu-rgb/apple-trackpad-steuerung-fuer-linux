# SPDX-License-Identifier: GPL-2.0-or-later
"""Native GTK smoke test without the user's real GSettings/desktop preview."""
import os,sys,traceback
assert os.environ["GSETTINGS_BACKEND"]=="memory"
sys.path.insert(0,sys.argv[1])
from elastic_scroll import ElasticScroll
from slider_guard import protect_scale
from gi.repository import Gtk,Gio,GLib,Gdk
import time
source=Gio.SettingsSchemaSource.new_from_directory(sys.argv[1]+"/ui-schemas", Gio.SettingsSchemaSource.get_default(),False)
settings=Gio.Settings.new_full(source.lookup("org.tracky.appearance",False),None,None)
app=Gtk.Application(application_id="org.tracky.ElasticWidgetSmoke")
errors=[]
class FakeController:
    def __init__(self,unit):
        self.unit=unit
    def get_unit(self):return self.unit
    def get_current_event_state(self): return Gdk.ModifierType(0)
    def get_current_event(self): return None
def activate(_):
    win=Gtk.ApplicationWindow(application=app,title="headless spring smoke")
    win.set_default_size(360,250)
    content=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4)
    for i in range(25):
        b=Gtk.Button(label=f"Schaltfläche {i}")
        b.set_size_request(-1,34)
        content.append(b)
        if i==0: first=b
    scale=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,10,1)
    scale.set_value(5)
    clock=[0]
    motion,guard=protect_scale(scale,clock=lambda:clock[0])
    content.append(scale)
    widget=ElasticScroll(content,settings)
    win.set_child(widget.outer)
    win.present()
    def check(desc):
        ok,bounds=first.compute_bounds(widget.scroll)
        assert ok,desc
        return bounds
    def find_button(w):
        while w is not None:
            if w==first: return True
            w=w.get_parent()
        return False
    def verify():
        try:
            assert win.get_mapped()
            low,high=widget.get_range()
            assert high-low>100,(low,high)
            print("native scroll extent",high,flush=True)
            assert not settings.get_boolean("elastic-enabled")
            widget.gtk_settings.set_property("gtk-enable-animations",True)
            assert widget.available(), "legacy disabled flag must not disable Tracky spring"
            before=check("initial bounds")
            before_page=widget.adjust.get_page_size()
            before_upper=widget.adjust.get_upper()
            surface=FakeController(Gdk.ScrollUnit.SURFACE)
            wheel=FakeController(Gdk.ScrollUnit.WHEEL)
            assert widget.on_scroll(surface,0,-12.) is False
            widget.flush_pending()
            assert widget.shift>0
            assert widget.adjust.get_value()==0.
            assert widget.adjust.get_page_size()==before_page
            assert widget.adjust.get_upper()==before_upper
            # A literal allocation recomputed in the same frame below.
            widget.frame.allocate(widget.frame.get_width(),widget.frame.get_height(),-1,None)
            after=check("shifted bounds")
            assert abs((after.get_y()-before.get_y())-widget.shift)<1.1,(before.get_y(),after.get_y(),widget.shift)
            assert find_button(widget.scroll.pick(after.get_x()+10,after.get_y()+10,Gtk.PickFlags.DEFAULT)), "transformed button not pickable"
            widget.on_pressed()
            held=widget.shift
            assert widget.held and held>0
            widget.on_released()
            assert widget.tick
            widget.cancel()
            assert widget.shift==0 and not widget.tick
            assert widget.on_scroll(surface,0,-14.) is False
            motion.emit("enter",0.,0.)
            clock[0]=300000
            assert guard.emit("scroll",0.,-1.)
            widget.flush_pending()
            assert widget.shift==0 and scale.get_value()==6
            assert widget.on_scroll(surface,0,-14.) is False
            widget.flush_pending()
            assert widget.shift>0
            assert widget.on_scroll(wheel,0,1.) is False
            assert widget.shift==0
            assert widget.on_scroll(surface,0,-14.) is False
            widget.flush_pending()
            widget.gtk_settings.set_property("gtk-enable-animations",False)
            assert widget.shift==0 and not widget.available()
            widget.gtk_settings.set_property("gtk-enable-animations",True)
            assert widget.on_scroll(surface,0,-14.) is False
            widget.flush_pending()
            assert widget.shift>0
            widget.on_end()
            assert widget.tick
            def rebound_done():
                try:
                    assert abs(widget.shift)<.1,(widget.shift,widget.tick)
                    settled=check("natural settled allocation")
                    assert abs(settled.get_y()-before.get_y())<1.1,(settled.get_y(),before.get_y())
                    print("native bounds unchanged, hit-testing, real scale-guard callback, wheel, reduced animation, natural allocation rebound OK",flush=True)
                    widget.adjust.set_value(high-20.)
                    widget.last_surface=True
                    widget.on_decelerate(surface,0.,1500.)
                    widget.last_sample=(time.monotonic()-.02,high-20.)
                    widget.adjust.set_value(high)
                    assert widget.tick
                    assert widget.adjust.get_value()==high
                    widget.cancel()
                    print("kinetic-edge visual impulse starts at bounded native adjustment, no input injected",flush=True)
                except BaseException as e:
                    errors.append(e);traceback.print_exc()
                app.quit()
                return False
            GLib.timeout_add(1300,rebound_done)
        except BaseException as e:
            errors.append(e);traceback.print_exc();app.quit()
        return False
    GLib.timeout_add(250,verify)
app.connect("activate",activate)
app.run([sys.argv[0]])
if errors: sys.exit(1)
