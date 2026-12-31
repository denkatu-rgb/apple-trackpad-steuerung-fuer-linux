# SPDX-License-Identifier: GPL-2.0-or-later
"""Tracky's local edge spring; never changes GTK or native scroll adjustments.

The GTK internal unclamped scrollbar value is private. Observe surface
scroll input before native processing, compare the public adjustment after
processing, and estimate the residual at a real vertical boundary. Display
only a transformed child allocation; GtkScrolledWindow remains responsible
for scroll focus, wheel input, clipping, accessibility and native kinetic
scrolling. Kinetic edge hits use an approximate visual impulse.
"""
import math
import time
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gsk", "4.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Gtk, Gdk, Gsk, Graphene, GLib

RAW_MAX = 100.0
# GTK 4.14 scales surface event deltas by 2.5. This only estimates a visual
# residual; the native GTK scroll distance is never set by Tracky.
SURFACE_GAIN = 2.5
EDGE_EPSILON = .1

def bounded(x, lo, hi):
    return min(hi, max(lo, x))

def residual(raw, before, after, lower, upper, requested):
    if not all(math.isfinite(x) for x in (raw,before,after,lower,upper,requested)) or upper - lower <= EDGE_EPSILON:
        return 0.
    excess = requested - (after-before)
    if after <= lower + EDGE_EPSILON:
        return bounded(min(raw,0.) + excess, -RAW_MAX, 0.)
    if after >= upper - EDGE_EPSILON:
        return bounded(max(raw,0.) + excess, 0., RAW_MAX)
    return 0.

def displayed(raw, limit):
    if not raw:
        return 0.
    limit=bounded(limit,20.,160.)
    return -math.copysign(limit * (1.-math.exp(-2.*abs(raw)/limit)), raw)

def rebound(start, elapsed_s, tau_s):
    t=max(0.,elapsed_s)/max(.04,tau_s)
    return start*(1.+t)*math.exp(-t)

class ShiftLayout(Gtk.LayoutManager):
    __gtype_name__ = "TrackyShiftLayout"
    def __init__(self):
        super().__init__()
        self.shift=0.
    def do_get_request_mode(self, widget):
        child=widget.get_first_child()
        if child is None:
            return Gtk.SizeRequestMode.CONSTANT_SIZE
        return child.get_request_mode()
    def do_measure(self, widget, orientation, for_size):
        child=widget.get_first_child()
        if child is None or not child.should_layout():
            return 0,0,-1,-1
        return child.measure(orientation, for_size)
    def do_allocate(self, widget, width, height, baseline):
        child=widget.get_first_child()
        if child is None or not child.should_layout():
            return
        point=Graphene.Point()
        point.init(0.,self.shift)
        transform=Gsk.Transform.new().translate(point)
        child.allocate(width,height,baseline,transform)

