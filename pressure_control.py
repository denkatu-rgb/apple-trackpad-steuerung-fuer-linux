# SPDX-License-Identifier: GPL-2.0-or-later
"""Unprivileged UI client for the opt-in Tracky pressure adapter."""
import os,stat,socket,struct,subprocess
from pathlib import Path
HELPER=Path("/usr/lib/tracky-pressure/start")
def available():
    if os.environ.get("GSETTINGS_BACKEND")=="memory":return False
    try:
        s=HELPER.stat()
        return s.st_uid==0 and stat.S_ISREG(s.st_mode) and not s.st_mode&0o022 and os.access(HELPER,os.X_OK)
    except OSError:return False
def request(command):
    if os.environ.get("GSETTINGS_BACKEND")=="memory":return None
    try:
        path=f"/run/tracky-pressure/{os.getuid()}.sock"
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as conn:
            conn.settimeout(.08);conn.connect(path)
            _,uid,_=struct.unpack("3i",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if uid!=0:return None
            conn.sendall(command.encode("ascii"))
            fields=conn.recv(64).decode("ascii").split()
        if len(fields)!=4 or fields[0]!="ACTIVE":return None
        actual,pending,remaining=map(int,fields[1:])
        if not(48<=actual<=136 and 48<=pending<=136 and 0<=remaining<=43200):return None
        return actual,pending,remaining
    except (OSError,ValueError,UnicodeError):return None
def start(value):
    if not available() or type(value) is not int or not 48<=value<=136:raise ValueError("Druckmodul nicht verfügbar")
    return subprocess.Popen(["/usr/bin/pkexec",str(HELPER),str(value)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)

def auto_request(command):
    """Only speak to the root-owned, explicitly enabled supervisor."""
    if os.environ.get("GSETTINGS_BACKEND")=="memory":return None
    try:
        path=f"/run/tracky-pressure-auto/{os.getuid()}.sock"
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as conn:
            conn.settimeout(.18);conn.connect(path)
            _,uid,_=struct.unpack("3i",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if uid!=0:return None
            conn.sendall(command.encode("ascii"))
            fields=conn.recv(64).decode("ascii").split()
        if len(fields)!=5 or fields[0]!="AUTO":return None
        enabled=int(fields[1]);value=int(fields[2]);state=fields[3];actual=int(fields[4])
        if enabled not in (0,1) or not 48<=value<=136 or state not in ("waiting","off","starting","active","error") or (actual!=0 and not 48<=actual<=136):return None
        return bool(enabled),value,state,actual
    except (OSError,ValueError,UnicodeError):return None

def sound_available():
    if os.environ.get("GSETTINGS_BACKEND")=="memory":return False
    try:
        p=HELPER.with_name("sound-v1");s=p.lstat()
        return s.st_uid==0 and stat.S_ISREG(s.st_mode) and not s.st_mode&0o022
    except OSError:return False

def sound_request(level=None,automatic=False):
    if os.environ.get("GSETTINGS_BACKEND")=="memory":return None
    if level is not None and (type(level) is not int or level not in (0,1,2)):raise ValueError("Invalid sound")
    try:
        root="/run/tracky-pressure-auto" if automatic else "/run/tracky-pressure"
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as conn:
            conn.settimeout(.18);conn.connect(f"{root}/{os.getuid()}.sock")
            _,uid,_=struct.unpack("3i",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if uid!=0:return None
            cmd="SOUND" if level is None else f"SOUND {level}"
            conn.sendall(cmd.encode("ascii"))
            fields=conn.recv(64).decode("ascii").split()
        if len(fields)!=3 or fields[0]!="SOUND":return None
        actual,pending=map(int,fields[1:])
        if actual not in (0,1,2) or pending not in (0,1,2):return None
        return actual,pending
    except (OSError,ValueError,UnicodeError):return None

def transport():
    """Read the selected physical transport; older add-ons return unknown."""
    if os.environ.get("GSETTINGS_BACKEND")=="memory":return None
    try:
        path=f"/run/tracky-pressure-auto/{os.getuid()}.sock"
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as conn:
            conn.settimeout(.18);conn.connect(path)
            _,uid,_=struct.unpack("3i",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if uid!=0:return None
            conn.sendall(b"TRANSPORT")
            fields=conn.recv(64).decode("ascii").split()
        if len(fields)==2 and fields[0]=="TRANSPORT" and fields[1] in ("usb","bluetooth"):return fields[1]
    except (OSError,ValueError,UnicodeError):pass
    return None
