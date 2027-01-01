#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Isolated Lightning MT2 haptic feasibility test: no normal click injection.
Protocol evidence: nexustar/linux-hid-magicmouse (GPL-2.0), host click interface 2
and fixed medium press/release reports. Cross-checked with linux-trackpad-driver
MIT/Apache-2.0 at 21e3c95. No driver relocation or firmware update.
"""
import os, fcntl, struct, select, time, signal
from pathlib import Path
import evdev
from evdev import ecodes as e
VENDOR=0x05ac; MODEL=0x0265; USB=3
# Fixed historically documented medium feedback, NOT increased vibration.
DOWN=bytes.fromhex("53 01 17 78 02 06 24 30 06 01 06 18 48 12")
UP=bytes.fromhex("53 01 14 78 02 00 24 30 06 01 00 18 48 12")
ON=bytes([0x21,1]); OFF=bytes([0x21,0])
PRESS=80; RELEASE=40; MAX_PRESSES=3

def ioctl_code(direction, number, length):
    return direction<<30 | length<<16 | ord("H")<<8 | number

def feature(fd,payload):
    # HIDIOCSFEATURE(length); strict status, never treat NAK as success.
    n=fcntl.ioctl(fd,ioctl_code(3,0x06,len(payload)),bytearray(payload),True)
    if n!=len(payload): raise OSError("Unvollständige Feature-Antwort")

def hid_identity(fd):
    b=bytearray(8); fcntl.ioctl(fd,ioctl_code(2,0x03,8),b,True)
    return struct.unpack("IHH",b)

def report53_is_output(desc):
    report=0;i=0
    while i<len(desc):
        b=desc[i];i+=1
        if b==0xfe:
            if i+2>len(desc):return False
            n=desc[i];i+=2+n;continue
        n=(0,1,2,4)[b&3]
        if i+n>len(desc):return False
        value=int.from_bytes(desc[i:i+n],"little");i+=n
        if b&0xfc==0x84: report=value
        if b&0xfc==0x90 and report==0x53:return True
    return False

class NoDevice(RuntimeError):pass
class AmbiguousDevice(RuntimeError):pass

def discover():
    # Match the exact USB model and exact physical actuator interface.
    candidates=[]
    for p in Path('/sys/class/hidraw').glob('hidraw*'):
        try:
            dev=(p/'device').resolve()
            if "HID_ID=0003:000005AC:00000265" not in (dev/'uevent').read_text(): continue
            if (dev.parent/'bInterfaceNumber').read_text().strip()!="02":continue
            if not report53_is_output((dev/'report_descriptor').read_bytes()):continue
            candidates.append((p.name,dev.parent.parent))
        except OSError: continue
    if not candidates:raise NoDevice("Kein passender USB-Aktuator erkannt.")
    if len(candidates)!=1:raise AmbiguousDevice("Mehrere passende USB-Aktuatoren.")
    raw,parent=candidates[0]
    ev=[]
    for p in Path('/sys/class/input').glob('event*'):
        try:
            dev=(p/'device').resolve()
            if parent not in dev.parents:continue
            if (dev/'id/vendor').read_text().strip()!="05ac" or (dev/'id/product').read_text().strip()!="0265":continue
            # The measured active stream was the USB multitouch interface 01.
            if not any((a/'bInterfaceNumber').is_file() and (a/'bInterfaceNumber').read_text().strip()=="01" for a in dev.parents if parent in a.parents):continue
            ev.append(p.name)
        except OSError: continue
    if len(ev)!=1: raise AmbiguousDevice("Nicht genau ein passender USB-Druckdatenstrom erkannt.")
    return '/dev/hidraw'+raw.removeprefix('hidraw'),'/dev/input/'+ev[0]

class Pilot:
    def __init__(self,emit):
        self.emit=emit; self.held=False;self.count=0
    def step(self,pressure,contacts):
        if self.held and (pressure<=RELEASE or contacts!=1):
            self.held=False; self.emit(UP); return "release"
        if not self.held and contacts==1 and pressure>=PRESS and self.count<MAX_PRESSES:
            self.held=True;self.count+=1;self.emit(DOWN);return "press"
        return None
    def close(self):
        if self.held:
            self.held=False;self.emit(UP)

def selftest():
    sent=[];p=Pilot(sent.append)
    for x in (0,30,63,64,79,80,85,79,41,40,0): p.step(x,1)
    assert sent==[DOWN,UP]
    for _ in range(5):p.step(90,1);p.step(0,0)
    assert p.count==MAX_PRESSES and sent==[DOWN,UP]*MAX_PRESSES
    assert len(DOWN)==len(UP)==14 and DOWN[0]==UP[0]==0x53
    assert ioctl_code(3,6,2)==0xc0024806
    assert report53_is_output(bytes([0x85,0x53,0x91,0x02]))
    assert not report53_is_output(bytes([0x85,0x53,0xb1,0x02]))
    print("Simulation: 80/40, höchstens drei Klicks, feste Haptik und Report-Prüfung bestanden.")

def main():
    selftest()
    raw,ev=discover()
    print("Exakt ein Lightning-Trackpad erkannt.")
    print("Für höchstens 25 Sekunden wird der erste physische Klick vom Test gesteuert.")
    print("Normale Klickauslösung ist in dieser Zeit deaktiviert, es wird nur Haptik getestet.")
    print("Falls Wiederherstellung fehlschlägt: Trackpad ausschalten, USB abziehen, einschalten und wieder anstecken.")
    print("Logitech-Maus bleibt frei nutzbar. Keine Treiberinstallation. Fester normaler Haptik-Impuls.")
    if input("Fortfahren? JA eingeben: ").strip()!="JA":return
    dev=evdev.InputDevice(ev); fd=None; pilot=None; attempted=False; restored=False
    def stop(*_):raise KeyboardInterrupt
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,stop)
    try:
        if (dev.info.bustype,dev.info.vendor,dev.info.product)!=(USB,VENDOR,MODEL):raise RuntimeError("Druckgerät geändert.")
        fd=os.open(raw,os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW)
        if hid_identity(fd)!=(USB,VENDOR,MODEL):raise RuntimeError("Aktuator-ID geändert.")
        print("Finger bitte wegnehmen. Test beginnt in 2 Sekunden.",flush=True)
        time.sleep(2)
        attempted=True
        feature(fd,ON)
        print("Host-Klickmodus aktiv. Langsam bis zum ersten fühlbaren Klick drücken und loslassen (dreimal).",flush=True)
        # Send only verified fixed waveform to the output-report interface.
        def emit(packet):
            if os.write(fd,packet)!=len(packet):raise OSError("Unvollständiger Haptik-Report")
        pilot=Pilot(emit); slot=0; slots={}; active=set(); end=time.monotonic()+25
        while time.monotonic()<end and not (pilot.count>=MAX_PRESSES and not pilot.held):
            ready,_,_=select.select([dev.fd],[],[],min(.2,max(0,end-time.monotonic())))
            if not ready:continue
            for event in dev.read():
                if event.type==e.EV_ABS:
                    if event.code==e.ABS_MT_SLOT:slot=event.value
                    elif event.code==e.ABS_MT_TRACKING_ID:
                        slots.pop(slot,None)
                        if event.value>=0: active.add(slot)
                        else: active.discard(slot)
                    elif event.code==e.ABS_MT_PRESSURE and slot in active:slots[slot]=event.value
                elif event.type==e.EV_SYN and event.code==e.SYN_DROPPED:
                    raise RuntimeError("Eingabepufferüberlauf – Test endet.")
                elif event.type==e.EV_SYN and event.code==e.SYN_REPORT:
                    p=max(slots.values(),default=0)
                    result=pilot.step(p,len(active))
                    if result:print(result,p,flush=True)
    finally:
        if pilot is not None:
            try:pilot.close()
            except OSError as err:print("Loslassimpuls fehlgeschlagen:",err,flush=True)
        if attempted and fd is not None:
            try:
                feature(fd,OFF);restored=True
                print("Normaler Hardware-Klickmodus wiederhergestellt.",flush=True)
            except OSError as err:
                print("WIEDERHERSTELLUNG NICHT BESTÄTIGT:",err,flush=True)
                print("Bitte Trackpad ausschalten, USB abziehen, einschalten, wieder anschließen.",flush=True)
        if fd is not None: os.close(fd)
        dev.close()
        if attempted and not restored:raise RuntimeError("Normalmodus nicht bestätigt")
if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--selftest"]:selftest()
    elif not sys.argv[1:]:main()
    else:raise SystemExit("Unbekannte Option")

# Bluetooth Lightning MT2 independently verified against public
# nexustar/linux-hid-magicmouse host-click mode and MIT/Apache reference.
BT=5
BT_VENDOR=0x004C
BT_ON=bytes([0xf2,0x21,1])
BT_OFF=bytes([0xf2,0x21,0])
def discover_bluetooth():
    candidates=[]
    for parent in Path("/sys/bus/hid/devices").glob("0005:004C:0265.*"):
        try:
            if "HID_ID=0005:0000004C:00000265" not in (parent/"uevent").read_text():continue
            if (parent/"driver").resolve().name!="magicmouse":continue
            raw=[d.name for d in (parent/"hidraw").glob("hidraw*")]
            ev=[d.name for d in parent.glob("input/input*/event*")]
            if len(raw)==len(ev)==1:
                if (Path("/sys/class/input")/ev[0]/"device/id/bustype").read_text().strip()!="0005":continue
                if (Path("/sys/class/input")/ev[0]/"device/id/vendor").read_text().strip()!="004c":continue
                if (Path("/sys/class/input")/ev[0]/"device/id/product").read_text().strip()!="0265":continue
                candidates.append(("/dev/"+raw[0],"/dev/input/"+ev[0]))
        except OSError:continue
    if not candidates:raise NoDevice("Kein Bluetooth-Lightning-Trackpad 2 erkannt.")
    if len(candidates)!=1:raise AmbiguousDevice("Mehrere passende Bluetooth-Trackpads.")
    return candidates[0]
def bt_feature(fd,payload):
    # Bluetooth feature reports include F2; no arbitrary commands or
    # intensity increases. Time-bound a potentially stalled BT handshake.
    if payload not in (BT_ON,BT_OFF,b'\xf2'+DOWN,b'\xf2'+UP,b'\xf2'+DOWN[:5]+bytes([2])+DOWN[6:]):
        raise ValueError("Unzulässiger Bluetooth-Report")
    def timeout(*_):raise OSError("Bluetooth-Report Zeitüberschreitung")
    previous=signal.signal(signal.SIGALRM,timeout)
    signal.setitimer(signal.ITIMER_REAL,3.)
    try:feature(fd,payload)
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,previous)

def discover_supported():
    """Only one exact, fully enumerated Lightning device on either transport."""
    candidates=[]
    for transport,lookup in (("usb",discover),("bluetooth",discover_bluetooth)):
        try:raw,ev=lookup()
        except NoDevice:continue
        candidates.append((raw,ev,transport))
    if not candidates:raise NoDevice("Kein passendes Lightning-Trackpad 2")
    if len(candidates)!=1:raise AmbiguousDevice("Mehrere passende Trackpads; Automatik wartet")
    return candidates[0]
