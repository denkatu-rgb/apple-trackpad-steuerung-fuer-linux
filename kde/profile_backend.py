# SPDX-License-Identifier: GPL-2.0-or-later
"""KDE profile control. Only the version-pinned Tracky effect and its own keys."""
import hashlib, math, re, subprocess
from dataclasses import dataclass
from pathlib import Path

EFFECT='tracky_kwin_scroll'
CURVE_EFFECT='tracky_kwin_scroll_curve'
RAMP_EFFECT='tracky_kwin_scroll_ramp'
RAMP_SHA256='1a6568c15a691f15dfa77641c42d03f018836b69d644686386bbb48e54f0a785'
EFFECTS=(EFFECT,CURVE_EFFECT,RAMP_EFFECT)
CURVE_SHA256='b6635fe05441bb1801ad0b4b8de022c7b8c133c1b96b5f8441c7f6abbf5a5f21'
VERSION='6.8.4'
PLUGIN=Path('/usr/lib/x86_64-linux-gnu/qt6/plugins/kwin/effects/plugins/tracky_kwin_scroll.so')
SHA256='3870eea3b7038fc9e6c0e6bcea916dc4be2d4afae42aba8948f54a2a944ccf0a'
SAFE_ID=re.compile(r'[A-Za-z0-9._-]{1,200}\Z')
class ProfileError(RuntimeError): pass
@dataclass(frozen=True)
class WindowId:
    desktop: str
    resource: str
    def __post_init__(self):
        if not SAFE_ID.fullmatch(self.desktop) or not SAFE_ID.fullmatch(self.resource):
            raise ProfileError('Dieses Fenster hat keine eindeutige unterstützte Programmkennung.')
@dataclass(frozen=True)
class Profile:
    window: WindowId
    factor: float
    dynamic: bool=False
    fast_factor: float=1.0
    ramp_ms: float=1500.

def validate_factor(factor):
    if isinstance(factor,bool) or not isinstance(factor,(int,float)) or not math.isfinite(factor) or not .25 <= factor <= 4:
        raise ProfileError('Faktor muss zwischen 0,25 und 4 liegen.')
    return float(factor)

def parse_window(text):
    # qdbus6 prints QVariantMap as key: value lines. Ignore titles/PID/geometry.
    allowed={'desktopFile','resourceClass','type'}
    values={}
    for line in text.splitlines():
        key,sep,value=line.partition(':')
        if sep and key.strip() in allowed:
            if key.strip() in values: raise ProfileError('Fensterkennung mehrdeutig.')
            values[key.strip()]=value.strip()
    if values.get('type') != '0':raise ProfileError('Bitte ein normales Programmfenster auswählen.')
    return WindowId(values.get('desktopFile',''),values.get('resourceClass',''))

