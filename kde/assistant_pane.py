# SPDX-License-Identifier: GPL-2.0-or-later
"""Local programme inventory. No application is opened, adjusted or modified."""
from gi.repository import Gtk
from profile_assistant import inventory,existing_profiles,Baseline
class AssistantDialog(Gtk.Dialog):
    def __init__(self,parent):
        super().__init__(title='Tracky · Programmerkennung',transient_for=parent,modal=False)
        self.set_default_size(520,440);self.set_border_width(10)
        self.add_button('Schließen',Gtk.ResponseType.CLOSE);self.connect('response',lambda *_:self.destroy())
        outer=self.get_content_area();outer.set_spacing(10)
        self.info=Gtk.Label(xalign=0);self.info.set_line_wrap(True);outer.pack_start(self.info,False,False,0)
        self.store=Gtk.ListStore(str,str,str)
        tree=Gtk.TreeView(model=self.store)
        for i,col in enumerate(('Programm','Hinweis','Profil')):
            r=Gtk.CellRendererText();r.set_property('ellipsize',3)
            c=Gtk.TreeViewColumn(col,r,text=i);c.set_resizable(True);c.set_sort_column_id(i)
            if i==0:c.set_expand(True)
            tree.append_column(c)
        sc=Gtk.ScrolledWindow();sc.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC);sc.add(tree);outer.pack_start(sc,True,True,0)
        row=Gtk.Box(spacing=8);outer.pack_start(row,False,False,0)
        b=Gtk.Button(label='Neu einlesen');b.connect('clicked',lambda *_:self.refresh());row.pack_start(b,False,False,0)
        self.mark=Gtk.Button(label='Programme als bekannt merken');self.mark.connect('clicked',self.mark_seen);row.pack_end(self.mark,False,False,0)
        self.baseline=Baseline();self.refresh();self.show_all()
    def refresh(self):
        apps=inventory();self.apps=apps;known=self.baseline.known();profiles=existing_profiles();new=self.baseline.new(apps)
        self.store.clear()
        for app in apps:
            state='Referenz, unverändert' if app.desktop in ('firefox','org.mozilla.firefox') else 'Profil vorhanden' if app.desktop in profiles else 'Neu, noch nicht gemessen' if app.desktop not in known else 'Noch nicht gemessen'
            self.store.append((app.name,app.hint,state))
        self.info.set_text(f'{len(apps)} Programme gefunden · {len(new)} neu.\nDie Erkennung verändert keine bestehenden Profile. Qt/GTK ist vorerst ein Hinweis aus dem Programmeintrag.')
        self.mark.set_sensitive(bool(new))
    def mark_seen(self,*_):
        try:self.baseline.mark(self.apps);self.refresh()
        except OSError as e:self.info.set_text('Liste konnte nicht gespeichert werden: '+str(e))
