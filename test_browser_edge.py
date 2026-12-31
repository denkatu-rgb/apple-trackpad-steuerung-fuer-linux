import unittest
from unittest.mock import patch
from browser_edge import launch_brave, FLAGS
class EdgeTest(unittest.TestCase):
    @patch('browser_edge.find_brave',return_value='/usr/bin/brave-origin')
    @patch('browser_edge.brave_running',return_value=False)
    @patch('browser_edge.subprocess.Popen')
    @patch.dict('os.environ',{'XDG_SESSION_TYPE':'wayland'})
    def test_launch(self,popen,running,find):
        launch_brave('/usr/bin/brave-origin'); self.assertEqual(popen.call_args.args[0],['/usr/bin/brave-origin',*FLAGS])
    @patch('browser_edge.find_brave',return_value='/usr/bin/brave-origin')
    @patch('browser_edge.brave_running',return_value=True)
    @patch.dict('os.environ',{'XDG_SESSION_TYPE':'wayland'})
    def test_existing_process(self,running,find):
        with self.assertRaises(ValueError): launch_brave('/usr/bin/brave-origin')
    @patch('browser_edge.find_brave',return_value='com.brave.Browser')
    @patch('browser_edge.brave_running',return_value=False)
    @patch('browser_edge.subprocess.Popen')
    @patch.dict('os.environ',{'XDG_SESSION_TYPE':'wayland'})
    def test_flatpak_launch(self,popen,running,find):
        launch_brave('com.brave.Browser')
        self.assertEqual(popen.call_args.args[0],['flatpak','run','com.brave.Browser',*FLAGS])
    @patch('browser_edge.shutil.which',return_value=None)
    def test_not_installed(self,which):
        from browser_edge import find_brave
        self.assertIsNone(find_brave())
    @patch('browser_edge.flatpak_installed',return_value=True)
    @patch('browser_edge.shutil.which',return_value=None)
    def test_find_flatpak(self,which,installed):
        from browser_edge import find_brave
        self.assertEqual(find_brave(),'com.brave.Browser')
    @patch('browser_edge.flatpak_running',return_value=True)
    def test_flatpak_running_preserves_session(self,running):
        from browser_edge import brave_running
        self.assertTrue(brave_running())
