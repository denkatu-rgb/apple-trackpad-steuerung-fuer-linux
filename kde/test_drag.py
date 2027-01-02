import unittest
from test_backend import Bus
from test_profiles import Fake
from kwin_backend import Backend
from drag_backend import Drag,ROOT,PLUGINS,KEY,ensure_drag
class Test(unittest.TestCase):
 def setUp(self):
  self.bus=Bus(); self.b=Backend(self.bus); self.s=Fake()
  self.d=Drag(self.s,self.b)
  for n in ('event18','event19'):
   self.bus.data[n]['tapAndDrag']=True;self.bus.data[n]['tapToClick']=True
 def test_on_off(self):
  before=self.b.snapshot().values
  self.d.set_enabled(True)
  self.assertTrue(self.s.active); self.assertEqual(self.s.read(PLUGINS,KEY),'true')
  self.assertTrue(all(not v['tapAndDrag'] and v['tapToClick'] for v in self.b.snapshot().values.values()))
  self.d.set_enabled(False);self.assertFalse(self.s.active);self.assertEqual(self.b.snapshot().values,before)
 def test_rollback(self):
  self.s.fail=True;before=self.b.snapshot().values
  with self.assertRaises(Exception):self.d.set_enabled(True)
  self.assertEqual(self.s.data,{});self.assertEqual(self.b.snapshot().values,before)
 def test_no_overwrite(self):
  self.s.data[(ROOT,'Device')]='other';self.s.data[(ROOT,'PriorTapDrag')]='true'
  with self.assertRaises(Exception):self.d.set_enabled(True)
  self.assertFalse(self.s.active)
 def test_autostart(self):
  self.assertEqual(ensure_drag(self.d),'ausgeschaltet')
  self.d.set_enabled(True);self.s.active=False
  self.assertEqual(ensure_drag(self.d),'aktiv')
 def test_already_disabled(self):
  for n in ('event18','event19'):self.bus.data[n]['tapAndDrag']=False
  self.d.set_enabled(True); self.d.set_enabled(False)
  self.assertTrue(all(not v['tapAndDrag'] for v in self.b.snapshot().values.values()))

 def test_fixed_preserves_both_tap_modes(self):
  self.s.fixed=lambda:True
  before=self.b.snapshot().values
  self.d.set_enabled(True)
  self.assertTrue(self.s.active)
  self.assertEqual(self.b.snapshot().values,before)
  self.d.set_enabled(False)
  self.assertFalse(self.s.active)
  self.assertEqual(self.b.snapshot().values,before)
