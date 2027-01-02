import unittest
from profile_backend import Profiles,ProfileError,WindowId,parse_window,validate_factor,CURVE_EFFECT,EFFECT,RAMP_EFFECT
class Fake:
    def __init__(self):
        self.data={};self.active=False;self.ok=True;self.fail=False;self.writes=[]
    def compatible(self):return self.ok,'Testmodul'
    def loaded(self):return self.active
    def read(self,g,k):return self.data.get((g,k))
    def write(self,g,k,v):
        self.writes.append((g,k,v))
        if v is None:self.data.pop((g,k),None)
        else:self.data[g,k]=v
    def reconfigure(self):pass
    def load(self):
        if self.fail:raise ProfileError('Laden fehlgeschlagen')
        self.active=True
    def unload(self):self.active=False
    def pick(self):return WindowId('org.qt-project.qml6','org.qt-project.qml6')
class Tests(unittest.TestCase):
    def setUp(self):self.s=Fake();self.p=Profiles(self.s);self.w=self.s.pick()
    def test_read_only(self):
        self.assertEqual(self.p.status(),(True,'Testmodul',False));self.assertIsNone(self.p.read(self.w));self.assertEqual(self.s.writes,[])
    def test_apply(self):
        self.p.apply(self.w,.7,True);self.assertTrue(self.s.active);self.assertEqual(self.p.read(self.w).factor,.7)
    def test_disable_keeps_profile(self):
        self.p.apply(self.w,.7,True);self.p.set_enabled(False);self.assertFalse(self.s.active);self.assertEqual(self.p.read(self.w).factor,.7)
    def test_other_manual_profile_preserved(self):
        other=WindowId('firefox','firefox');self.p.apply(other,1.,False);self.p.apply(self.w,.7,True);self.assertEqual(self.p.read(other).factor,1.)
    def test_mismatch_refused(self):
        self.s.ok=False
        with self.assertRaises(ProfileError):self.p.apply(self.w,.7,True)
        self.assertEqual(self.s.writes,[])
    def test_rollback(self):
        self.p.apply(self.w,.8,False);data=self.s.data.copy();self.s.fail=True
        with self.assertRaises(ProfileError):self.p.apply(self.w,.7,True)
        self.assertEqual(data,self.s.data);self.assertFalse(self.s.active)
    def test_invalid_factors(self):
        for v in [True,0,9,float('nan')]:
            with self.assertRaises(ProfileError):validate_factor(v)
    def test_safe_window(self):
        self.assertEqual(parse_window('caption: private ignored\ntype: 0\ndesktopFile: org.qt-project.qml6\nresourceClass: org.qt-project.qml6'),self.w)
        for t in ['type: 2\ndesktopFile: a\nresourceClass: a','type: 0\ndesktopFile: ../evil\nresourceClass: a','type: 0\ndesktopFile: a\ndesktopFile: b\nresourceClass: a']:
            with self.assertRaises(ProfileError):parse_window(t)
    def test_dynamic_profile(self):
        self.s.effect=CURVE_EFFECT
        self.p.apply(self.w,.31,True,dynamic=True,fast=1.)
        r=self.p.read(self.w);self.assertTrue(r.dynamic);self.assertEqual(r.fast_factor,1.)
        self.assertEqual(self.s.read(self.p.PLUGINS,EFFECT+'Enabled'),'false');self.assertEqual(self.s.read(self.p.PLUGINS,CURVE_EFFECT+'Enabled'),'true')
    def test_curve_unavailable(self):
        with self.assertRaises(ProfileError):self.p.apply(self.w,.31,True,dynamic=True,fast=1.)
        self.assertEqual(self.s.writes,[])
    def test_curve_wrong_order(self):
        self.s.effect=CURVE_EFFECT
        with self.assertRaises(ProfileError):self.p.apply(self.w,.7,True,dynamic=True,fast=.4)
        self.assertEqual(self.s.writes,[])
    def test_ramp_profile(self):
        self.s.effect=RAMP_EFFECT;self.p.apply(self.w,.31,True,dynamic=True,fast=1.,ramp_ms=1500.)
        self.assertEqual(self.p.read(self.w).ramp_ms,1500.);self.assertEqual(self.s.read(self.p.PLUGINS,RAMP_EFFECT+'Enabled'),'true');self.assertEqual(self.s.read(self.p.PLUGINS,CURVE_EFFECT+'Enabled'),'false')
    def test_invalid_ramp(self):
        self.s.effect=RAMP_EFFECT
        with self.assertRaises(ProfileError):self.p.apply(self.w,.31,True,dynamic=True,fast=1.,ramp_ms=6001.)
        self.assertEqual(self.s.writes,[])
    def test_class_collision(self):
        self.p.apply(self.w,.7,False)
        with self.assertRaises(ProfileError):self.p.apply(WindowId(self.w.desktop,'other'),1.,True)
        self.assertEqual(self.p.read(self.w).factor,.7)
if __name__=='__main__':unittest.main()
