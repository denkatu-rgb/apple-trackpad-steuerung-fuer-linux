import unittest
from scroll_preferences import app_id, validate_profiles

class Profiles(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(app_id("org.GNOME.Nautilus.desktop"), "org.gnome.nautilus")
    def test_values(self):
        self.assertEqual(validate_profiles({"Firefox":[0.5, 2]}), {"firefox":(0.5,2.0)})
    def test_invalid(self):
        for value in [None, [], {"x":[0,1]}, {"x":[True,1]}, {"x":[float("nan"),1]}, {"x":[1]}, {"x y":[1,1]}, {"X":[1,1],"x":[2,2]}]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_profiles(value)
if __name__ == "__main__":
    unittest.main()