class System:
    def __init__(self):self.effect=EFFECT
    def run(self,*args, timeout=5):
        try:return subprocess.run(args,capture_output=True,text=True,check=True,timeout=timeout).stdout.strip()
        except (OSError,subprocess.SubprocessError) as e:raise ProfileError('KDE-Aufruf fehlgeschlagen: '+args[0]) from e
    def compatible(self):
        v=self.run('kwin_wayland','--version')
        if v.splitlines()[-1:] != ['kwin '+VERSION]:return False, 'KWin '+VERSION+' wird benötigt.'
        running=self.dbus('/KWin','org.kde.KWin.supportInformation').splitlines()
        if 'KWin version: '+VERSION not in running or 'Qt Version: 6.12.0' not in running or 'Operation Mode: Wayland' not in running:
            return False,'Die laufende KDE-Sitzung ist noch nicht kompatibel.' 
        curve=PLUGIN.with_name(CURVE_EFFECT+'.so')
        ramp=PLUGIN.with_name(RAMP_EFFECT+'.so')
        self.effect=EFFECT
        try:
            if ramp.exists():
                if hashlib.sha256(ramp.read_bytes()).hexdigest()!=RAMP_SHA256:return False,'Anlaufmodul nicht verifiziert.'
                self.effect=RAMP_EFFECT
            elif curve.exists():
                if hashlib.sha256(curve.read_bytes()).hexdigest()!=CURVE_SHA256:return False,'Kurvenmodul nicht verifiziert.'
                self.effect=CURVE_EFFECT
            elif hashlib.sha256(PLUGIN.read_bytes()).hexdigest()!=SHA256:return False,'Modulversion nicht verifiziert.'
        except OSError:return False,'Tracky-KWin-Modul ist noch nicht installiert.'
        if self.effect not in self.effects():return False,'KWin erkennt das Modul nicht.'
        active=self.effects()
        if any(other!=self.effect and other in active and self.dbus('/Effects','org.kde.kwin.Effects.isEffectLoaded',other)=='true' for other in EFFECTS):
            return False,'Anderes Tracky-Modul bereits aktiv. Bitte zuerst ausschalten.'
        return True,'KWin-Anlaufmodul kompatibel.' if self.effect==RAMP_EFFECT else 'KWin-Kurvenmodul kompatibel.' if self.effect==CURVE_EFFECT else 'KWin-Modul kompatibel.'
    def dbus(self,path,method,*args,timeout=5):
        return self.run('qdbus6','org.kde.KWin',path,method,*args,timeout=timeout)
    def effects(self):return self.dbus('/Effects','org.kde.kwin.Effects.listOfEffects').splitlines()
    def loaded(self):return self.dbus('/Effects','org.kde.kwin.Effects.isEffectLoaded',self.effect)=='true'
    def read(self, groups, key):
        sentinel='__TRACKY_ABSENT_8F8583__'
        args=['kreadconfig6','--file','kwinrc']
        for g in groups:args+=['--group',g]
        out=self.run(*args,'--key',key,'--default',sentinel)
        return None if out==sentinel else out
    def write(self, groups, key, value):
        args=['kwriteconfig6','--file','kwinrc']
        for g in groups:args+=['--group',g]
        args+=['--key',key]
        if value is None:args+=['--delete']
        else:args+=[str(value)]
        self.run(*args)
        if self.read(groups,key)!=value:raise ProfileError('KDE-Konfiguration wurde nicht übernommen.')
    def reconfigure(self):self.dbus('/KWin','org.kde.KWin.reconfigure')
    def load(self):
        active=self.effects()
        if any(other!=self.effect and other in active and self.dbus('/Effects','org.kde.kwin.Effects.isEffectLoaded',other)=='true' for other in EFFECTS):raise ProfileError('Anderes Tracky-Modul bereits aktiv.')
        if self.loaded():return
        if self.dbus('/Effects','org.kde.kwin.Effects.loadEffect',self.effect)!='true' or not self.loaded():
            raise ProfileError('KWin konnte das Modul nicht laden.')
    def unload(self):
        if self.loaded():self.dbus('/Effects','org.kde.kwin.Effects.unloadEffect',self.effect)
        if self.loaded():raise ProfileError('KWin konnte das Modul nicht entladen.')
    def pick(self):
        return parse_window(self.dbus('/KWin','org.kde.KWin.queryWindowInfo',timeout=30))

