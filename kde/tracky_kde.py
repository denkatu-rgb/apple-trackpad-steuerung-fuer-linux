#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tracky KDE preview. No writes on launch; explicit Apply only."""
import os
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, GLib
from kwin_backend import Backend, BackendError, FIELDS, equal
from pressure_pane import PressurePane
from profile_pane import ProfilePane
from drag_backend import Drag

LABELS={
'naturalScroll':'Natürliche Scrollrichtung','tapToClick':'Tippen zum Klicken',
'tapAndDrag':'Tippen und Ziehen','tapDragLock':'Ziehsperre',
'scrollTwoFinger':'Mit zwei Fingern scrollen',
'disableWhileTyping':'Beim Tippen auf der Tastatur deaktivieren',
'pointerAccelerationProfileAdaptive':'Zeigerbeschleunigung adaptiv',
}
class Window(Gtk.Window):
    def __init__(self,backend):
        super().__init__(title='Tracky · KDE Vorschau 0.8')
        self.backend=backend;self.snap=None;self.undo=None;self.loading=False
        self.controls={};self.changed=set()
        self.set_default_size(445,410);self.set_resizable(False);self.set_border_width(18)
        outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12); self.add(outer)
        title=Gtk.Label();title.set_markup('<span size="large" weight="bold">Tracky für KDE</span>');title.set_xalign(0);outer.pack_start(title,False,False,0)
        self.device=Gtk.Label(label='Trackpad wird gesucht …',xalign=0);self.device.set_line_wrap(True);outer.pack_start(self.device,False,False,0)
        notebook=Gtk.Notebook();outer.pack_start(notebook,True,True,0)
        pg=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);pg.set_border_width(14)
        notebook.append_page(pg,Gtk.Label(label='Zeiger & Scrollen'))
        self.scale(pg,'pointerAcceleration','Zeigergeschwindigkeit',-1,1,.02)
        self.check(pg,'pointerAccelerationProfileAdaptive')
        self.scale(pg,'scrollFactor','Scrolltempo',.25,4,.05)
        self.check(pg,'naturalScroll')
        pg=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=9);pg.set_border_width(14)
        notebook.append_page(pg,Gtk.Label(label='Tippen & Ziehen'))
        for key in ('tapToClick','tapAndDrag','tapDragLock','scrollTwoFinger','disableWhileTyping'):
            self.check(pg,key)
        self.drag=Drag(backend=self.backend); self.drag_active=False;self.drag_fixed=False
        self.dragbutton=Gtk.Button(label='Drei-Finger-Ziehen einschalten');self.dragbutton.connect('clicked',self.toggle_drag);pg.pack_start(self.dragbutton,False,False,0)
        self.draghint=Gtk.Label(xalign=0);self.draghint.set_line_wrap(True);self.draghint.set_max_width_chars(48);pg.pack_start(self.draghint,False,False,0)
        self.refresh_drag()
        self.pressure_pane=PressurePane();notebook.append_page(self.pressure_pane,Gtk.Label(label='Klickdruck'))
        self.profile_pane=ProfilePane();notebook.append_page(self.profile_pane,Gtk.Label(label='Profile'))
        self.status=Gtk.Label(xalign=0);self.status.set_line_wrap(True);self.status.set_max_width_chars(55);outer.pack_start(self.status,False,False,0)
        buttons=Gtk.Box(spacing=8);outer.pack_end(buttons,False,False,0)
        self.reload=Gtk.Button(label='Neu einlesen');self.reload.connect('clicked',lambda *_:self.refresh(True));buttons.pack_start(self.reload,False,False,0)
        self.back=Gtk.Button(label='Rückgängig');self.back.connect('clicked',self.revert);buttons.pack_start(self.back,False,False,0)
        self.save=Gtk.Button(label='Übernehmen');self.save.get_style_context().add_class('suggested-action');self.save.connect('clicked',self.apply);buttons.pack_end(self.save,False,False,0)
        self.refresh(True);GLib.timeout_add_seconds(3,self.poll)
        if os.environ.get("TRACKY_PROFILE_PREVIEW")=="1":notebook.set_current_page(3)
        if os.environ.get("TRACKY_DRAG_PREVIEW")=="1":notebook.set_current_page(1)
    def scale(self,box,key,label,lo,hi,step):
        row=Gtk.Box(spacing=8);row.pack_start(Gtk.Label(label=label,xalign=0),False,False,0);box.pack_start(row,False,False,0)
        s=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,lo,hi,step);s.set_digits(2);s.set_round_digits(-1);s.set_value_pos(Gtk.PositionType.RIGHT);s.set_hexpand(True)
        s.connect('format-value',lambda w,v: f'{1+(v+1)*4.5:.1f}' if key=='pointerAcceleration' else f'{v:.1f}×')
        box.pack_start(s,False,False,0);s.connect('value-changed',lambda *_:self.update(key));self.controls[key]=s
    def check(self,box,key):
        w=Gtk.CheckButton(label=LABELS[key]);box.pack_start(w,False,False,0);w.connect('toggled',lambda *_:self.update(key));self.controls[key]=w
    def val(self,k):
        w=self.controls[k];return float(w.get_value()) if isinstance(w,Gtk.Scale) else bool(w.get_active())
    def update(self,k):
        if self.loading or not self.snap or k not in self.snap.supported:return
        if isinstance(self.controls[k],Gtk.CheckButton):self.controls[k].set_inconsistent(False)
        if all(equal(self.val(k),self.snap.values[d][k]) for d in self.snap.members):self.changed.discard(k)
        else:self.changed.add(k)
        self.save.set_sensitive(bool(self.changed)); self.back.set_sensitive(bool(self.undo and not self.changed))
        self.status.set_text('Vorschau – erst Übernehmen ändert KDE.' if self.changed else 'Einstellungen synchron. Keine Änderungen offen.')
    def show_snapshot(self,s,message):
        self.loading=True;self.snap=s;self.changed.clear()
        mixed=[]
        for k,w in self.controls.items():
            supported=k in s.supported
            if supported:
                v=s.values[s.members[0]][k]
                if isinstance(w,Gtk.Scale):
                    adj=w.get_adjustment()
                    # Show existing unusual values without silently clipping them.
                    adj.set_lower(min(FIELDS[k][1],v));adj.set_upper(max(FIELDS[k][2],v));w.set_value(v)
                else:w.set_active(v)
                differs=not all(equal(v,s.values[d][k]) for d in s.members)
                if differs:mixed.append({'pointerAcceleration':'Zeigertempo','scrollFactor':'Scrolltempo'}.get(k,LABELS.get(k,k)))
                if isinstance(w,Gtk.CheckButton):w.set_inconsistent(differs)
                w.set_tooltip_text('Die beiden Schnittstellen haben unterschiedliche Werte. Erst bewusstes Verstellen gleicht sie an.' if differs else None)
            else:w.set_tooltip_text('Dieses Gerät unterstützt diese Funktion nicht.')
            w.set_sensitive(supported and not (k=='tapAndDrag' and self.drag_active and not self.drag_fixed))
        self.device.set_text(s.name+' · KDE Wayland')
        self.status.set_text(message+((" Abweichend: "+", ".join(mixed)+".") if mixed else ""));self.save.set_sensitive(False);self.back.set_sensitive(bool(self.undo));self.loading=False
    def refresh_drag(self):
        try:
            ok,msg,self.drag_active=self.drag.status();self.drag_fixed=self.drag.fixed()
            self.dragbutton.set_sensitive(ok)
            self.dragbutton.set_label('Drei-Finger-Ziehen ausschalten' if self.drag_active else 'Drei-Finger-Ziehen einschalten')
            self.draghint.set_text(('Drei-Finger-Ziehen aktiv. Tipp-Funktionen bleiben.' if self.drag_fixed else 'Doppeltippen-Ziehen pausiert; Tipp-Klick bleibt.') if self.drag_active else msg)
        except Exception as e:self.dragbutton.set_sensitive(False);self.draghint.set_text(str(e))
    def toggle_drag(self,*_):
        if self.changed:
            self.draghint.set_text('Bitte offene Einstellungen zuerst übernehmen oder neu einlesen.');return
        try:
            self.drag.set_enabled(not self.drag_active)
            self.refresh_drag()
            self.refresh()
        except Exception as e:self.draghint.set_text(str(e))
    def refresh(self,explicit=False):
        if explicit:self.refresh_drag()
        try:
            s=self.backend.snapshot()
            if self.undo:
                old,new=self.undo
                if (new.group,new.members,new.values)!=(s.group,s.members,s.values):self.undo=None
            self.show_snapshot(s,'KDE-Einstellungen eingelesen. Keine Änderungen.')
        except Exception as e:
            self.snap=None;self.undo=None;self.changed.clear()
            for w in self.controls.values():w.set_sensitive(False)
            self.save.set_sensitive(False);self.back.set_sensitive(False);self.device.set_text('Trackpad nicht verfügbar');self.status.set_text(str(e))
    def poll(self):
        if not self.changed:self.refresh()
        return True
    def apply(self,*_):
        if not self.snap or not self.changed:return
        old=self.snap
        try:
            new=self.backend.apply(old,{k:self.val(k) for k in self.changed})
            self.undo=(old,new);self.show_snapshot(new,'Übernommen und in KDE überprüft.')
        except Exception as e:self.status.set_text(str(e));self.save.set_sensitive(False)
    def revert(self,*_):
        if not self.undo:return
        old,new=self.undo
        try:
            out=self.backend.apply_values(new,{d:{k:old.values[d][k] for k in old.supported if not equal(old.values[d][k],new.values[d][k])} for d in old.members})
            self.undo=None;self.show_snapshot(out,'Vorige Einstellungen wiederhergestellt.')
        except Exception as e:self.status.set_text(str(e));self.back.set_sensitive(False)

def main():
    w=Window(Backend());w.connect('destroy',Gtk.main_quit);w.show_all();Gtk.main()
if __name__=='__main__':main()
