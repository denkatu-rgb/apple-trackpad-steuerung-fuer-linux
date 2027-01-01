import unittest
from unittest.mock import patch
import driver
h=driver.h
class TestTransport(unittest.TestCase):
    def test_select_one(self):
        with patch.object(h,"discover",return_value=("/dev/hidraw1","/dev/input/event1")),patch.object(h,"discover_bluetooth",side_effect=h.NoDevice):
            self.assertEqual(h.discover_supported(),("/dev/hidraw1","/dev/input/event1","usb"))
        with patch.object(h,"discover",side_effect=h.NoDevice),patch.object(h,"discover_bluetooth",return_value=("/dev/hidraw2","/dev/input/event2")):
            self.assertEqual(h.discover_supported(),("/dev/hidraw2","/dev/input/event2","bluetooth"))
    def test_ambiguity_fails_closed(self):
        for usb,bt in ((("/dev/hidraw1","/dev/input/event1"),("/dev/hidraw2","/dev/input/event2")),(h.AmbiguousDevice(),("/dev/hidraw2","/dev/input/event2"))):
            with patch.object(h,"discover",side_effect=usb if isinstance(usb,Exception) else None,return_value=usb),patch.object(h,"discover_bluetooth",return_value=bt):
                with self.assertRaises(h.AmbiguousDevice):h.discover_supported()
        with patch.object(h,"discover",side_effect=h.NoDevice),patch.object(h,"discover_bluetooth",side_effect=h.NoDevice):
            with self.assertRaises(h.NoDevice):h.discover_supported()
    def test_bluetooth_fixed_packets(self):
        with patch.object(h,"feature") as f:
            for payload in (h.BT_ON,h.BT_OFF,b'\xf2'+h.DOWN,b'\xf2'+h.UP,b'\xf2'+driver.sound_packet(h.DOWN,1)):
                h.bt_feature(9,payload);f.assert_called_with(9,payload)
            with self.assertRaises(ValueError):h.bt_feature(9,b'\xf2\x53\x99')
    def test_deferred_retry_only_pretransition(self):
        import supervisor
        self.assertEqual([supervisor.deferred_retry_delay(75,n) for n in range(1,7)],[2.,4.,8.,15.,15.,15.])
        for failure in (0,1,2,-15,-9,127):
            self.assertIsNone(supervisor.deferred_retry_delay(failure,1))
    def test_neutral_contact_wait(self):
        clock=[0.]
        class Device:
            def active_keys(self):return [1] if clock[0]<.5 else []
        def sleep(delay):clock[0]+=delay
        driver.wait_neutral(Device(),timeout=2.,clock=lambda:clock[0],sleep=sleep)
        self.assertGreaterEqual(clock[0],.85)
        clock[0]=0.
        class Busy:
            def active_keys(self):return [1]
        with self.assertRaises(driver.StartDeferred):driver.wait_neutral(Busy(),timeout=1,clock=lambda:clock[0],sleep=sleep)
    def test_transport_status_readonly(self):
        import supervisor
        self.assertEqual(supervisor.parse("TRANSPORT"),("TRANSPORT",None))
        with self.assertRaises(ValueError):supervisor.parse("TRANSPORT USB")
if __name__=="__main__":unittest.main()
