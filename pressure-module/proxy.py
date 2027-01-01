#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Bounded local Lightning MT2 click proxy; no persistent device/service changes."""
import importlib.util, os, select, signal, subprocess, sys, time
from pathlib import Path
import evdev
from evdev import ecodes as e
# Use the exact same audited host-mode and fixed medium haptic protocol as the successful test.
spec=importlib.util.spec_from_file_location('haptik_pilot',Path(__file__).with_name('protocol.py'))
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
def release_threshold(press):
    # The normal physical device held click at 39–45 sensor units and
    # released at 12–32 in five measured drag trials. Decouple release
    # from harder click-down thresholds so firmer presets remain draggable.
    if type(press) is not int or not 48<=press<=136:raise ValueError("Invalid threshold")
    return min(32,press//2)

# Exact supported Lightning Trackpad 2 libinput 1.25 quirks:
# PalmPressureThreshold=190, PalmSizeThreshold=900, ThumbSizeThreshold=800.
# Keep the raw pressure for our button decision; only a deliberate existing
# one-finger click may use a bounded pressure in the virtual touch stream.
PALM_PRESSURE=190
DRAG_OUTPUT_PRESSURE=180
SAFE_FINGER_SIZE_MAX=800

class ProxyState:
    def __init__(self,emit,haptic,press):
        if type(press) is not int or not 48<=press<=136:raise ValueError("Invalid threshold")
        self.emit=emit; self.haptic=haptic; self.press=press; self.release=release_threshold(press)
        self.slot=0; self.output_slot=0; self.active=set(); self.pressures={};self.sizes={};self.tracking={}
        self.held=False;self.count=0;self.guard=None;self.capped=None
        self.legacy_pressure=None;self.legacy_capped=False
        self.frame=[];self.last_press=0.0;self.max_clicks=500
    def _single_finger(self):
        if len(self.active)!=1:return None
        slot=next(iter(self.active))
        size=self.sizes.get(slot)
        if size is None or not 0<size<SAFE_FINGER_SIZE_MAX:return None
        return (slot,self.tracking.get(slot))
    def _emit_frame(self,guard):
        old_cap=self.capped;old_legacy=self.legacy_capped
        corrected=False;legacy_corrected=False;seen=set();legacy_seen=False
        for typ,code,val in self.frame:
            if typ==e.EV_ABS:
                if code==e.ABS_MT_SLOT:self.output_slot=val
                elif code==e.ABS_MT_PRESSURE:
                    seen.add(self.output_slot)
                    if guard is not None and (self.output_slot,self.tracking.get(self.output_slot))==guard:
                        if val>DRAG_OUTPUT_PRESSURE:val=DRAG_OUTPUT_PRESSURE;corrected=True
                elif code==e.ABS_PRESSURE:
                    legacy_seen=True
                    if guard is not None and val>DRAG_OUTPUT_PRESSURE:val=DRAG_OUTPUT_PRESSURE;legacy_corrected=True
            self.emit(typ,code,val)
        if guard is not None and old_cap==guard and guard[0] not in seen:corrected=True
        if guard is not None and old_legacy and not legacy_seen:legacy_corrected=True
        if old_cap is not None and old_cap!=guard:
            slot,ident=old_cap
            # Re-expose original pressure if a second contact or large
            # contact revokes the narrow exception, even absent a new sample.
            if slot in self.active and self.tracking.get(slot)==ident and slot not in seen and slot in self.pressures:
                current=self.output_slot
                if current!=slot:self.emit(e.EV_ABS,e.ABS_MT_SLOT,slot)
                self.emit(e.EV_ABS,e.ABS_MT_PRESSURE,self.pressures[slot])
                if current!=slot:self.emit(e.EV_ABS,e.ABS_MT_SLOT,current)
        if old_legacy and guard is None and not legacy_seen and self.legacy_pressure is not None:
            self.emit(e.EV_ABS,e.ABS_PRESSURE,self.legacy_pressure)
        self.capped=guard if corrected else None;self.legacy_capped=legacy_corrected
        self.frame.clear()
    def step(self,typ,code,value,now):
        if typ==e.EV_SYN and code==e.SYN_DROPPED:raise RuntimeError("Verlorene Eingabeereignisse, Test endet.")
        if typ==e.EV_ABS:
            if code==e.ABS_MT_SLOT:self.slot=value
            elif code==e.ABS_MT_TRACKING_ID:
                self.pressures.pop(self.slot,None)
                if value>=0:self.active.add(self.slot);self.tracking[self.slot]=value
                else:self.active.discard(self.slot);self.tracking.pop(self.slot,None)
            elif code==e.ABS_MT_PRESSURE and self.slot in self.active:self.pressures[self.slot]=value
            elif code==e.ABS_MT_TOUCH_MAJOR:self.sizes[self.slot]=value
            elif code==e.ABS_PRESSURE:self.legacy_pressure=value
            self.frame.append((typ,code,value))
        elif typ==e.EV_KEY:
            # Never relay physical BTN_LEFT, nor keyboard codes.
            if code!=e.BTN_LEFT and code>=e.BTN_MISC:
                self.frame.append((typ,code,value))
        elif typ==e.EV_MSC:self.frame.append((typ,code,value))
        elif typ==e.EV_SYN and code==e.SYN_REPORT:
            pressure=max(self.pressures.values(),default=0)
            event=None;button=None
            candidate=self._single_finger()
            if self.held and (not self.active or pressure<=self.release):
                self.held=False;self.guard=None
                button=0;event=("los",pressure)
            elif not self.held and self.active and pressure>=self.press and self.count<self.max_clicks and now-self.last_press>=.08:
                self.held=True;self.count+=1;self.last_press=now
                # Never introduce an exception for a palm-sized or already
                # extremely high-pressure first contact. The raw press
                # threshold and all non-drag touch values stay unchanged.
                self.guard=candidate if pressure<PALM_PRESSURE else None
                button=1;event=("klick",pressure)
            if self.guard is not None and self.guard!=candidate:
                self.guard=None # irrevocably revoke until next click
            self._emit_frame(self.guard if self.held else None)
            if button is not None:
                self.emit(e.EV_KEY,e.BTN_LEFT,button)
                self.haptic(h.DOWN if button else h.UP)
            self.emit(e.EV_SYN,e.SYN_REPORT,0)
            return event
        return None
    def cleanup(self):
        # Release any synthetic button and active slots before deleting node.
        if self.held:
            self.held=False
            self.emit(e.EV_KEY,e.BTN_LEFT,0)
            self.haptic(h.UP)
        for slot in sorted(self.active):
            self.emit(e.EV_ABS,e.ABS_MT_SLOT,slot)
            self.emit(e.EV_ABS,e.ABS_MT_TRACKING_ID,-1)
        self.active.clear()
        self.emit(e.EV_KEY,e.BTN_TOUCH,0)
        self.emit(e.EV_KEY,e.BTN_TOOL_FINGER,0)
        self.emit(e.EV_SYN,e.SYN_REPORT,0)

def selftest():
    emitted=[];pulses=[]
    p=ProxyState(lambda *v:emitted.append(v),pulses.append,80)
    for code,value in ((e.ABS_MT_SLOT,0),(e.ABS_MT_TRACKING_ID,42),(e.ABS_MT_POSITION_X,100),(e.ABS_MT_PRESSURE,64)):
        p.step(e.EV_ABS,code,value,1)
    p.step(e.EV_KEY,e.BTN_LEFT,1,1);p.step(e.EV_SYN,e.SYN_REPORT,0,1)
    assert (e.EV_KEY,e.BTN_LEFT,1) not in emitted and pulses==[]
    assert (e.EV_ABS,e.ABS_MT_POSITION_X,100) in emitted
    p.step(e.EV_ABS,e.ABS_MT_PRESSURE,80,2);p.step(e.EV_SYN,e.SYN_REPORT,0,2)
    assert emitted[-2]==(e.EV_KEY,e.BTN_LEFT,1) and pulses==[h.DOWN]
    p.step(e.EV_ABS,e.ABS_MT_PRESSURE,40,3);p.step(e.EV_SYN,e.SYN_REPORT,0,3)
    assert p.held and pulses==[h.DOWN]
    p.step(e.EV_ABS,e.ABS_MT_PRESSURE,32,3.2);p.step(e.EV_SYN,e.SYN_REPORT,0,3.2)
    assert emitted[-2]==(e.EV_KEY,e.BTN_LEFT,0) and pulses==[h.DOWN,h.UP]
    p.step(e.EV_KEY,e.KEY_A,1,4);p.step(e.EV_SYN,e.SYN_REPORT,0,4)
    assert not any(v[:2]==(e.EV_KEY,e.KEY_A) for v in emitted)
    p.step(e.EV_ABS,e.ABS_MT_PRESSURE,96,5);p.step(e.EV_SYN,e.SYN_REPORT,0,5);p.cleanup()
    assert pulses[-1]==h.UP and not p.held and not p.active
    assert (e.EV_ABS,e.ABS_MT_TRACKING_ID,-1) in emitted
    print("Proxy-Prüfung: Druckschwelle, native Bewegung, keine doppelten Klicks, Loslassen und Ende bestanden.")

def main():
    selftest()
    raw,ev=h.discover()
    print("Ein Lightning-Trackpad erkannt. Dies ist ein zeitlich begrenzter Test, kein neuer Systemdienst.")
    print("Wähle Druckpunkt 64 (bisher), 72, 80, 88 oder 96 (fester).")
    try: press=int(input("Druckpunkt (Enter = 80): ").strip() or "80")
    except ValueError: print("Ungültig, Abbruch.");return
    if press not in (64,72,80,88,96):print("Ungültig, Abbruch.");return
    print("Bis zu 90 Sekunden oder 30 Klicks. Die Logitech-Maus bleibt frei.")
    print("Der Test übernimmt nur temporär dieses Trackpad. Mit STRG+C im Terminal beenden.")
    print("Falls der Normalmodus nicht zurückkehrt, Trackpad ausschalten, USB abziehen, wieder einschalten und anstecken.")
    if input("Fortfahren? JA eingeben: ").strip()!="JA":return
    fd=None;dev=None;ui=None;grabbed=False;attempted=False;restored=False;state=None
    def stop(*_):raise KeyboardInterrupt
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,stop)
    try:
        dev=evdev.InputDevice(ev)
        if (dev.info.bustype,dev.info.vendor,dev.info.product)!=(h.USB,h.VENDOR,h.MODEL):raise RuntimeError("Druckgerät geändert.")
        fd=os.open(raw,os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW)
        if h.hid_identity(fd)!=(h.USB,h.VENDOR,h.MODEL):raise RuntimeError("Aktuator-ID geändert.")
        caps=dev.capabilities(absinfo=True)
        for k in list(caps):
            if k not in (e.EV_KEY,e.EV_ABS,e.EV_MSC):del caps[k]
        caps[e.EV_KEY]=[k for k in caps[e.EV_KEY] if k>=e.BTN_MISC]
        assert e.BTN_LEFT in caps[e.EV_KEY] and e.BTN_TOUCH in caps[e.EV_KEY]
        print("Finger bitte wegnehmen und warten.",flush=True)
        time.sleep(2)
        if dev.active_keys():raise RuntimeError("Ein Finger oder Knopf ist noch aktiv.")
        ui=evdev.UInput(events=caps,name=dev.name,vendor=dev.info.vendor,product=dev.info.product,
                        version=dev.info.version,bustype=dev.info.bustype,phys="tracky/drucktest",
                        input_props=dev.input_props())
        if ui.device is None:raise RuntimeError("Virtueller Eingabeknoten fehlt.")
        virtual=ui.device.path
        # Classify first, do not grab a working physical device if the
        # replacement would not be recognized as a touchpad.
        recognized=False
        for _ in range(10):
            data=subprocess.run(["udevadm","info","--query=property","--name",virtual],text=True,capture_output=True,timeout=2).stdout
            if "ID_INPUT_TOUCHPAD=1" in data.splitlines():
                recognized=True;break
            time.sleep(.2)
        if not recognized:raise RuntimeError("Virtueller Knoten nicht als Touchpad klassifiziert; Abbruch vor Übernahme.")
        if dev.active_keys():raise RuntimeError("Finger noch aktiv; Abbruch vor Übernahme.")
        dev.grab();grabbed=True
        if dev.active_keys():raise RuntimeError("Finger aktiv; Übernahme rückgängig.")
        # Discard stale frames, no contact existed before/after grab.
        try:
            while True:
                batch=list(dev.read())
                if not batch:break
        except BlockingIOError:pass
        attempted=True
        h.feature(fd,h.ON)
        def haptic(packet):
            if os.write(fd,packet)!=len(packet):raise OSError("Unvollständiger Haptik-Report")
        state=ProxyState(ui.write,haptic,press)
        print(f"TEST AKTIV: Druckpunkt {press}, Loslasswert {press//2}. Jetzt normal klicken, ziehen und scrollen.",flush=True)
        end=time.monotonic()+90
        while time.monotonic()<end and not(state.count>=30 and not state.held):
            ready,_,_=select.select([dev.fd],[],[],min(.2,max(0,end-time.monotonic())))
            if not ready:continue
            for event in dev.read():
                v=state.step(event.type,event.code,event.value,time.monotonic())
                if v:print(v[0],v[1],flush=True)
    except KeyboardInterrupt:
        print("Test beendet.",flush=True)
    finally:
        if state is not None:
            try:state.cleanup()
            except Exception as exc:print("Aufräumen:",exc,flush=True)
        if attempted and fd is not None:
            try:h.feature(fd,h.OFF);restored=True;print("Normaler Hardware-Klickmodus wiederhergestellt.",flush=True)
            except OSError as exc:print("Normalmodus NICHT bestätigt:",exc,flush=True)
        if grabbed:
            try:dev.ungrab()
            except OSError:pass
        if ui is not None:ui.close()
        if fd is not None:os.close(fd)
        if dev is not None:dev.close()
        if attempted and not restored:print("Trackpad ausschalten, USB abziehen, einschalten und wieder anschließen.",flush=True)
        print("Virtueller Testknoten entfernt. Kein Dienst installiert.",flush=True)
if __name__=="__main__":
    if sys.argv[1:]==["--selftest"]:selftest()
    elif not sys.argv[1:]:main()
    else:raise SystemExit("Unbekannte Option")