class Profiles:
    ROOT=('TrackyScroll',)
    PLUGINS=('Plugins',)
    def __init__(self,system=None):self.s=system or System()
    def status(self):
        ok,msg=self.s.compatible()
        return ok,msg,ok and self.s.loaded() and self.s.read(self.ROOT,'Enabled')=='true'
    def require(self):
        ok,msg=self.s.compatible()
        if not ok:raise ProfileError(msg)
    def dynamic_available(self):
        return self.s.compatible()[0] and getattr(self.s,'effect',EFFECT) in (CURVE_EFFECT,RAMP_EFFECT)
    def ramp_available(self):
        return self.s.compatible()[0] and getattr(self.s,'effect',EFFECT)==RAMP_EFFECT
    def pick(self):
        self.require()
        return self.s.pick()
    def read(self,window):
        groups=self.ROOT+(window.desktop,)
        if self.s.read(groups,'ResourceClass')!=window.resource:return None
        value=self.s.read(groups,'VerticalFactor')
        if value is None:return None
        try:
            factor=validate_factor(float(value));dynamic=self.s.read(groups,'DynamicEnabled')=='true'
            fast=validate_factor(float(self.s.read(groups,'FastFactor') or max(1.,factor)))
            ramp=float(self.s.read(groups,'RampMs') or 1500.)
            if not math.isfinite(ramp) or not 0<=ramp<=6000:ramp=1500.
            return Profile(window,factor,dynamic and fast>=factor,fast,ramp)
        except (ValueError,ProfileError):return None
    def _transaction(self,changes,enabled):
        self.require()
        before=[(g,k,self.s.read(g,k)) for g,k,v in changes]
        was_loaded=self.s.loaded()
        try:
            for g,k,v in changes:self.s.write(g,k,v)
            self.s.reconfigure()
            if enabled:self.s.load()
            else:self.s.unload()
        except Exception as exc:
            errors=[]
            for g,k,v in reversed(before):
                try:self.s.write(g,k,v)
                except Exception:errors.append(k)
            try:
                self.s.reconfigure()
                self.s.load() if was_loaded else self.s.unload()
            except Exception:errors.append('Modulstatus')
            raise ProfileError('Änderung abgebrochen. '+('Bitte prüfen: '+', '.join(errors) if errors else 'Vorige Werte wiederhergestellt.')+' '+str(exc)) from exc
    def _switch_changes(self,enabled):
        effect=getattr(self.s,'effect',EFFECT)
        return [(self.ROOT,'Enabled',str(enabled).lower())]+[(self.PLUGINS,e+'Enabled',str(enabled and effect==e).lower()) for e in EFFECTS]
    def apply(self,window,factor,enabled,dynamic=None,fast=1.,ramp_ms=None):
        if not isinstance(window,WindowId) or type(enabled) is not bool:raise ProfileError('Ungültige Profildaten.')
        factor=validate_factor(factor)
        groups=self.ROOT+(window.desktop,)
        self.require()
        old_class=self.s.read(groups,'ResourceClass')
        if old_class is not None and old_class!=window.resource:raise ProfileError('Vorhandenes Profil gehört zu einer anderen Fensterkennung.')
        previous=self.read(window)
        changes=[(groups,'ResourceClass',window.resource),(groups,'VerticalFactor',format(factor,'.8g'))]
        if dynamic is not None:
            if type(dynamic) is not bool:raise ProfileError('Ungültiger Kurvenschalter.')
            if dynamic and not self.dynamic_available():raise ProfileError('Kurvenmodul nicht verfügbar.')
            fast=validate_factor(fast)
            if dynamic and fast<factor:raise ProfileError('Schneller Faktor muss mindestens so groß sein wie der langsame.')
            changes.extend([(groups,'DynamicEnabled',str(dynamic).lower()),(groups,'FastFactor',format(fast,'.8g'))])
        elif previous and previous.dynamic and factor>previous.fast_factor:
            raise ProfileError('Langsamer Faktor übersteigt den schnellen Faktor.')
        if ramp_ms is not None:
            if not self.ramp_available():raise ProfileError('Anlaufmodul nicht verfügbar.')
            if isinstance(ramp_ms,bool) or not isinstance(ramp_ms,(int,float)) or not math.isfinite(ramp_ms) or not 0<=ramp_ms<=6000:raise ProfileError('Anlauf muss zwischen 0 und 6 Sekunden liegen.')
            changes.append((groups,'RampMs',format(float(ramp_ms),'.8g')))
        self._transaction(changes+self._switch_changes(enabled),enabled)
    def set_enabled(self,enabled):
        if type(enabled) is not bool:raise ProfileError('Ungültiger Schalterwert.')
        self.require();self._transaction(self._switch_changes(enabled),enabled)
