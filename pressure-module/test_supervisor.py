import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import supervisor as s
class TestSupervisor(unittest.TestCase):
    def test_strict_commands(self):
        for text,expected in [('ON',('ON',None)),('OFF',('OFF',None)),('STATUS',('STATUS',None)),('SET 112',('SET',112)),('SOUND',('SOUND',None)),('SOUND 0',('SOUND',0))]:
            self.assertEqual(s.parse(text),expected)
        for text in ['STOP','SET 137','SET 0','ON 1000','ENABLE;id','RUN /bin/sh','SET ９６','SET 94 extra','SOUND 3','SOUND -1','SOUND 2;id']:
            with self.assertRaises(ValueError):s.parse(text)
    def test_state_atomic_and_private(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'prefs.json'
            self.assertEqual(s.load_config(path),{'enabled':False,'threshold':94,'sound':2})
            s.save_config(path,{'enabled':True,'threshold':112,'sound':2})
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            if os.getuid()==0:
                self.assertEqual(s.load_config(path),{'enabled':True,'threshold':112,'sound':2})
            s.save_config(path,{'enabled':False,'threshold':64})
            self.assertEqual(path.read_text(),'{"enabled": false, "threshold": 64}')
            path.unlink()
            path.symlink_to('/dev/null')
            with self.assertRaises(RuntimeError):s.load_config(path)
    def test_driver_bounded(self):
        self.assertTrue(s.d.valid_threshold(112))
        self.assertFalse(s.d.valid_threshold(137))
if __name__=="__main__":unittest.main()
