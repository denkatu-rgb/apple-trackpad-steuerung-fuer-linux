# SPDX-License-Identifier: GPL-2.0-or-later
import unittest
from personal_center import anchors,to_position,to_value
class PersonalCenterTests(unittest.TestCase):
    def test_exact_reference_and_endpoints(self):
        for lo,hi,ref in [(-1.,1.,.88785046728971961),(0.,1.,.891588785046729)]:
            self.assertAlmostEqual(to_value(50.,lo,hi,ref),ref,places=14)
            self.assertEqual(to_position(ref,lo,hi,ref),50.)
            self.assertAlmostEqual(to_value(0.,lo,hi,ref),lo)
            self.assertAlmostEqual(to_value(100.,lo,hi,ref),hi)
            self.assertAlmostEqual(to_value(25.,lo,hi,ref),ref-min(.1,(ref-lo)/2.))
            self.assertAlmostEqual(to_value(75.,lo,hi,ref),ref+min(.1,(hi-ref)/2.))
    def test_monotonic_and_inverse(self):
        for lo,hi,ref in [(-1.,1.,-.99),(-1.,1.,0.),(-1.,1.,.88785046728971961),(0.,1.,.01),(0.,1.,.891588785046729)]:
            values=[to_value(i/2.,lo,hi,ref) for i in range(201)]
            self.assertTrue(all(a<=b for a,b in zip(values,values[1:])))
            for i,value in enumerate(values):
                self.assertAlmostEqual(to_position(value,lo,hi,ref),i/2.,places=7)
    def test_exhausted_side(self):
        for lo,hi in [(-1.,1.),(0.,1.)]:
            self.assertEqual(to_value(0,lo,hi,lo),lo)
            self.assertEqual(to_value(25,lo,hi,lo),lo)
            self.assertEqual(to_position(lo,lo,hi,lo),50)
            self.assertEqual(to_value(100,lo,hi,lo),hi)
            self.assertEqual(to_value(75,lo,hi,hi),hi)
            self.assertEqual(to_position(hi,lo,hi,hi),50)
            self.assertEqual(to_value(0,lo,hi,hi),lo)
    def test_disabled_mapping(self):
        self.assertAlmostEqual(to_value(75,-1.,1.,.88785046728971961,False),.5)
        self.assertEqual(to_position(.5,-1.,1.,.88785046728971961,False),75)
        self.assertAlmostEqual(to_value(60,0.,1.,.891588785046729,False),.6)
    def test_nonfinite_guard(self):
        with self.assertRaises(ValueError):to_value(float("nan"),-1.,1.,0.)
        with self.assertRaises(ValueError):to_position(.5,-1.,1.,float("inf"))
