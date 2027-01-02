# SPDX-License-Identifier: GPL-2.0-or-later
"""Tracky KDE: narrowly scoped, session-local KWin input-device API."""
from dataclasses import dataclass
import math
import re
from gi.repository import Gio, GLib

SERVICE = 'org.kde.KWin'
ROOT = '/org/kde/KWin/InputDevice'
DEVICE = 'org.kde.KWin.InputDevice'
MANAGER = 'org.kde.KWin.InputDeviceManager'
PROPS = 'org.freedesktop.DBus.Properties'
APPLE = {(0x05ac, 0x030e), (0x05ac, 0x0265), (0x004c, 0x0265)}
# No device enable/disable, click mode, or arbitrary D-Bus writes.
FIELDS = {
    'pointerAcceleration': ('d', -1., 1., 'supportsPointerAcceleration'),
    'scrollFactor': ('d', .25, 4., 'supportsScrollTwoFinger'),
    'pointerAccelerationProfileAdaptive': ('b', None, None, 'supportsPointerAccelerationProfileAdaptive'),
    'naturalScroll': ('b', None, None, 'supportsNaturalScroll'),
    'tapToClick': ('b', None, None, 'tapFingerCount'),
    'tapAndDrag': ('b', None, None, 'tapFingerCount'),
    'tapDragLock': ('b', None, None, 'tapFingerCount'),
    'scrollTwoFinger': ('b', None, None, 'supportsScrollTwoFinger'),
    'disableWhileTyping': ('b', None, None, 'supportsDisableWhileTyping'),
}
# Turning adaptive off implies flat; only offer if BOTH modes supported.
class BackendError(RuntimeError): pass
@dataclass
class Snapshot:
    group: str
    members: tuple
    values: dict
    supported: frozenset
    name: str

def equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return isinstance(a,(int,float)) and isinstance(b,(int,float)) and math.isclose(a,b,abs_tol=1e-6)

def validate(key, value):
    if key not in FIELDS: raise BackendError('Unbekannte Einstellung.')
    typ, lo, hi, _ = FIELDS[key]
    if typ == 'b':
        if type(value) is not bool: raise BackendError('Ungültiger Schalterwert.')
    elif isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not lo <= value <= hi:
        raise BackendError('Wert außerhalb des sicheren Einstellbereichs.')
    return float(value) if typ=='d' else value

class SessionBus:
    def __init__(self):
        self.conn = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    def call(self,path, method, params, expected=None):
        return self.conn.call_sync(SERVICE,path,PROPS,method,params,
            GLib.VariantType.new(expected) if expected else None,Gio.DBusCallFlags.NONE,1200,None).unpack()
    def devices(self):
        names = self.call(ROOT,'Get',GLib.Variant('(ss)',(MANAGER,'devicesSysNames')),'(v)')[0]
        return tuple(sorted(set(n for n in names if re.fullmatch(r'event[0-9]+',n))))
    def read(self, dev):
        return self.call(ROOT+'/'+dev,'GetAll',GLib.Variant('(s)',(DEVICE,)),'(a{sv})')[0]
    def set(self, dev, key, value):
        value=validate(key,value)
        self.call(ROOT+'/'+dev,'Set',GLib.Variant('(ssv)',(DEVICE,key,GLib.Variant(FIELDS[key][0],value))),'()')

