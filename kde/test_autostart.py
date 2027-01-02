import unittest
from autostart import ensure
from profile_backend import Profiles,RAMP_EFFECT
class Fake:
    effect=RAMP_EFFECT
    def __init__(self):self.ready=True;self.active=False;self.enabled='true';self.plugin='true';self.loads=0
    def compatible(self):return self.ready,'Test'
    def read(self,g,k):return self.enabled if k=='Enabled' else self.plugin
    def loaded(self):return self.active
    def reconfigure(self):pass
    def load(self):self.loads+=1;self.active=True
class Tests(unittest.TestCase):
    def setUp(self):self.s=Fake();self.p=Profiles(self.s)
    def test_on(self):self.assertEqual(ensure(self.p),'aktiviert');self.assertEqual(self.s.loads,1)
    def test_already(self):self.s.active=True;self.assertEqual(ensure(self.p),'bereits aktiv');self.assertEqual(self.s.loads,0)
    def test_off(self):self.s.enabled='false';self.assertIn('ausgeschaltet',ensure(self.p));self.assertEqual(self.s.loads,0)
    def test_plugin_off(self):self.s.plugin='false';self.assertIn('ausgeschaltet',ensure(self.p));self.assertEqual(self.s.loads,0)
    def test_incompatible(self):self.s.ready=False;self.assertIn('nicht verfügbar',ensure(self.p));self.assertEqual(self.s.loads,0)
if __name__=='__main__':unittest.main()
