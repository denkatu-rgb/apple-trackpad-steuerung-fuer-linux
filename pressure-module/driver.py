#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Optional session-based local Trackpad 2 USB pressure adapter.
Privileged portion is installed root-owned and only started by explicit pkexec.
No network, no generic commands, no saved input data, no background autostart.
"""
import os, sys, stat, fcntl, socket, struct, selectors, select, signal, time, subprocess, importlib.util
from pathlib import Path
import evdev
from evdev import ecodes as e
BASE=Path(__file__).resolve().parent
def load(name):
    sp=importlib.util.spec_from_file_location(name,BASE/(name+".py"))
    mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);return mod
p=load("proxy");h=p.h
ROOT=Path("/run/tracky-pressure")
DURATION=12*60*60
MAX_CLICKS=20000
def valid_threshold(n):
    return type(n) is int and 48<=n<=136
def command(text):
    if text in ("STATUS","STOP","SOUND"):return text,None
    if text in ("SOUND 0","SOUND 1","SOUND 2"):return "SOUND",int(text[-1])
    if text.startswith("SET ") and text[4:].isascii() and text[4:].isdigit() and len(text)<=7:
        n=int(text[4:])
        if valid_threshold(n):return "SET",n
    raise ValueError("Ungültiger Befehl")
def syscall(*args):
    return subprocess.check_output(args,stderr=subprocess.DEVNULL,text=True,timeout=1.5).strip()
def active_session(uid):
    try:
        sid=syscall("/usr/bin/loginctl","show-seat","seat0","-p","ActiveSession","--value")
        if not sid or not sid.isalnum():return None
        lines=syscall("/usr/bin/loginctl","show-session",sid,"-p","User","-p","Active","-p","Remote","-p","LockedHint","-p","Type")
        d=dict(line.split("=",1) for line in lines.splitlines() if "=" in line)
        if d=={"User":str(uid),"Active":"yes","Remote":"no","LockedHint":"no","Type":"wayland"}:return sid
    except (OSError,ValueError,subprocess.SubprocessError):pass
    return None

class LocalControl:
    def __init__(self,uid,root=ROOT):
        self.uid=uid;self.root=Path(root);self.sock=None;self.path=self.root/f"{uid}.sock";self.lock=None
    def open(self):
        self.root.mkdir(mode=0o755,exist_ok=True)
        s=self.root.lstat()
        if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o022:
            raise RuntimeError("Unsicherer Laufzeitordner")
        self.lock=os.open(self.root/"exclusive.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if self.path.is_symlink(): raise RuntimeError("Unsicherer Socket")
        if self.path.exists():
            if not stat.S_ISSOCK(self.path.lstat().st_mode):raise RuntimeError("Ungültiger Socket")
            self.path.unlink()
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        old=os.umask(0o077)
        try:self.sock.bind(str(self.path))
        finally:os.umask(old)
        os.chown(self.path,self.uid,-1);os.chmod(self.path,0o600)
        self.sock.listen(3);self.sock.setblocking(False)
    def accept(self,handler,parse=command,allow_root=False):
        try:client,_=self.sock.accept()
        except BlockingIOError:return
        with client:
            client.settimeout(.03)
            _,uid,_=struct.unpack("3i",client.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if uid!=self.uid and not (allow_root and uid==0):return
            try:
                data=client.recv(64).decode("ascii").strip()
                action,n=parse(data)
                answer=handler(action,n)
                client.sendall(answer.encode("ascii"))
            except (ValueError,UnicodeError,OSError):pass
    def close(self):
        if self.sock is not None:
            self.sock.close();self.sock=None
            try:self.path.unlink()
            except FileNotFoundError:pass
        if self.lock is not None:os.close(self.lock);self.lock=None

def valid_sound(n):
    return type(n) is int and n in (0,1,2)
def sound_packet(packet,level):
    if not valid_sound(level):raise ValueError("Invalid sound")
    if level==0:return None
    if packet==h.DOWN and level==1:
        # Documented intensity field (raw USB index 5). Only reduce 6 to 2;
        # preserve the previously hardware-tested waveform and all other bytes.
        return packet[:5]+bytes([2])+packet[6:]
    if packet in (h.DOWN,h.UP):return packet
    raise ValueError("Unexpected report")
class StartDeferred(RuntimeError):
    """No hardware mode was touched; a later neutral-contact retry is safe."""

def wait_neutral(dev,timeout=6.,stable=.35,clock=time.monotonic,sleep=time.sleep):
    deadline=clock()+timeout;free_since=None
    while clock()<deadline:
        now=clock()
        if dev.active_keys():free_since=None
        elif free_since is None:free_since=now
        elif now-free_since>=stable:return
        sleep(.1)
    raise StartDeferred("Finger noch aktiv; warte auf einen freien Sensor.")

def run(uid,initial,automatic=False,initial_sound=2,transport="usb",pilot=False):
    sid=active_session(uid)
    if sid is None:raise RuntimeError("Keine aktive lokale Wayland-Sitzung")
    raw,ev,actual_transport=h.discover_supported()
    if transport!=actual_transport:raise RuntimeError("Trackpad-Verbindung geändert")
    if transport=="usb":
        identity=(h.USB,h.VENDOR,h.MODEL)
        mode_on=h.ON;mode_off=h.OFF;send_mode=h.feature
    elif transport=="bluetooth":
        identity=(h.BT,h.BT_VENDOR,h.MODEL)
        mode_on=h.BT_ON;mode_off=h.BT_OFF;send_mode=h.bt_feature
    else:raise ValueError("Unbekannter Transport")
    fd=None;dev=None;ui=None;grabbed=False;attempted=False;restored=False;state=None
    ctl=LocalControl(uid); pending=initial;stop=False;end=0.0
    level=initial_sound;pending_sound=initial_sound
    def stop_signal(*_):raise KeyboardInterrupt
    for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,stop_signal)
    try:
        # Lock first, then only advertise active after successful hardware transition.
        ctl.open()
        dev=evdev.InputDevice(ev)
        if (dev.info.bustype,dev.info.vendor,dev.info.product)!=identity:raise RuntimeError("Druckgerät geändert")
        fd=os.open(raw,os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW)
        if h.hid_identity(fd)!=identity:raise RuntimeError("Aktuator-ID geändert")
        caps=dev.capabilities(absinfo=True)
        for k in list(caps):
            if k not in (e.EV_KEY,e.EV_ABS,e.EV_MSC):del caps[k]
        caps[e.EV_KEY]=[k for k in caps[e.EV_KEY] if k>=e.BTN_MISC]
        if e.BTN_LEFT not in caps[e.EV_KEY] or e.BTN_TOUCH not in caps[e.EV_KEY]:raise RuntimeError("Geräteeigenschaften unerwartet")
        # Give the person time to lift after authorizing; never grab an active contact.
        wait_neutral(dev)
        if active_session(uid)!=sid:raise StartDeferred("Sitzung geändert; später erneut versuchen.")
        ui=evdev.UInput(events=caps,name=dev.name,vendor=dev.info.vendor,product=dev.info.product,
                       version=dev.info.version,bustype=dev.info.bustype,phys="tracky/pressure",
                       input_props=dev.input_props())
        if ui.device is None:raise RuntimeError("Kein virtueller Knoten")
        for _ in range(10):
            data=syscall("/usr/bin/udevadm","info","--query=property","--name",ui.device.path)
            if "ID_INPUT_TOUCHPAD=1" in data.splitlines():break
            time.sleep(.2)
        else:raise RuntimeError("Virtueller Knoten kein Touchpad")
        if dev.active_keys():raise StartDeferred("Finger aktiv; später erneut versuchen.")
        dev.grab();grabbed=True
        if dev.active_keys():raise StartDeferred("Finger aktiv; später erneut versuchen.")
        try:
            while True:
                batch=list(dev.read())
                if not batch:break
        except BlockingIOError:pass
        if active_session(uid)!=sid:raise StartDeferred("Sitzung geändert; später erneut versuchen.")
        attempted=True;send_mode(fd,mode_on)
        if pilot:print("Bluetooth-Drucktest aktiv. Jetzt normal klicken, ziehen und scrollen.",flush=True)
        def haptic(packet):
            payload=sound_packet(packet,level)
            if payload is None:return
            if transport=="bluetooth":h.bt_feature(fd,b'\xf2'+payload)
            elif os.write(fd,payload)!=len(payload):raise OSError("Unvollständige Haptik")
        state=p.ProxyState(ui.write,haptic,initial)
        # Reuse tested proxy, bounded number of clicks per session.
        state.max_clicks=(2**63-1 if automatic else MAX_CLICKS)
        end=time.monotonic()+DURATION
        def handler(action,n):
            nonlocal pending,pending_sound,stop
            if action=="SET":pending=n
            elif action=="STOP":stop=True
            elif action=="SOUND":
                if n is not None:pending_sound=n
                return f"SOUND {level} {pending_sound}\n"
            return f"ACTIVE {state.press} {pending} {(43200 if automatic else max(0,int(end-time.monotonic())))}\n"
        next_check=time.monotonic()+2
        last_boot=time.clock_gettime(time.CLOCK_BOOTTIME)
        last_mono=time.monotonic()
        while not stop and (automatic or (time.monotonic()<end and not(state.count>=MAX_CLICKS and not state.held))):
            now_boot=time.clock_gettime(time.CLOCK_BOOTTIME);now=time.monotonic()
            if now_boot-last_boot-(now-last_mono)>1:break # suspend; restore rather than guessing
            last_boot=now_boot;last_mono=now
            if now>=next_check:
                if active_session(uid)!=sid:break
                next_check=now+3
            ready,_,_=select.select([dev.fd,ctl.sock],[],[],.15)
            if ctl.sock in ready:ctl.accept(handler,allow_root=automatic)
            if dev.fd in ready:
                for event in dev.read():
                    state.step(event.type,event.code,event.value,time.monotonic())
            if not state.active and not state.held:
                if pending!=state.press:
                    state.press=pending;state.release=p.release_threshold(pending)
                level=pending_sound
    except KeyboardInterrupt:pass
    finally:
        if state is not None:
            try:state.cleanup()
            except Exception:pass
        if attempted and fd is not None:
            try:send_mode(fd,mode_off);restored=True
            except OSError:print("Normalmodus NICHT bestätigt: Trackpad ausschalten, ggf. abstecken, einschalten und wieder verbinden.",file=sys.stderr)
        if grabbed:
            try:dev.ungrab()
            except OSError:pass
        if ui is not None:ui.close()
        if fd is not None:os.close(fd)
        if dev is not None:dev.close()
        ctl.close()
        if attempted and not restored:raise RuntimeError("Hardwaremodus nicht bestätigt")
        if pilot and restored:print(f"Normalmodus bestätigt; {state.count if state else 0} Testklicks.",flush=True)
def main():
    automatic=len(sys.argv)==3 and sys.argv[2]=="--automatic" and os.environ.get("TRACKY_AUTO_WORKER")=="1"
    if not automatic and Path("/run/tracky-pressure-auto/exclusive.lock").exists():
        lock=os.open("/run/tracky-pressure-auto/exclusive.lock",os.O_RDONLY|os.O_NOFOLLOW)
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError("Automatischer Druckdienst aktiv")
        finally:os.close(lock)
    if (len(sys.argv)!=2 and not automatic) or not sys.argv[1].isdigit() or len(sys.argv[1])>3:raise SystemExit(2)
    if os.geteuid()!=0 or not os.environ.get("PKEXEC_UID","").isdigit():raise SystemExit(2)
    uid=int(os.environ["PKEXEC_UID"]);value=int(sys.argv[1])
    if uid<1000 or not valid_threshold(value):raise SystemExit(2)
    level=int(os.environ.get("TRACKY_HAPTIC_LEVEL","2")) if automatic else 2
    if not valid_sound(level):raise SystemExit(2)
    transport=os.environ.get("TRACKY_TRANSPORT","") if automatic else h.discover_supported()[2]
    if transport not in ("usb","bluetooth"):raise SystemExit(2)
    run(uid,value,automatic,level,transport)
if __name__=="__main__":
    try:main()
    except StartDeferred as exc:
        print(str(exc),file=sys.stderr,flush=True)
        raise SystemExit(75)
    except Exception as exc:
        print(str(exc)[:240],file=sys.stderr,flush=True)
        raise SystemExit(1)
