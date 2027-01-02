# SPDX-License-Identifier: GPL-2.0-or-later
"""Compact explicit per-window profile UI, safe on unsupported KWin."""
import os,threading
from gi.repository import Gtk,GLib
from profile_backend import Profiles,ProfileError,WindowId
from assistant_pane import AssistantDialog
class ProfilePane(Gtk.Box):
    def __init__(self,profiles=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL,spacing=10)
        self.set_border_width(14);self.profiles=profiles or Profiles();self.window_id=None
        self.note=Gtk.Label(label='Programmbezogener Scrollausgleich',xalign=0);self.note.get_style_context().add_class('heading');self.pack_start(self.note,False,False,0)
        self.info=Gtk.Label(xalign=0);self.info.set_line_wrap(True);self.info.set_max_width_chars(55);self.pack_start(self.info,False,False,0)
        self.pick=Gtk.Button(label='Programmfenster auswählen');self.pick.connect('clicked',self.select);self.pack_start(self.pick,False,False,0)
        self.name=Gtk.Label(label='Kein Fenster ausgewählt',xalign=0);self.name.set_ellipsize(3);self.pack_start(self.name,False,False,0)
        self.factor=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,.25,4,.05)
        self.factor.set_value(1);self.factor.set_digits(2);self.factor.connect('format-value',lambda w,v:f'{v:.2f}×');self.pack_start(self.factor,False,False,0)
        self.dynamic=Gtk.CheckButton(label='Sanfte langsame Bewegungen');self.pack_start(self.dynamic,False,False,0);self.dynamic.set_tooltip_text('Langsame Gesten werden gedämpft, schnelle behalten das normale Tempo.')
        self.ramp_label=Gtk.Label(label='Sanfter Anlauf',xalign=0);self.pack_start(self.ramp_label,False,False,0)
        self.ramp=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,6,.1);self.ramp.set_digits(1);self.ramp.set_value(1.5);self.ramp.connect('format-value',lambda w,v:f'{v:.1f} s');self.pack_start(self.ramp,False,False,0)
        self.dynamic.connect('toggled',lambda *_:self.ramp.set_sensitive(self.ramp_allowed and self.dynamic.get_active()))
        self.ramp_allowed=False
        self.save=Gtk.Button(label='Scrollprofil speichern');self.save.get_style_context().add_class('suggested-action');self.save.connect('clicked',self.apply);self.pack_start(self.save,False,False,0)
        self.toggle=Gtk.Button(label='Scrollausgleich einschalten');self.toggle.connect('clicked',self.switch);self.pack_start(self.toggle,False,False,0)
        self.programs=Gtk.Button(label='Installierte Programme erkennen');self.programs.connect('clicked',lambda *_:AssistantDialog(self.get_toplevel()));self.pack_start(self.programs,False,False,0)
        self.refresh()
        if os.environ.get('TRACKY_PROFILE_DOLPHIN')=='1':self.selected(WindowId('org.kde.dolphin','org.kde.dolphin'),None)
    def refresh(self,message=None):
        try:ok,msg,active=self.profiles.status()
        except Exception as e:ok,msg,active=False,str(e),False
        self.active=active;self.pick.set_sensitive(ok);self.toggle.set_sensitive(ok)
        self.toggle.set_label('Scrollausgleich ausschalten' if active else 'Scrollausgleich einschalten')
        self.factor.set_sensitive(ok and self.window_id is not None)
        self.save.set_sensitive(ok and self.window_id is not None)
        try:curve=self.profiles.dynamic_available() if ok else False
        except Exception:curve=False
        self.dynamic.set_sensitive(curve and self.window_id is not None)
        try:self.ramp_allowed=self.profiles.ramp_available() if ok else False
        except Exception:self.ramp_allowed=False
        self.ramp.set_sensitive(self.ramp_allowed and self.window_id is not None and self.dynamic.get_active())
        self.ramp_label.set_sensitive(self.ramp_allowed)
        self.info.set_text(message or (('Aktiv' if active else 'Aus')+' · '+msg if ok else msg+' Native Einstellungen bleiben nutzbar.'))
    def select(self,*_):
        self.pick.set_sensitive(False);self.save.set_sensitive(False)
        self.info.set_text('Klicke jetzt das gewünschte Programmfenster an.')
        def worker():
            try:result=self.profiles.pick();error=None
            except Exception as e:result=None;error=str(e)
            GLib.idle_add(self.selected,result,error)
        threading.Thread(target=worker,daemon=True).start()
    def selected(self,result,error):
        if error:self.refresh(error);return False
        self.window_id=result;self.name.set_text(result.desktop)
        existing=self.profiles.read(result)
        # The measured factor is a suggestion only for the exact Qt Quick test app.
        factor=existing.factor if existing else .7 if result.desktop=='org.qt-project.qml6' and result.resource==result.desktop else 1.
        self.factor.set_value(factor);self.dynamic.set_active(existing.dynamic if existing else False);self.ramp.set_value(existing.ramp_ms/1000 if existing else 1.5)
        self.refresh('Bestehendes Profil eingelesen.' if existing else 'Vorschlag: Wert bei Bedarf ändern und speichern.')
        return False
    def apply(self,*_):
        if self.window_id is None:return
        try:
            dyn=self.dynamic.get_active() if self.profiles.dynamic_available() else None
            self.profiles.apply(self.window_id,self.factor.get_value(),self.active,dynamic=dyn,fast=max(1.,self.factor.get_value()),ramp_ms=self.ramp.get_value()*1000 if self.profiles.ramp_available() else None);self.refresh('Profil gespeichert. '+('Ausgleich aktiv.' if self.active else 'Ausgleich einschalten, um ihn anzuwenden.'))
        except Exception as e:self.refresh(str(e))
    def switch(self,*_):
        try:self.profiles.set_enabled(not self.active);self.refresh()
        except Exception as e:self.refresh(str(e))
