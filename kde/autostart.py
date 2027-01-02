#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Silent login verification; never changes the user's enable flags or profiles."""
import time
from profile_backend import Profiles,EFFECT
from drag_backend import Drag,ensure_drag
def ensure(p):
    ok,message=p.s.compatible()
    if not ok:return 'nicht verfügbar: '+message
    effect=getattr(p.s,'effect',EFFECT)
    if p.s.read(p.ROOT,'Enabled')!='true' or p.s.read(p.PLUGINS,effect+'Enabled')!='true':
        return 'vom Nutzer ausgeschaltet'
    if p.s.loaded():return 'bereits aktiv'
    p.s.reconfigure()
    p.s.load()
    return 'aktiviert' if p.s.loaded() else 'nicht geladen'
def main():
    for _ in range(10):
        try:
            print('Tracky Autostart: '+ensure(Profiles()),flush=True)
            print('Tracky Drei-Finger-Autostart: '+ensure_drag(Drag()),flush=True)
            return
        except Exception:
            time.sleep(2)
    print('Tracky Autostart: KDE-Sitzung nicht bereit; keine Änderung.',flush=True)
if __name__=='__main__':main()
