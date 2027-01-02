#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""First guarded KDE pressure test, no autostart."""
import time, gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,GLib
import pressure_control as pc

class TestWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title='Tracky KDE · Klickdruck testen')
        self.set_border_width(18);self.set_default_size(420,285);self.set_resizable(False)
        self.process=None;self.deadline=None;self.stopping=False;self.close_when_done=False
        self.last_sound=None;self.last_pressure=None
        b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);self.add(b)
        title=Gtk.Label();title.set_markup('<b>Klickdruck · Magic Trackpad 2</b>');title.set_xalign(0);b.pack_start(title,False,False,0)
        warn=Gtk.Label(label='Erster KDE-Test, maximal 2 Minuten. Logitech-Maus bereithalten. Beim Start bitte die Finger vom Trackpad nehmen.',xalign=0);warn.set_line_wrap(True);warn.set_max_width_chars(50);b.pack_start(warn,False,False,0)
        grid=Gtk.Grid(column_spacing=12,row_spacing=12);b.pack_start(grid,False,False,0)
        self.pressure=Gtk.ComboBoxText()
        for value,text in ((64,'Leicht'),(96,'Mittel'),(128,'Stark')):self.pressure.append(str(value),text)
        self.pressure.set_active_id('96')
        self.sound=Gtk.ComboBoxText()
        for value,text in ((0,'Aus'),(1,'Leise'),(2,'Normal')):self.sound.append(str(value),text)
        self.sound.set_active_id('0')
        for row,(label,w) in enumerate((('Klickdruck',self.pressure),('Klickgeräusch',self.sound))):
            grid.attach(Gtk.Label(label=label,xalign=0),0,row,1,1);grid.attach(w,1,row,1,1)
        self.status=Gtk.Label(label='Bereit. Normaler Hardwaremodus unverändert.',xalign=0);self.status.set_line_wrap(True);self.status.set_max_width_chars(50);b.pack_start(self.status,True,True,0)
        row=Gtk.Box(spacing=8);b.pack_end(row,False,False,0)
        self.start=Gtk.Button(label='Drucktest starten');self.start.get_style_context().add_class('suggested-action');row.pack_start(self.start,True,True,0)
        self.stop=Gtk.Button(label='Test beenden');self.stop.set_sensitive(False);row.pack_end(self.stop,True,True,0)
        self.start.connect('clicked',self.begin);self.stop.connect('clicked',self.end)
        self.connect('delete-event',self.on_close);GLib.timeout_add(300,self.poll)
        if not pc.available():self.status.set_text('Druckmodul nicht installiert.');self.start.set_sensitive(False)
    def begin(self,*_):
        if self.process is not None:return
        if pc.request('STATUS') or pc.auto_request('STATUS'):
            self.status.set_text('Ein Druckdienst läuft bereits. Test gesperrt.');return
        dialog=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK_CANCEL,text='Drucktest starten?')
        dialog.format_secondary_text('Die normale Klickverarbeitung des Trackpads wird testweise ersetzt. Die Logitech-Maus bleibt frei. Finger jetzt abheben; KDE fragt gegebenenfalls nach dem Passwort. Der Test endet automatisch nach 120 Sekunden.')
        result=dialog.run();dialog.destroy()
        if result!=Gtk.ResponseType.OK:return
        try:self.process=pc.start(int(self.pressure.get_active_id()))
        except Exception as e:self.status.set_text(str(e));return
        self.start.set_sensitive(False);self.stop.set_sensitive(False)
        self.status.set_text('Warte auf Freigabe und freien Sensor …')
        self.deadline=None;self.stopping=False;self.last_pressure=None;self.last_sound=None
    def end(self,*_):
        self.stopping=True;self.stop.set_sensitive(False)
        pc.request('STOP');self.status.set_text('Normalmodus wird wiederhergestellt …')
    def poll(self):
        if self.process is None:return True
        rc=self.process.poll()
        if rc is not None:
            err=self.process.communicate()[1].decode(errors='replace').strip()[:250];self.process=None
            self.start.set_sensitive(True);self.stop.set_sensitive(False);self.deadline=None
            self.status.set_text('Test beendet. Normalmodus wiederhergestellt.' if rc==0 else f'Test beendet: {err or "Abbruch"}. Falls nötig bitte Trackpad aus/einschalten.')
            if self.close_when_done:Gtk.main_quit()
            return True
        state=pc.request('STATUS')
        if not state:return True
        if self.stopping:
            pc.request('STOP');return True
        if self.deadline is None:
            self.deadline=time.monotonic()+120;self.stop.set_sensitive(True)
        remaining=max(0,int(self.deadline-time.monotonic()))
        if remaining<=0:self.end();return True
        desired=int(self.pressure.get_active_id());sound=int(self.sound.get_active_id())
        if state[1]!=desired:pc.request('SET '+str(desired))
        if self.last_sound!=sound:
            if pc.sound_request(sound) is not None:self.last_sound=sound
        self.status.set_text(f'Drucktest aktiv · {remaining} s. Bitte klicken, ziehen, scrollen.')
        return True
    def on_close(self,*_):
        if self.process is not None:
            self.close_when_done=True;self.end()
            return True
        Gtk.main_quit();return False

if __name__=='__main__':
    w=TestWindow();w.show_all();Gtk.main()
