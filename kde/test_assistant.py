import unittest,tempfile
from pathlib import Path
from profile_backend import WindowId
from profile_assistant import App,Baseline,inventory,existing_profiles,list_factor,proposal
class Tests(unittest.TestCase):
 def test_geometry(self):
  self.assertEqual(list_factor(28),.48);self.assertEqual(list_factor(16),.83);self.assertEqual(list_factor(64),.25)
  self.assertIsNone(list_factor(0));self.assertIsNone(list_factor(float('nan')))
 def test_manual_protection(self):
  w=WindowId('org.kde.dolphin','org.kde.dolphin');self.assertIsNone(proposal(w,existing={w.desktop},toolkit='Qt'))
 def test_unknown_untouched(self):
  self.assertIsNone(proposal(WindowId('org.kde.kate','org.kde.kate'),toolkit='Qt',row_height=28))
  self.assertIsNone(proposal(WindowId('firefox','firefox'),toolkit='Qt',row_height=28,standard_list_confirmed=True))
 def test_confirmed(self):
  self.assertEqual(proposal(WindowId('org.kde.dolphin','org.kde.dolphin'),toolkit='Qt').factor,.31)
  self.assertEqual(proposal(WindowId('org.test.sample','org.test.sample'),toolkit='Qt',row_height=28,standard_list_confirmed=True).factor,.48)
 def test_profile_sections(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'kwinrc';p.write_text('[TrackyScroll][org.kde.dolphin]\nResourceClass=x\n[Other][org.test]\nfoo=bar\n')
   self.assertEqual(existing_profiles(p),{'org.kde.dolphin'})
 def test_inventory(self):
  with tempfile.TemporaryDirectory() as d:
   a=Path(d)/'a';b=Path(d)/'b';a.mkdir();b.mkdir()
   (a/'x.desktop').write_text('[Desktop Entry]\nType=Application\nName=Hidden\nHidden=true\n')
   (b/'x.desktop').write_text('[Desktop Entry]\nType=Application\nName=Duplicate\nCategories=Qt;\n')
   (b/'y.desktop').write_text('[Desktop Entry]\nType=Application\nName=Test\nCategories=Qt;\n')
   self.assertEqual(inventory((a,b)),(App('y','Test','Qt/KDE'),))
 def test_baseline(self):
  with tempfile.TemporaryDirectory() as d:
   b=Baseline(Path(d)/'known.json');a=App('a','A','Qt');c=App('b','B','GTK')
   self.assertEqual(b.new([a]),(a,));b.mark([a]);self.assertEqual(b.new([a,c]),(c,));b.mark([c]);self.assertEqual(b.known(),{'a','b'})
if __name__=='__main__':unittest.main()
