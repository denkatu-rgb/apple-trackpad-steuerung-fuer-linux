# SPDX-License-Identifier: GPL-2.0-or-later
import os
import unittest
from gi.repository import Gio, GLib
from change_history import ChangeHistory

class HistoryTests(unittest.TestCase):
    def setUp(self):
        assert os.environ.get("GSETTINGS_BACKEND") == "memory"
        self.pad = Gio.Settings.new("org.gnome.desktop.peripherals.touchpad")
        self.pad.reset("speed")
        self.pad.reset("accel-profile")
        self.h = ChangeHistory()
    def test_coalesce_and_reset_user_override(self):
        self.assertIsNone(self.pad.get_user_value("speed"))
        default = self.pad.get_double("speed")
        self.h.set(self.pad, "speed", GLib.Variant("d", .5), "Zeiger", True)
        self.h.set(self.pad, "speed", GLib.Variant("d", .7), "Zeiger", True)
        self.assertTrue(self.h.undo()[0])
        self.assertAlmostEqual(self.pad.get_double("speed"), default)
        self.assertIsNone(self.pad.get_user_value("speed"))
    def test_external_change_not_undone(self):
        self.h.set(self.pad, "speed", GLib.Variant("d", .5), "Zeiger")
        self.pad.set_double("speed", .8)
        self.assertFalse(self.h.undo()[0])
        self.assertAlmostEqual(self.pad.get_double("speed"), .8)
    def test_group_reset_and_undo(self):
        self.pad.set_double("speed", .3)
        self.pad.set_string("accel-profile", "flat")
        self.assertTrue(self.h.reset(self.pad, ("speed", "accel-profile"), "Reset"))
        self.assertTrue(self.h.undo()[0])
        self.assertAlmostEqual(self.pad.get_double("speed"), .3)
        self.assertEqual(self.pad.get_string("accel-profile"), "flat")
