# SPDX-License-Identifier: GPL-2.0-or-later
import unittest
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk
from slider_guard import ScrollDwell, protect_scale


class DwellTests(unittest.TestCase):
    def test_only_after_quiet_hover(self):
        g=ScrollDwell(300)
        self.assertFalse(g.allows(0))
        g.enter(1_000_000)
        for t in (1_050_000,1_150_000,1_300_000,1_550_000,1_600_000):
            self.assertFalse(g.allows(t))
        self.assertTrue(g.allows(1_900_000))
        self.assertTrue(g.allows(1_910_000))
        g.moved(2_000_000)
        self.assertFalse(g.allows(2_010_000))
        g.leave()
        self.assertFalse(g.allows(3_000_000))
    def test_new_hover_cannot_inherit_armed_state(self):
        g=ScrollDwell(300); g.enter(0)
        self.assertTrue(g.allows(300_000))
        g.leave(); g.enter(301_000)
        self.assertFalse(g.allows(302_000))


class GtkScaleTests(unittest.TestCase):
    def test_guard_does_not_change_direct_values_or_other_controllers(self):
        Gtk.init()
        s=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,10,1)
        s.set_value(5)
        m=s.observe_controllers()
        original=[m.get_item(i) for i in range(m.get_n_items())]
        native=[c for c in original if isinstance(c,Gtk.EventControllerScroll)]
        self.assertTrue(native)
        phase=[(c,c.get_propagation_phase()) for c in original if c not in native]
        t=[0]; motion,scroll=protect_scale(s,clock=lambda:t[0])
        self.assertTrue(all(c.get_propagation_phase()==Gtk.PropagationPhase.NONE for c in native))
        self.assertTrue(all(c.get_propagation_phase()==p for c,p in phase))
        motion.emit('enter',4.,5.)
        t[0]=50_000; self.assertFalse(scroll.emit('scroll',0.,-1.)); self.assertEqual(s.get_value(),5)
        t[0]=310_000; self.assertFalse(scroll.emit('scroll',0.,-1.)); self.assertEqual(s.get_value(),5)
        t[0]=620_000; self.assertTrue(scroll.emit('scroll',0.,-1.)); self.assertEqual(s.get_value(),6)
        t[0]=640_000; self.assertTrue(scroll.emit('scroll',0.,1.)); self.assertEqual(s.get_value(),5)
        motion.emit('leave'); self.assertFalse(scroll.emit('scroll',0.,-1.)); self.assertEqual(s.get_value(),5)
        s.set_value(8); self.assertEqual(s.get_value(),8)
        s.set_value(0); self.assertEqual(s.get_value(),0)


if __name__=='__main__': unittest.main()
