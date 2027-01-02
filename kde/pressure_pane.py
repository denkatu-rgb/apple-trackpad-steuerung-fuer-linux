# SPDX-License-Identifier: GPL-2.0-or-later
"""Compact control for explicitly started Tracky pressure mode."""
import subprocess,sys
from pathlib import Path
from gi.repository import Gtk,GLib
import pressure_control as pc

class PressurePane(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        self.set_border_width(14);self.loading=False;self.process=None
        self.pressure=Gtk.ComboBoxText()
        for value,text in ((64,'Leicht'),(96,'Mittel'),(128,'Stark')):self.pressure.append(str(value),text)
        self.pressure.set_active_id('96')
        self.sound=Gtk.ComboBoxText()
        for value,text in ((0,'Aus'),(1,'Leise'),(2,'Normal')):self.sound.append(str(value),text)
        self.sound.set_active_id('0')
        grid=Gtk.Grid(column_spacing=12,row_spacing=10);self.pack_start(grid,False,False,0)
        for row,(label,w) in enumerate((('Klickdruck',self.pressure),('Klickgeräusch',self.sound))):
            grid.attach(Gtk.Label(label=label,xalign=0),0,row,1,1);grid.attach(w,1,row,1,1)
        self.status=Gtk.Label(xalign=0);self.status.set_line_wrap(True);self.status.set_max_width_chars(50)
        self.pack_start(self.status,False,False,0)
        self.test=Gtk.Button(label='Drucktest öffnen');self.test.connect('clicked',self.open_test);self.pack_start(self.test,False,False,0)
        self.auto=Gtk.CheckButton(label='Druckautomatik aktiv');self.auto.connect('toggled',self.toggle);self.pack_start(self.auto,False,False,0)
        self.pressure.connect('changed',self.change);self.sound.connect('changed',self.change)
        self.refresh();GLib.timeout_add_seconds(1,self.refresh)
    def refresh(self):
        state=pc.auto_request('STATUS')
        self.loading=True
        if state is not None:
            enabled,value,health,actual=state
            self.auto.set_active(enabled);self.auto.set_sensitive(True)
            preset=str(value)
            if preset in ('64','96','128'):self.pressure.set_active_id(preset)
            sound=pc.sound_request(automatic=True)
            if sound:self.sound.set_active_id(str(sound[1]))
            self.pressure.set_sensitive(True);self.sound.set_sensitive(True)
            self.status.set_text({'active':'Aktiv · Druckautomatik läuft','off':'Aus · normaler Klickmodus','waiting':'Wartet auf Trackpad','starting':'Startet · Finger abheben','error':'Sicherheitsstopp · erneut verbinden'}[health])
            self.test.set_sensitive(not enabled)
        else:
            manual=pc.request('STATUS')
            self.auto.set_active(False);self.auto.set_sensitive(False)
            self.pressure.set_sensitive(bool(manual));self.sound.set_sensitive(bool(manual))
            self.test.set_sensitive(pc.available() and not manual and not (self.process and self.process.poll() is None))
            self.status.set_text('Drucktest aktiv. Testfenster beendet ihn automatisch.' if manual else 'Druckmodul bereit · Automatik noch nicht freigegeben.')
            if manual:
                if manual[1] in (64,96,128):self.pressure.set_active_id(str(manual[1]))
                sound=pc.sound_request()
                if sound:self.sound.set_active_id(str(sound[1]))
        self.loading=False;return True
    def open_test(self,*_):
        if self.process and self.process.poll() is None:return
        if pc.request('STATUS') or pc.auto_request('STATUS'):return
        self.process=subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('pressure_test.py'))],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.test.set_sensitive(False)
    def change(self,*_):
        if self.loading:return
        v=self.pressure.get_active_id();sound=self.sound.get_active_id()
        if v is None or sound is None:return
        if pc.auto_request('STATUS') is not None:
            pc.auto_request('SET '+v);pc.sound_request(int(sound),automatic=True)
        elif pc.request('STATUS') is not None:
            pc.request('SET '+v);pc.sound_request(int(sound))
        self.refresh()
    def toggle(self,w):
        if self.loading:return
        if pc.auto_request('STATUS') is None:self.refresh();return
        if w.get_active():
            dialog=Gtk.MessageDialog(modal=True,transient_for=self.get_toplevel(),message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK_CANCEL,text='Druckautomatik dauerhaft einschalten?')
            dialog.format_secondary_text('Die Klicksteuerung wird beim Anmelden und Wiederverbinden automatisch aktiviert. Halte eine zweite Maus bereit.')
            accepted=dialog.run()==Gtk.ResponseType.OK;dialog.destroy()
            if accepted:pc.auto_request('ON')
        else:pc.auto_request('OFF')
        self.refresh()
