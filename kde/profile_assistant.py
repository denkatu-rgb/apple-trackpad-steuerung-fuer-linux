# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only app inventory and conservative, evidence-labelled profile proposals."""
from dataclasses import dataclass
from pathlib import Path
import configparser,json,math,os,re
from profile_backend import WindowId,SAFE_ID
@dataclass(frozen=True)
class App:
    desktop: str
    name: str
    hint: str
@dataclass(frozen=True)
class Proposal:
    window: WindowId
    factor: float
    dynamic: bool
    fast: float
    ramp_ms: float
    reason: str
    confidence: str

def app_dirs():
    home=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))
    dirs=[home/'applications']
    dirs.extend(Path(x)/'applications' for x in os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share').split(':') if x)
    dirs.extend([Path.home()/'.local/share/flatpak/exports/share/applications',Path('/var/lib/flatpak/exports/share/applications'),Path('/var/lib/snapd/desktop/applications')])
    return tuple(dict.fromkeys(dirs))
def inventory(dirs=None):
    seen=set();rows=[]
    for base in dirs or app_dirs():
        if not base.is_dir():continue
        for path in sorted(base.glob('*.desktop')):
            desktop=path.stem
            if desktop in seen or not SAFE_ID.fullmatch(desktop):continue
            seen.add(desktop)
            parser=configparser.ConfigParser(interpolation=None,strict=False)
            try:
                parser.read(path,encoding='utf-8');e=parser['Desktop Entry']
                if e.get('Type')!='Application' or e.getboolean('Hidden',fallback=False) or e.getboolean('NoDisplay',fallback=False):continue
                only=set(e.get('OnlyShowIn','').strip(';').split(';'))-{''};notin=set(e.get('NotShowIn','').strip(';').split(';'))-{''}
                if only and not {'KDE','Plasma'}&only or {'KDE','Plasma'}&notin:continue
                cats=set(e.get('Categories','').split(';'))
                hint='Qt/KDE' if cats&{'Qt','KDE'} else 'GTK' if 'GTK' in cats else 'Unbekannt'
                name=e.get('Name[de]',e.get('Name',desktop)).strip()
                if not name or len(name)>200:continue
                rows.append(App(desktop,name,hint))
            except (OSError,ValueError,KeyError,configparser.Error):continue
    return tuple(sorted(rows,key=lambda a:a.name.casefold()))

def existing_profiles(path=None):
    """Own Tracky sections only; any entry, even an invalid one, is protected."""
    p=Path(path or Path.home()/'.config/kwinrc');out=set()
    try:
        for line in p.read_text(errors='replace').splitlines():
            m=re.fullmatch(r'\[TrackyScroll\]\[([A-Za-z0-9._-]{1,200})\](?:\[.*\])?',line.strip())
            if m:out.add(m[1])
    except OSError:pass
    return frozenset(out)

def list_factor(row_height,reference=4.0):
    """Measured Qt standard-list model: 3 lines per 10 logical input pixels."""
    if isinstance(row_height,bool) or not isinstance(row_height,(int,float)) or not math.isfinite(row_height) or not 12<=row_height<=100:return None
    if not isinstance(reference,(int,float)) or not math.isfinite(reference) or reference<=0:return None
    v=reference/(.3*row_height)
    return round(max(.25,min(1.,v)),2)

def proposal(window,*,existing=(),toolkit=None,row_height=None,reference=4.0,standard_list_confirmed=False):
    if window.desktop in existing or window.desktop in ('firefox','org.mozilla.firefox','tracky_kde.py','qemu'):return None
    # Verified by the user on this exact KDE/Qt version. No title or content matching.
    if window==WindowId('org.kde.dolphin','org.kde.dolphin') and toolkit=='Qt':
        return Proposal(window,.31,True,1.,1500.,'Dolphin direkt gemessen, sanfte Kurve bestätigt','gemessen')
    if window==WindowId('org.qt-project.qml6','org.qt-project.qml6') and toolkit=='Qt':
        return Proposal(window,.71,False,1.,1500.,'Qt Quick direkt gemessen','gemessen')
    if toolkit=='Qt' and standard_list_confirmed:
        factor=list_factor(row_height,reference)
        if factor is not None:return Proposal(window,factor,False,1.,1500.,f'Qt-Standardliste, Zeilenhöhe {row_height:.0f} px','Vorschlag')
    return None

class Baseline:
    def __init__(self,path=None):self.path=Path(path or Path.home()/'.config/tracky-kde/programme.json')
    def known(self):
        try:
            v=json.loads(self.path.read_text());ids=v['ids']
            if not isinstance(ids,list) or not all(isinstance(x,str) and SAFE_ID.fullmatch(x) for x in ids):return frozenset()
            return frozenset(ids)
        except (OSError,ValueError,TypeError,KeyError):return frozenset()
    def new(self,apps):return tuple(a for a in apps if a.desktop not in self.known())
    def mark(self,apps):
        # Explicit user action only; keep historical IDs even if temporarily uninstalled.
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_name(self.path.name+'.tmp')
        ids=sorted(self.known()|{a.desktop for a in apps})
        tmp.write_text(json.dumps({'ids':ids},indent=2));tmp.chmod(0o600);tmp.replace(self.path)