class ElasticScroll:
    """A Box containing an ordinary GtkScrolledWindow; attach a passive spring."""
    def __init__(self, content, settings):
        self.settings=settings
        self.outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL, vexpand=True, hexpand=True)
        self.outer._tracky_elastic=self
        self.scroll=Gtk.ScrolledWindow(vexpand=True,hexpand=True)
        self.scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        self.scroll.set_propagate_natural_height(False)
        # Gtk.Frame owns child lifetime. Our layout manager provides the
        # visual allocation transform without changing measured content size.
        self.content=content
        self.frame=Gtk.Frame()
        self.frame.add_css_class("tracky-elastic-content")
        self.frame.set_child(content)
        self.layout=ShiftLayout()
        self.frame.set_layout_manager(self.layout)
        self.scroll.set_child(self.frame)
        self.outer.append(self.scroll)
        self.adjust=self.scroll.get_vadjustment()
        self.raw=self.shift=0.
        self.tick=self.idle=self.grace=self.settle=0
        self.pending=None
        self.last_surface=False
        self.kinetic_until=0.
        self.kinetic_direction=0.
        self.last_sample=(time.monotonic(),self.adjust.get_value())
        self.held=False
        self.gtk_settings=self.outer.get_settings()
        self.controller=Gtk.EventControllerScroll.new(
            Gtk.EventControllerScrollFlags.BOTH_AXES | Gtk.EventControllerScrollFlags.KINETIC)
        self.controller.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self.controller.connect("scroll-begin",self.on_begin)
        self.controller.connect("scroll",self.on_scroll)
        self.controller.connect("scroll-end",self.on_end)
        self.controller.connect("decelerate",self.on_decelerate)
        self.outer.add_controller(self.controller)
        self.click=Gtk.GestureClick.new()
        self.click.set_button(0)
        self.click.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self.click.connect("pressed",self.on_pressed)
        self.click.connect("released",self.on_released)
        self.click.connect("stopped",self.on_released)
        self.outer.add_controller(self.click)
        self.outer.connect("unmap",lambda *_:self.cancel())
        self.adjust.connect("value-changed",self.adjustment_changed)
        self.settings.connect("changed::elastic-enabled",lambda *_:self.settings_changed())
        self.settings.connect("changed::elastic-edge-px",lambda *_:self.settings_changed())
        self.settings.connect("changed::elastic-return-ms",lambda *_:self.settings_changed())
        self.gtk_settings.connect("notify::gtk-enable-animations",lambda *_:self.settings_changed())

    def available(self):
        return self.settings.get_boolean("elastic-enabled") and self.gtk_settings.get_property("gtk-enable-animations")

    def get_range(self):
        return self.adjust.get_lower(),max(self.adjust.get_lower(),
                    self.adjust.get_upper()-self.adjust.get_page_size())

    def set_shift(self,value):
        self.shift=value
        self.layout.shift=value
        if abs(value)>.1:
            self.scroll.add_css_class("tracky-spring-active")
        else:
            self.scroll.remove_css_class("tracky-spring-active")
        self.frame.queue_allocate()

    def clear_settle(self):
        if self.settle:
            GLib.source_remove(self.settle)
            self.settle=0

    def cancel_tick(self):
        if self.tick:
            self.outer.remove_tick_callback(self.tick)
            self.tick=0
        self.clear_settle()

    def schedule_settle(self, duration):
        # If rendering is throttled or the frame clock stalls, a timer still
        # guarantees the visual transform is cleared after the spring.
        self.clear_settle()
        def finish():
            self.settle=0
            self.cancel_tick()
            self.raw=0.
            self.set_shift(0.)
            return GLib.SOURCE_REMOVE
        self.settle=GLib.timeout_add(int(min(2.,duration)*1000),finish)

    def complete_tick(self):
        self.tick=0
        self.clear_settle()
        self.set_shift(0.)
        return GLib.SOURCE_REMOVE

    def clear_grace(self):
        if self.grace:
            GLib.source_remove(self.grace)
            self.grace=0

    def cancel(self):
        self.cancel_tick()
        self.clear_grace()
        if self.idle:
            GLib.source_remove(self.idle)
            self.idle=0
        self.pending=None
        self.kinetic_until=0.
        self.last_surface=False
        self.raw=0.
        self.held=False
        self.set_shift(0.)

    def settings_changed(self):
        if not self.available():
            self.cancel()
        elif self.raw:
            self.set_shift(displayed(self.raw,self.settings.get_double("elastic-edge-px")))
        elif self.tick:
            self.cancel_tick()
            self.start_rebound()

    def on_begin(self,*_):
        self.cancel()

    def _blocked_target(self, controller):
        # Drop-downs, spin buttons and scrollbars may consume scroll without
        # moving the main adjustment. Do not fake a page spring on them.
        event=controller.get_current_event()
        native=self.outer.get_native()
        if not event or not native:
            return False
        try:
            ok,x,y=event.get_position()
            if not ok:
                return False
            tx,ty=native.get_surface_transform()
            point=Graphene.Point()
            point.init(x+tx,y+ty)
            ok,local=native.compute_point(self.outer,point)
            if not ok:
                return False
            w=self.outer.pick(local.x,local.y,Gtk.PickFlags.DEFAULT)
            while w is not None and w != self.outer:
                if isinstance(w,(Gtk.DropDown,Gtk.SpinButton,Gtk.Scrollbar)):
                    return True
                if isinstance(w,Gtk.ScrolledWindow) and w != self.scroll:
                    return True
                w=w.get_parent()
        except (TypeError,AttributeError,RuntimeError,ValueError):
            return False
        return False

    def on_scroll(self,controller,dx,dy):
        self.flush_pending()
        # The surface unit distinguishes continuous touch gestures from the
        # discrete wheel. Never change stock mouse-wheel handling.
        if (not self.available() or controller.get_unit()!=Gdk.ScrollUnit.SURFACE
                or not math.isfinite(dy) or not dy
                or controller.get_current_event_state() & (Gdk.ModifierType.SHIFT_MASK|Gdk.ModifierType.CONTROL_MASK|Gdk.ModifierType.ALT_MASK|Gdk.ModifierType.SUPER_MASK|Gdk.ModifierType.BUTTON1_MASK|Gdk.ModifierType.BUTTON2_MASK|Gdk.ModifierType.BUTTON3_MASK)):
            self.cancel()
            return False
        if self.held or self._blocked_target(controller):
            self.cancel()
            return False
        lower,upper=self.get_range()
        if upper-lower<=EDGE_EPSILON:
            self.cancel()
            return False
        if self.tick:
            self.cancel_tick()
            self.raw=0.
            self.set_shift(0.)
        self.last_surface=True
        self.kinetic_until=0.
        self.pending=[self.adjust.get_value(),dy*SURFACE_GAIN,False]
        self.idle=GLib.idle_add(self._flush_idle)
        self.clear_grace()
        self.grace=GLib.timeout_add(125,self.on_grace)
        return False

    def skip_current_scroll(self):
        # A scale whose 300ms guard accepted intentional scroll takes
        # precedence. Called by the scale guard after its native value write.
        if self.pending is not None:
            self.pending[2]=True

    def _flush_idle(self):
        self.idle=0
        self.flush_pending()
        return GLib.SOURCE_REMOVE

    def flush_pending(self):
        if self.idle:
            GLib.source_remove(self.idle)
            self.idle=0
        pending,self.pending=self.pending,None
        if pending is None:
            return
        if pending[2] or not self.available():
            self.cancel()
            return
        before,delta,_=pending
        lower,upper=self.get_range()
        self.observe_step(before,self.adjust.get_value(),lower,upper,delta)

    def observe_step(self,before,after,lower,upper,delta):
        """Post-native-processing observation, also useful in isolated tests."""
        self.raw=residual(self.raw,before,after,lower,upper,delta)
        self.set_shift(displayed(self.raw,self.settings.get_double("elastic-edge-px")))

    def on_grace(self):
        self.grace=0
        self.flush_pending()
        self.start_rebound()
        return GLib.SOURCE_REMOVE

    def on_end(self,*_):
        self.clear_grace()
        self.flush_pending()
        self.start_rebound()

    def on_decelerate(self,_controller,vx,vy):
        # Permit a brief independent visual impulse when the native kinetic
        # adjustment later reaches an edge. No synthetic scrolls are sent.
        if self.last_surface and self.available() and math.isfinite(vy) and abs(vy)>30.:
            self.kinetic_direction=math.copysign(1.,vy)
            self.kinetic_until=time.monotonic()+1.8
            self.last_sample=(time.monotonic(),self.adjust.get_value())

    def adjustment_changed(self,*_):
        now=time.monotonic()
        value=self.adjust.get_value()
        last_t,last_value=self.last_sample
        self.last_sample=(now,value)
        if self.pending is not None or not self.available():
            return
        lower,upper=self.get_range()
        if lower+EDGE_EPSILON<value<upper-EDGE_EPSILON:
            if self.shift:
                self.cancel_tick()
                self.raw=0.
                self.set_shift(0.)
            return
        hit=((self.kinetic_direction>0 and value>=upper-EDGE_EPSILON and last_value<upper-EDGE_EPSILON)
             or (self.kinetic_direction<0 and value<=lower+EDGE_EPSILON and last_value>lower+EDGE_EPSILON))
        dt=now-last_t
        if hit and now<=self.kinetic_until and 0.001<dt<.2 and upper-lower>EDGE_EPSILON and not self.held:
            self.kinetic_until=0.
            velocity=abs(value-last_value)/dt
            raw=bounded(velocity*.045,0.,RAW_MAX)*self.kinetic_direction
            if abs(raw)>1.:
                self.start_impulse(displayed(raw,self.settings.get_double("elastic-edge-px")))

    def start_impulse(self,peak):
        if not self.available() or self.held:
            return
        self.cancel_tick()
        raw_start=self.shift
        t0=time.monotonic()
        tau=self.settings.get_double("elastic-return-ms")/1000.
        def step(_widget,_clock):
            elapsed=time.monotonic()-t0
            if not self.available() or elapsed>2.:
                return self.complete_tick()
            if elapsed<.070:
                phase=elapsed/.070
                x=raw_start+(peak-raw_start)*(phase*phase*(3.-2.*phase))
            else:
                x=rebound(peak,elapsed-.070,tau)
                if abs(x)<.1:
                    return self.complete_tick()
            self.set_shift(x)
            return GLib.SOURCE_CONTINUE
        self.raw=0.
        self.tick=self.outer.add_tick_callback(step)
        self.schedule_settle(.070+12.*tau)

    def start_rebound(self):
        if self.held or self.tick:
            return
        if not self.available() or abs(self.shift)<.1:
            self.raw=0.
            self.set_shift(0.)
            return
        start=self.shift
        self.raw=0.
        t0=time.monotonic()
        tau=self.settings.get_double("elastic-return-ms")/1000.
        def step(_widget,_clock):
            elapsed=time.monotonic()-t0
            value=rebound(start,elapsed,tau)
            if not self.available() or abs(value)<.1 or elapsed>2.:
                return self.complete_tick()
            self.set_shift(value)
            return GLib.SOURCE_CONTINUE
        self.tick=self.outer.add_tick_callback(step)
        self.schedule_settle(12.*tau)

    def on_pressed(self,*_):
        # Keep the already transformed target steady during the click.
        self.flush_pending()
        self.cancel_tick()
        self.clear_grace()
        self.kinetic_until=0.
        self.held=True
        self.raw=0.

    def on_released(self,*_):
        self.held=False
        self.start_rebound()
