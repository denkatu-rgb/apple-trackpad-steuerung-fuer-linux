import os, socket, tempfile, unittest, threading
from pathlib import Path
import driver
class Test(unittest.TestCase):
    def test_commands(self):
        self.assertEqual(driver.command("SET 96"),("SET",96))
        self.assertEqual(driver.command("STATUS"),("STATUS",None))
        self.assertEqual(driver.command("STOP"),("STOP",None))
        for bad in ["SET 47","SET 137","SET -1","SET 96;id","RUN something","SET 123456789","SET ９６","STATUS extra"]:
            with self.assertRaises(ValueError):driver.command(bad)
    def test_socket(self):
        with tempfile.TemporaryDirectory() as d:
            ctl=driver.LocalControl(os.getuid(),Path(d)/"root")
            ctl.open()
            try:
                c=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);c.connect(str(ctl.path))
                c.sendall(b"SET 96")
                ctl.accept(lambda a,n:f"{a} {n}")
                self.assertEqual(c.recv(64),b"SET 96")
                c.close()
                self.assertEqual(ctl.path.stat().st_mode & 0o777,0o600)
            finally:ctl.close()
            self.assertFalse(ctl.path.exists())
    def test_drag_release_hysteresis(self):
        e=driver.e
        for threshold in (48,64,96,128,136):
            emitted=[];pulses=[]
            p=driver.p.ProxyState(lambda *v:emitted.append(v),pulses.append,threshold)
            for code,value in ((e.ABS_MT_SLOT,0),(e.ABS_MT_TRACKING_ID,42),(e.ABS_MT_PRESSURE,threshold)):
                p.step(e.EV_ABS,code,value,1)
            p.step(e.EV_SYN,e.SYN_REPORT,0,1)
            self.assertTrue(p.held)
            for force in (75,45,43,39,33):
                p.step(e.EV_ABS,e.ABS_MT_PRESSURE,force,2)
                p.step(e.EV_ABS,e.ABS_MT_POSITION_X,150,2)
                p.step(e.EV_SYN,e.SYN_REPORT,0,2)
                self.assertTrue(p.held)
            self.assertEqual(pulses,[driver.h.DOWN])
            p.step(e.EV_ABS,e.ABS_MT_PRESSURE,p.release,3);p.step(e.EV_SYN,e.SYN_REPORT,0,3)
            self.assertFalse(p.held)
            self.assertEqual(pulses,[driver.h.DOWN,driver.h.UP])
            self.assertEqual(sum(event==(e.EV_KEY,e.BTN_LEFT,1) for event in emitted),1)
            self.assertEqual(sum(event==(e.EV_KEY,e.BTN_LEFT,0) for event in emitted),1)
        self.assertEqual(driver.p.release_threshold(48),24)
        self.assertEqual(driver.p.release_threshold(96),32)
    def test_intentional_drag_pressure_guard(self):
        e=driver.e;emitted=[];pulses=[]
        p=driver.p.ProxyState(lambda *v:emitted.append(v),pulses.append,96)
        def frame(items,now):
            emitted.clear()
            for code,value in items:p.step(e.EV_ABS,code,value,now)
            p.step(e.EV_SYN,e.SYN_REPORT,0,now)
        frame([(e.ABS_MT_SLOT,0),(e.ABS_MT_TRACKING_ID,42),(e.ABS_MT_TOUCH_MAJOR,200),(e.ABS_MT_PRESSURE,100),(e.ABS_PRESSURE,100)],1)
        self.assertTrue(p.held);self.assertEqual(p.guard,(0,42))
        frame([(e.ABS_MT_PRESSURE,230),(e.ABS_PRESSURE,230),(e.ABS_MT_POSITION_X,240)],2)
        self.assertIn((e.EV_ABS,e.ABS_MT_PRESSURE,180),emitted)
        self.assertIn((e.EV_ABS,e.ABS_PRESSURE,180),emitted)
        self.assertIn((e.EV_ABS,e.ABS_MT_POSITION_X,240),emitted)
        self.assertEqual(p.pressures[0],230);self.assertEqual(pulses,[driver.h.DOWN])
        # New finger revokes guard and restores formerly capped value even
        # if the first finger has not emitted a new pressure sample.
        frame([(e.ABS_MT_SLOT,1),(e.ABS_MT_TRACKING_ID,43),(e.ABS_MT_TOUCH_MAJOR,220),(e.ABS_MT_PRESSURE,50)],3)
        self.assertIsNone(p.guard)
        self.assertIn((e.EV_ABS,e.ABS_MT_PRESSURE,230),emitted)
        frame([(e.ABS_MT_PRESSURE,220)],4)
        self.assertIn((e.EV_ABS,e.ABS_MT_PRESSURE,220),emitted)
        # Separate ordinary contact with palm-sized area: no pressure limiting.
        q=driver.p.ProxyState(lambda *v:emitted.append(v),pulses.append,96)
        emitted.clear()
        for code,value in [(e.ABS_MT_SLOT,0),(e.ABS_MT_TRACKING_ID,2),(e.ABS_MT_TOUCH_MAJOR,950),(e.ABS_MT_PRESSURE,230)]:
            q.step(e.EV_ABS,code,value,5)
        q.step(e.EV_SYN,e.SYN_REPORT,0,5)
        self.assertIsNone(q.guard)
        self.assertIn((e.EV_ABS,e.ABS_MT_PRESSURE,230),emitted)
    def test_pressure_guard_only_during_held_click(self):
        e=driver.e;emitted=[];pulses=[]
        p=driver.p.ProxyState(lambda *v:emitted.append(v),pulses.append,96)
        for code,value in [(e.ABS_MT_SLOT,0),(e.ABS_MT_TRACKING_ID,5),(e.ABS_MT_TOUCH_MAJOR,200),(e.ABS_MT_PRESSURE,45)]:
            p.step(e.EV_ABS,code,value,1)
        p.step(e.EV_SYN,e.SYN_REPORT,0,1)
        self.assertFalse(p.held)
        p.step(e.EV_ABS,e.ABS_MT_PRESSURE,100,2);p.step(e.EV_SYN,e.SYN_REPORT,0,2)
        p.step(e.EV_ABS,e.ABS_MT_PRESSURE,240,3);p.step(e.EV_SYN,e.SYN_REPORT,0,3)
        p.step(e.EV_ABS,e.ABS_MT_PRESSURE,18,4);p.step(e.EV_SYN,e.SYN_REPORT,0,4)
        self.assertFalse(p.held);self.assertIsNone(p.guard);self.assertIsNone(p.capped)
        self.assertIn((e.EV_ABS,e.ABS_MT_PRESSURE,18),emitted)
        self.assertEqual(pulses,[driver.h.DOWN,driver.h.UP])
    def test_sound(self):
        for pkt in [driver.h.DOWN,driver.h.UP]:
            self.assertIsNone(driver.sound_packet(pkt,0))
            self.assertEqual(driver.sound_packet(pkt,2),pkt)
        quiet=driver.sound_packet(driver.h.DOWN,1)
        self.assertEqual(quiet[5],2)
        self.assertEqual(quiet[:5]+quiet[6:],driver.h.DOWN[:5]+driver.h.DOWN[6:])
        self.assertEqual(driver.sound_packet(driver.h.UP,1),driver.h.UP)
        self.assertEqual(driver.command("SOUND 0"),("SOUND",0))
        with self.assertRaises(ValueError):driver.command("SOUND 3")
        # No haptic pulse means no loss of normal button events.
        recorded=[];wire=[]
        p=driver.p.ProxyState(lambda *v:recorded.append(v),lambda packet:wire.append(driver.sound_packet(packet,0)),80)
        e=driver.e
        for code,value in ((e.ABS_MT_SLOT,0),(e.ABS_MT_TRACKING_ID,42),(e.ABS_MT_PRESSURE,80)):
            p.step(e.EV_ABS,code,value,1)
        p.step(e.EV_SYN,e.SYN_REPORT,0,1)
        p.step(e.EV_ABS,e.ABS_MT_PRESSURE,0,2);p.step(e.EV_SYN,e.SYN_REPORT,0,2)
        self.assertIn((e.EV_KEY,e.BTN_LEFT,1),recorded)
        self.assertIn((e.EV_KEY,e.BTN_LEFT,0),recorded)
        self.assertEqual(wire,[None,None])
    def test_proxy(self):
        driver.p.selftest()
if __name__=="__main__":unittest.main()
