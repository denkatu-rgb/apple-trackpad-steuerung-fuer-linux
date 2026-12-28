import json, tempfile, unittest
from pathlib import Path
from settings_storage import settings_path, load_snapshot, save_snapshot

class StorageTests(unittest.TestCase):
    def test_roundtrip_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'Trackpad-Einstellungen.json'
            data={'format':'trackpad-steuerung','version':1,'vertical-factor':0.25}
            self.assertIsNone(save_snapshot(p,data)); self.assertEqual(load_snapshot(p),data)
            new={**data,'vertical-factor':0.5}; previous=save_snapshot(p,new)
            self.assertEqual(load_snapshot(p),new); self.assertEqual(load_snapshot(previous),data)
    def test_unrelated_file_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'unrelated.json';p.write_text('{"other":true}')
            before=p.read_bytes()
            with self.assertRaises(ValueError): save_snapshot(p,{'format':'trackpad-steuerung','version':1})
            self.assertEqual(p.read_bytes(),before)
    def test_symlink_and_invalid_path(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'a.json';p.write_text('other'); link=Path(folder)/'b.json';link.symlink_to(p)
            with self.assertRaises(ValueError): settings_path(str(link))
            with self.assertRaises(ValueError): save_snapshot(link,{'format':'trackpad-steuerung','version':1})
            self.assertEqual(p.read_text(),'other')
        with self.assertRaises(ValueError): settings_path('')

if __name__=='__main__': unittest.main()
