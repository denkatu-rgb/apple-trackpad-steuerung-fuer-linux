import unittest
from scroll_preferences import validate_coast_apps

class TestCoast(unittest.TestCase):
    def test_allowlist(self):
        self.assertEqual(validate_coast_apps(["brave-origin", "brave-origin"]), ["brave-origin"])
        self.assertEqual(validate_coast_apps([]), [])
        with self.assertRaises(ValueError): validate_coast_apps(["firefox"])
        with self.assertRaises(ValueError): validate_coast_apps("brave-origin")
