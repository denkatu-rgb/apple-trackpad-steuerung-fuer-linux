# SPDX-License-Identifier: GPL-2.0-or-later
import unittest
from copy import deepcopy
from kwin_backend import Backend, BackendError, FIELDS, validate

def device(group='pad', speed=.2):
    d=dict(vendor=0x5ac,product=0x265,touchpad=True,deviceGroupId=group,name='Magic Trackpad',supportsPointerAccelerationProfileFlat=True)
    for k,(t,_,__,cap) in FIELDS.items():
        d[cap]=True
        d[k]=False if t=='b' else (speed if k=='pointerAcceleration' else 2.)
    d['tapFingerCount']=3
    return d

class Bus:
    def __init__(self):
        self.data={'event18':device(speed=.2),'event19':device(speed=-.4),'event5':dict(vendor=1,product=2,touchpad=False)}
        self.writes=[];self.fail=None
    def devices(self):return tuple(self.data)
    def read(self,d):return deepcopy(self.data[d])
    def set(self,d,k,v):
        self.writes.append((d,k,v))
        if self.fail==(d,k):raise RuntimeError('simulated failure')
        self.data[d][k]=v

class Tests(unittest.TestCase):
    def setUp(self):self.bus=Bus();self.b=Backend(self.bus)
    def test_read_only(self):
        s=self.b.snapshot();self.assertEqual(len(s.members),2);self.assertEqual(self.bus.writes,[])
        self.assertEqual(s.values['event19']['pointerAcceleration'],-.4)
    def test_explicit_one_field(self):
        s=self.b.snapshot();out=self.b.apply(s,{'scrollFactor':1.5})
        self.assertEqual(len(self.bus.writes),2)
        self.assertEqual(out.values['event19']['pointerAcceleration'],-.4)
    def test_set_both_even_if_first_already_same(self):
        s=self.b.snapshot();out=self.b.apply(s,{'pointerAcceleration':.2})
        self.assertEqual(out.values['event19']['pointerAcceleration'],.2)
        self.assertEqual(self.bus.writes,[('event19','pointerAcceleration',.2)])
    def test_undo_distinct_values(self):
        s=self.b.snapshot();new=self.b.apply(s,{'pointerAcceleration':.7})
        out=self.b.apply_values(new,{d:{'pointerAcceleration':s.values[d]['pointerAcceleration']} for d in s.members})
        self.assertEqual(out.values,s.values)
    def test_external_change(self):
        s=self.b.snapshot();self.bus.data['event18']['scrollFactor']=3.
        with self.assertRaises(BackendError):self.b.apply(s,{'naturalScroll':True})
        self.assertEqual(self.bus.writes,[])
    def test_identity_change(self):
        s=self.b.snapshot();self.bus.data['event19']['deviceGroupId']='other'
        with self.assertRaises(BackendError):self.b.apply(s,{'scrollFactor':2.5})
        self.assertEqual(self.bus.writes,[])
    def test_refuse_multiple_groups(self):
        self.bus.data['event20']=device(group='second')
        with self.assertRaises(BackendError):self.b.snapshot()
    def test_unsupported(self):
        self.bus.data['event18']['supportsDisableWhileTyping']=False
        s=self.b.snapshot();self.assertNotIn('disableWhileTyping',s.supported)
        with self.assertRaises(BackendError):self.b.apply(s,{'disableWhileTyping':True})
        self.assertEqual(self.bus.writes,[])
    def test_rollback_first_device(self):
        s=self.b.snapshot();self.bus.fail=('event19','scrollFactor')
        with self.assertRaises(BackendError):self.b.apply(s,{'scrollFactor':1.8})
        self.assertEqual(self.b.snapshot().values,s.values)
    def test_invalid(self):
        for k,v in [('pointerAcceleration',2),('scrollFactor',0),('scrollFactor',float('nan')),('tapToClick',1),('enabled',False)]:
            with self.assertRaises(BackendError):validate(k,v)
    def test_no_write_when_unchanged(self):
        s=self.b.snapshot();self.b.apply(s,{'scrollFactor':2.})
        self.assertEqual(self.bus.writes,[])
    def test_mouse_untouched(self):
        s=self.b.snapshot();self.b.apply(s,{'tapToClick':True})
        self.assertNotIn('event5',[v[0] for v in self.bus.writes])
if __name__=='__main__':unittest.main()
