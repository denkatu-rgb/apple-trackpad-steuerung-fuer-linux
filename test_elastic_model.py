# SPDX-License-Identifier: GPL-2.0-or-later
import unittest
from elastic_scroll import residual, displayed, rebound
class SpringModel(unittest.TestCase):
    def test_middle_unchanged(self):
        self.assertEqual(residual(0,40,60,0,100,20),0)
    def test_bottom_and_reversal(self):
        self.assertEqual(residual(0,90,100,0,100,25),15)
        self.assertEqual(residual(15,100,100,0,100,-10),5)
        self.assertEqual(residual(5,100,80,0,100,-25),0)
    def test_top_and_cap(self):
        self.assertEqual(residual(0,8,0,0,100,-20),-12)
        self.assertEqual(residual(-12,0,0,0,100,-500),-100)
        self.assertEqual(residual(-100,0,0,0,100,500),0)
    def test_non_scrollable_or_invalid(self):
        self.assertEqual(residual(20,0,0,0,0,50),0)
        self.assertEqual(residual(20,0,0,0,100,float("nan")),0)
    def test_display_matches_private_model(self):
        self.assertTrue(0<displayed(-100,90)<90)
        self.assertTrue(-90<displayed(100,90)<0)
        self.assertAlmostEqual(displayed(40,90),-displayed(-40,90))
    def test_mac_like_return(self):
        self.assertEqual(rebound(90,0,.08),90)
        self.assertAlmostEqual(rebound(90,.32,.08)/90,.091578,places=5)
        self.assertLess(rebound(90,.63,.08),.5)
