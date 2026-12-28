# SPDX-License-Identifier: GPL-2.0-or-later
import tempfile
from pathlib import Path
import unittest
from firefox_scroll import profiles, read_managed, write_scroll

class FirefoxScrollTests(unittest.TestCase):
    def test_profile_and_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            root = home / ".mozilla/firefox"
            profile = root / "example.default"
            profile.mkdir(parents=True)
            (root / "profiles.ini").write_text(
                "[Profile0]\nName=Test\nIsRelative=1\nPath=example.default\n")
            self.assertEqual(profiles(home), [("Test", profile)])
            original = 'user_pref("example.setting", true);\n'
            (profile / "user.js").write_text(original)
            backup = write_scroll(profile, 75, 120)
            self.assertEqual(backup.read_text(), original)
            self.assertEqual(read_managed(profile), (75, 120))
            write_scroll(profile, 150, 100)
            result = (profile / "user.js").read_text()
            self.assertTrue(result.startswith(original))
            self.assertEqual(result.count("BEGIN Apple Trackpad"), 1)
            self.assertEqual(read_managed(profile), (150, 100))

    def test_invalid_values_and_broken_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp)
            with self.assertRaises(ValueError):
                write_scroll(profile, 0, 100)
            (profile / "user.js").write_text("# BEGIN Apple Trackpad Steuerung Scroll\n")
            with self.assertRaises(ValueError):
                write_scroll(profile, 100, 100)

if __name__ == "__main__":
    unittest.main()
