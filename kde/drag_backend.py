# SPDX-License-Identifier: GPL-2.0-or-later
"""Independent, reversible switch for the native three-finger module."""
from pathlib import Path
import hashlib, os
from profile_backend import System, ProfileError, VERSION
from kwin_backend import Backend
EFFECT='tracky_kwin_drag'
KEY=EFFECT+'Enabled'
PLUGIN=Path('/usr/lib/x86_64-linux-gnu/qt6/plugins/kwin/effects/plugins')/(EFFECT+'.so')
SHA='f3f9fa5227e780d1b6d15623a98cf8c4e74a58833facb60995953f890fd442c8'
ROOT=('TrackyDrag',)
PLUGINS=('Plugins',)

class DragSystem(System):
    def __init__(self): self.effect=EFFECT
    def compatible(self):
        try:
            if hashlib.sha256(PLUGIN.read_bytes()).hexdigest()!=SHA:return False,'Modul nicht verifiziert.'
            if self.run('kwin_wayland','--version').splitlines()[-1:]!=['kwin '+VERSION]:return False,'Andere KWin-Version.'
            info=self.dbus('/KWin','org.kde.KWin.supportInformation').splitlines()
            if not all(v in info for v in ('KWin version: '+VERSION,'Qt Version: 6.12.0','Operation Mode: Wayland')):return False,'Andere KDE-Sitzung.'
            if EFFECT not in self.effects():return False,'Modul noch nicht erkannt.'
            if 'tracky_kwin_drag_compat' in self.effects() and self.dbus('/Effects','org.kde.kwin.Effects.isEffectLoaded','tracky_kwin_drag_compat')=='true':return False,'Anderes Ziehmodul aktiv.'
            return True,'Drei-Finger-Modul verfügbar.'
        except (OSError,ProfileError):return False,'Drei-Finger-Modul nicht installiert.'
    def fixed(self):
        # Only the verified private library mapped by the actual running compositor.
        lib='/opt/tracky/libinput-1.31.3/libinput.so.10.13.0'
        try:
            if hashlib.sha256(Path(lib).read_bytes()).hexdigest()!='86c4318375ef84db3211686fc8ef4a35b17f66a5bdead42fab0b9a6d1de05f45':return False
            pids=self.run('pgrep','-u',str(os.getuid()),'-x','kwin_wayland').splitlines()
            if len(pids)!=1 or not pids[0].isdigit():return False
            return any(line.split()[-1]==lib for line in Path('/proc',pids[0],'maps').read_text().splitlines() if line.split())
        except (OSError,ProfileError):return False
    def load(self):
        if not self.loaded():
            if self.dbus('/Effects','org.kde.kwin.Effects.loadEffect',EFFECT)!='true' or not self.loaded():raise ProfileError('Drei-Finger-Modul nicht geladen.')

class Drag:
    def __init__(self,system=None,backend=None):self.s=system or DragSystem();self.b=backend or Backend()
    def pad(self):
        a=self.b.snapshot()
        if 'tapAndDrag' not in a.supported:raise ProfileError('Tipp-Ziehen nicht einstellbar.')
        d=[self.b.bus.read(n) for n in a.members]
        if any(x.get('tapFingerCount',0)<3 for x in d):raise ProfileError('Drei Finger werden nicht erkannt.')
        identity=hashlib.sha256(repr(sorted((x.get('vendor'),x.get('product'),x.get('name'),x.get('busType')) for x in d)).encode()).hexdigest()
        vals={a.values[n]['tapAndDrag'] for n in a.members}
        if len(vals)!=1:raise ProfileError('Uneinheitliche Tipp-Zieh-Einstellungen. Bitte zuerst angleichen.')
        return a,identity,vals.pop()
    def fixed(self):return getattr(self.s,"fixed",lambda:False)()
    def status(self):
        ok,msg=self.s.compatible()
        if not ok:return False,msg,False
        active=self.s.loaded()
        try:
            a,identity,old=self.pad()
            if active and self.fixed():msg='Drei-Finger-Ziehen aktiv. Beide Tipp-Funktionen bleiben unverändert.'
            elif active and old:msg='Altes Tipp-Ziehen ist aktiv; Drei-Finger-Ziehen kann dadurch blockiert sein.'
            elif active:msg='Drei-Finger-Ziehen aktiv. Tipp-Klick bleibt unverändert.'
        except Exception as e:msg=str(e)
        return True,msg,active
    def set_enabled(self,on):
        ok,msg=self.s.compatible()
        if not ok:raise ProfileError(msg)
        a,identity,prior=self.pad()
        was=self.s.loaded()
        old_id=self.s.read(ROOT,'Device')
        old_prior=self.s.read(ROOT,'PriorTapDrag')
        old_flag=self.s.read(PLUGINS,KEY)
        # On the confirmed fixed libinput, neither tap option needs mutation.
        if self.fixed() and old_prior is None:
            try:
                if on:self.s.load();self.s.write(PLUGINS,KEY,'true')
                else:self.s.write(PLUGINS,KEY,'false');self.s.unload()
                return
            except Exception:
                self.s.write(PLUGINS,KEY,old_flag)
                self.s.load() if was else self.s.unload()
                raise
        if on and was and not prior:return
        if not on and not was and old_flag!='true' and old_prior is None:return
        if old_prior is not None and (old_id!=identity or old_prior not in ('true','false')):
            raise ProfileError('Gesicherte Einstellung gehört zu einem anderen Trackpad. Keine Änderung.')
        try:
            if on:
                if old_prior is None:
                    self.s.write(ROOT,'Device',identity)
                    self.s.write(ROOT,'PriorTapDrag',str(prior).lower())
                self.s.load()
                self.b.apply(a,{'tapAndDrag':False})
                self.s.write(PLUGINS,KEY,'true')
                if not self.s.loaded():raise ProfileError('Modul nicht aktiv.')
            else:
                self.s.write(PLUGINS,KEY,'false')
                self.s.unload()
                if not prior and old_prior=='true':self.b.apply(a,{'tapAndDrag':True})
                self.s.write(ROOT,'PriorTapDrag',None)
                self.s.write(ROOT,'Device',None)
        except Exception as exc:
            errors=[]
            try:
                cur,cid,v=self.pad()
                if cid==identity and v!=prior:self.b.apply(cur,{'tapAndDrag':prior})
            except Exception:errors.append('Tipp-Ziehen')
            for g,k,v in [(ROOT,'Device',old_id),(ROOT,'PriorTapDrag',old_prior),(PLUGINS,KEY,old_flag)]:
                try:self.s.write(g,k,v)
                except Exception:errors.append(k)
            try:self.s.load() if was else self.s.unload()
            except Exception:errors.append('Modul')
            raise ProfileError('Änderung abgebrochen. '+('Bitte prüfen: '+', '.join(errors) if errors else 'Vorige Werte wiederhergestellt.')+' '+str(exc)) from exc

def ensure_drag(d):
    # Native KWin loads the saved flag on login. Never alter other device settings.
    if d.s.read(PLUGINS,KEY)!='true':return 'ausgeschaltet'
    ok,msg=d.s.compatible()
    if not ok:return msg
    if not d.s.loaded():d.s.load()
    return 'aktiv'
