# SPDX-License-Identifier: GPL-2.0-or-later
"""Protect settings scales from an ongoing scroll gesture passing over them."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib


class ScrollDwell:
    def __init__(self, delay_ms=300):
        self.delay = delay_ms * 1000
        self.leave()

    def enter(self, now):
        self.entered = now
        self.last_scroll = None
        self.active = False

    def leave(self):
        self.entered = None
        self.last_scroll = None
        self.active = False

    def moved(self, now):
        if self.entered is not None:
            self.entered = now
            self.active = False

    def allows(self, now):
        if self.entered is None:
            return False
        quiet = self.last_scroll is None or now - self.last_scroll >= self.delay
        if not self.active:
            self.active = now - self.entered >= self.delay and quiet
        self.last_scroll = now
        return self.active


def protect_scale(scale, delay_ms=300, clock=GLib.get_monotonic_time):
    """Restore intentional wheel control after a short, quiet hover.

    A scroll gesture that started before the delay remains blocked until
    there is a pause. Unhandled scroll events propagate to the scrolled
    window. Clicking, dragging, keyboard controls and programmatic updates
    continue to work as normal.
    """
    state = ScrollDwell(delay_ms)
    # GtkRange normally consumes wheel input immediately. Turn off only its
    # built-in scroll controller, not pointer gestures or keyboard navigation.
    controllers = scale.observe_controllers()
    for i in range(controllers.get_n_items()):
        controller = controllers.get_item(i)
        if isinstance(controller, Gtk.EventControllerScroll):
            controller.set_propagation_phase(Gtk.PropagationPhase.NONE)

    motion = Gtk.EventControllerMotion.new()
    last_pos = [None]
    def enter(_controller, x, y):
        last_pos[0] = (x, y)
        state.enter(clock())
    def move(_controller, x, y):
        point = last_pos[0]
        if point is None or abs(x-point[0]) + abs(y-point[1]) >= 2:
            last_pos[0] = (x, y)
            if point is None:
                state.enter(clock())
            else:
                state.moved(clock())
    def leave(_controller):
        last_pos[0] = None
        state.leave()
    motion.connect("enter", enter)
    motion.connect("motion", move)
    motion.connect("leave", leave)
    scale.add_controller(motion)

    scroll = Gtk.EventControllerScroll.new(
        Gtk.EventControllerScrollFlags.BOTH_AXES | Gtk.EventControllerScrollFlags.DISCRETE)
    def adjust(_controller, dx, dy):
        if not (dx or dy) or not state.allows(clock()):
            return False
        delta = dx if abs(dx) > abs(dy) else -dy
        if scale.get_inverted():
            delta = -delta
        a = scale.get_adjustment()
        # If Tracky's local edge observer is present, indicate that this
        # intentional scroll was consumed by the setting, not the page.
        ancestor = scale.get_parent()
        while ancestor is not None:
            elastic = getattr(ancestor, "_tracky_elastic", None)
            if elastic is not None:
                elastic.skip_current_scroll()
                break
            ancestor = ancestor.get_parent()
        scale.set_value(max(a.get_lower(), min(a.get_upper(),
                        scale.get_value() + delta * a.get_step_increment())))
        return True
    scroll.connect("scroll", adjust)
    scale.add_controller(scroll)
    scale.set_tooltip_text("Klicken oder ziehen: sofort. Scrollen: erst nach 0,3 s ruhigem Verweilen.")
    return motion, scroll
