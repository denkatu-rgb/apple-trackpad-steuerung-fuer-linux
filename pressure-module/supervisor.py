#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-only
"""Explicitly enabled, single-seat, per-UID supervisor.
No general-purpose privileged actions; configuration is root-owned.
"""
import os, sys, signal, time, socket, struct, select, subprocess, stat, json, tempfile, importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("driver",Path(__file__).with_name("driver.py"))
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
ROOT=Path("/run/tracky-pressure-auto")
CONFIG=Path("/var/lib/tracky-pressure")
def parse(text):
    if text in ("STATUS","ON","OFF","TRANSPORT"):return text,None
    action,n=d.command(text)
    if action not in ("SET","SOUND"):raise ValueError("Invalid command")
    return action,n
def load_config(path):
    try:
        s=path.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or s.st_mode&0o077:raise RuntimeError("Unsafe config")
        obj=json.loads(path.read_text())
        if set(obj) not in ({"enabled","threshold"},{"enabled","threshold","sound"}) or type(obj["enabled"]) is not bool or not d.valid_threshold(obj["threshold"]):raise RuntimeError("Invalid config")
        obj.setdefault("sound",2)
        if not d.valid_sound(obj["sound"]):raise RuntimeError("Invalid sound")
        return obj
    except FileNotFoundError:return {"enabled":False,"threshold":94,"sound":2}
def save_config(path,obj):
    fd,tmp=tempfile.mkstemp(prefix=".prefs-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f:json.dump(obj,f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def worker_request(uid,cmd):
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as c:
            c.settimeout(.18);c.connect(str(d.ROOT/f"{uid}.sock"))
            _,peer,_=struct.unpack("3i",c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if peer!=0:return None
            c.sendall(cmd.encode("ascii"))
            fields=c.recv(64).decode("ascii").split()
        if len(fields)==3 and fields[0]=="SOUND":
            a,b=map(int,fields[1:])
            if d.valid_sound(a) and d.valid_sound(b):return a,b
            return None
        if len(fields)!=4 or fields[0]!="ACTIVE":return None
        a,b,remain=map(int,fields[1:])
        if not d.valid_threshold(a) or not d.valid_threshold(b):return None
        return a,b,remain
    except (OSError,ValueError,UnicodeError):return None
def deferred_retry_delay(exit_code,attempt):
    # Only a child explicitly deferring before any hardware transition may
    # retry automatically. Never retry transport/restore/protocol failures.
    if exit_code!=75:return None
    return min(15.,2.**min(max(attempt,1),4))

def supervise(uid):
    if os.geteuid()!=0 or uid<1000:raise RuntimeError("Invalid UID")
    CONFIG.mkdir(mode=0o700,exist_ok=True)
    s=CONFIG.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=0 or s.st_mode&0o077:raise RuntimeError("Unsafe state directory")
    path=CONFIG/f"{uid}.json";prefs=load_config(path)
    ctl=d.LocalControl(uid,ROOT); proc=None; stop=False; blocked=None; active=None; key=None; health="waiting"; next_check=0; retries=0; retry_after=0.
    def halt(*_):
        nonlocal stop
        stop=True
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,halt)
    def end_worker():
        nonlocal proc,active
        if proc is not None:
            if proc.poll() is None:
                proc.terminate()
                try:proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    # Do not SIGKILL a process that may still restore hardware.
                    raise RuntimeError("Druckmodus beendet sich nicht sicher")
            proc=None
        active=None
    def handle(action,n):
        nonlocal blocked,health,next_check,retries,retry_after
        old=prefs.copy()
        updated=prefs.copy()
        if action=="ON":updated["enabled"]=True
        elif action=="OFF":updated["enabled"]=False
        elif action=="SET":updated["threshold"]=n
        elif action=="SOUND" and n is not None:updated["sound"]=n
        if updated!=old:
            save_config(path,updated);prefs.update(updated)
        if action=="TRANSPORT":return f"TRANSPORT {key[1][2] if active and key else 'none'}\n"
        if action=="SOUND":
            current=worker_request(uid,f"SOUND {prefs['sound']}" if n is not None else "SOUND") if active else None
            return f"SOUND {current[0] if current else prefs['sound']} {prefs['sound']}\n"
        if action=="ON":blocked=None;next_check=0;retries=0;retry_after=0.
        if action=="OFF":end_worker();health="off"
        return f"AUTO {int(prefs['enabled'])} {prefs['threshold']} {health} {active[0] if active else 0}\n"
    try:
        ctl.open()
        last_boot=time.clock_gettime(time.CLOCK_BOOTTIME);last_mono=time.monotonic()
        while not stop:
            now=time.monotonic();boot=time.clock_gettime(time.CLOCK_BOOTTIME)
            if boot-last_boot-(now-last_mono)>1:
                end_worker();key=None;blocked=None;next_check=0;retries=0;retry_after=0.
            last_boot=boot;last_mono=now
            if now>=next_check:
                sid=d.active_session(uid)
                device=None
                if sid and prefs["enabled"]:
                    try:
                        raw,ev,transport=d.h.discover_supported()
                        # A reconnect creates new device nodes even if names are reused.
                        st=os.stat(ev);device=(raw,ev,transport,st.st_ino,st.st_ctime_ns)
                    except (OSError,RuntimeError):pass
                new_key=(sid,device) if sid and device else None
                if new_key!=key:
                    end_worker();key=new_key;blocked=None;retries=0;retry_after=0.
                if not prefs["enabled"]:
                    end_worker();health="off"
                elif key is None:
                    health="waiting"
                else:
                    if proc is not None and proc.poll() is not None:
                        delay=deferred_retry_delay(proc.returncode,retries+1)
                        if delay is None:blocked=key
                        else:
                            retries+=1;retry_after=now+delay
                        proc=None;active=None
                    if blocked==key:health="error"
                    elif proc is None and now<retry_after:health="waiting"
                    else:
                        if proc is None:
                            env={"PATH":"/usr/bin:/bin","PKEXEC_UID":str(uid),"TRACKY_AUTO_WORKER":"1","TRACKY_HAPTIC_LEVEL":str(prefs["sound"]),"TRACKY_TRANSPORT":key[1][2]}
                            proc=subprocess.Popen(["/usr/bin/python3","-B","-I",str(Path(__file__).with_name("driver.py")),str(prefs["threshold"]),"--automatic"],env=env)
                        active=worker_request(uid,"STATUS")
                        if active and active[1]!=prefs["threshold"]:
                            worker_request(uid,f"SET {prefs['threshold']}")
                        if active:
                            sound=worker_request(uid,"SOUND")
                            if sound and sound[1]!=prefs["sound"]:worker_request(uid,f"SOUND {prefs['sound']}")
                        if active:retries=0;retry_after=0.
                        health="active" if active else "starting"
                next_check=now+1.5
            ready,_,_=select.select([ctl.sock],[],[],.2)
            if ready:ctl.accept(handle,parse)
    finally:
        try:end_worker()
        finally:ctl.close()
if __name__=="__main__":
    if len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isdigit():raise SystemExit(2)
    supervise(int(sys.argv[1]))