class Backend:
    def __init__(self,bus=None): self.bus=bus or SessionBus()
    def snapshot(self):
        candidates=[]
        for dev in self.bus.devices():
            try: d=self.bus.read(dev)
            except Exception: continue
            if (d.get('vendor'),d.get('product')) in APPLE and d.get('touchpad') is True:
                candidates.append((dev,d))
        if not candidates: raise BackendError('Kein unterstütztes Apple Magic Trackpad gefunden.')
        groups={d.get('deviceGroupId') for _,d in candidates}
        if len(groups)!=1 or not next(iter(groups)):
            raise BackendError('Mehrere oder nicht eindeutig identifizierbare Trackpads. Änderungen gesperrt.')
        supported=set(FIELDS)
        for _,d in candidates:
            supported.intersection_update(k for k,(_,_,_,cap) in FIELDS.items() if k in d and d.get(cap))
            if not d.get('supportsPointerAccelerationProfileFlat'):supported.discard('pointerAccelerationProfileAdaptive')
        members=tuple(dev for dev,_ in candidates)
        values={dev:{k:d[k] for k in supported} for dev,d in candidates}
        return Snapshot(next(iter(groups)),members,values,frozenset(supported),candidates[0][1].get('name','Magic Trackpad'))
    def check(self,old):
        snap=self.snapshot()
        if (snap.group,snap.members,snap.supported)!=(old.group,old.members,old.supported):
            raise BackendError('Trackpad-Verbindung geändert. Bitte neu einlesen.')
        if any(not equal(snap.values[d][k],old.values[d][k]) for d in old.members for k in old.supported):
            raise BackendError('KDE-Einstellungen wurden außerhalb von Tracky verändert. Bitte neu einlesen.')
        return snap
    def apply(self,old,changes):
        return self.apply_values(old,{d:dict(changes) for d in old.members})
    def apply_values(self,old,targets):
        self.check(old)
        if set(targets)!=set(old.members):raise BackendError('Geräteliste stimmt nicht überein.')
        changes={}
        for d in old.members:
            changes[d]={k:validate(k,v) for k,v in targets[d].items()}
            if not changes[d].keys() <= old.supported:
                raise BackendError('Einstellung wird nicht unterstützt.')
            changes[d]={k:v for k,v in changes[d].items() if not equal(old.values[d][k],v)}
        done=[]
        try:
            for d in old.members:
                for k,v in changes[d].items():
                    props=self.bus.read(d)
                    if props.get('deviceGroupId')!=old.group or (props.get('vendor'),props.get('product')) not in APPLE or props.get('touchpad') is not True:
                        raise BackendError('Gerät gewechselt.')
                    prior=props.get(k)
                    if equal(prior,v): continue
                    if not equal(prior,old.values[d][k]):raise BackendError('Wert wurde zwischenzeitlich geändert.')
                    done.append((d,k,old.values[d][k],v))
                    self.bus.set(d,k,v)
                    if not equal(self.bus.read(d).get(k),v):raise BackendError('KWin hat den Wert nicht übernommen.')
            result=self.snapshot()
            if (result.group,result.members,result.supported)!=(old.group,old.members,old.supported):
                raise BackendError('Verbindung während der Übernahme geändert.')
            if any(not equal(result.values[d][k],v) for d in old.members for k,v in changes[d].items()):
                raise BackendError('Nicht alle Schnittstellen haben den Wert übernommen.')
            return result
        except Exception as exc:
            # Compensate only known changed values, current identity and exact value.
            warnings=[]
            for d,k,prior,written in reversed(done):
                try:
                    props=self.bus.read(d)
                    if props.get('deviceGroupId')!=old.group or (props.get('vendor'),props.get('product')) not in APPLE:
                        warnings.append(k);continue
                    if equal(props.get(k),prior):continue
                    if not equal(props.get(k),written):
                        warnings.append(k);continue
                    self.bus.set(d,k,prior)
                    if not equal(self.bus.read(d).get(k),prior):warnings.append(k)
                except Exception:warnings.append(k)
            raise BackendError('Übernahme abgebrochen. '+('Bitte Werte in KDE überprüfen: '+', '.join(set(warnings)) if warnings else 'Geänderte Werte zurückgesetzt.')+' '+str(exc)) from exc

def main():
    s=Backend().snapshot()
    print(s.name, '–',len(s.members),'Schnittstellen, eine Gerätegruppe')
    for k in FIELDS:
        if k in s.supported:print(k, [s.values[d][k] for d in s.members])
        else:print(k,'nicht unterstützt')

if __name__=='__main__':main()
