from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from firefox_scroll import read_native, write_scroll, NATIVE_PREFS, profiles

class TestNativePrefs(unittest.TestCase):
    def test_roundtrip(self):
        with TemporaryDirectory() as d:
            p=Path(d); self.assertEqual(read_native(p),(True,True))
            (p/'prefs.js').write_text('user_pref("apz.overscroll.enabled", false);\n')
            (p/'user.js').write_text('user_pref("unrelated.pref", 42);\n')
            self.assertEqual(read_native(p),(True,False))
            old=write_scroll(p,100,100,kinetic=False,overscroll=True)
            self.assertEqual(read_native(p),(False,True))
            self.assertIn('unrelated.pref',(p/'user.js').read_text()); self.assertIn('unrelated.pref',old.read_text())
            with self.assertRaises(ValueError): write_scroll(p,100,100,kinetic=1)

    def test_new_flatpak_profile(self):
        with TemporaryDirectory() as d:
            home=Path(d); root=home/'.var/app/org.mozilla.firefox/config/mozilla/firefox'; (root/'profile.test').mkdir(parents=True)
            (root/'profiles.ini').write_text('[Profile0]\nName=default\nIsRelative=1\nPath=profile.test\n')
            self.assertEqual(profiles(home), [('default',(root/'profile.test').resolve())])
