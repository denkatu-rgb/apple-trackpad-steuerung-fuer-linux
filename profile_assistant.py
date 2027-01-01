# SPDX-License-Identifier: GPL-2.0-or-later
"""Local desktop inventory and transparent, unmeasured group suggestions.

No window title, app content, history, file or screen is accessed by the scan.
Nothing starts or modifies other apps. Only explicit application of selected
suggestions writes the existing relative profile settings, via the caller.
"""
from dataclasses import dataclass
from statistics import median
from scroll_preferences import app_id, validate_profiles
from slider_guard import protect_scale
from elastic_scroll import ElasticScroll
from inventory_baseline import known_ids, new_entries, remember_ids, count_text, KEY_INITIALIZED, KEY_ENABLED
from gi.repository import Pango

GROUPS = {
    "gecko": ("Firefox / Gecko-Browser", "Browser mit eigenen Scroll- und Ausrollfunktionen; diese bleiben unverändert."),
    "chromium": ("Chromium-basierte Browser", "Browser-Verhalten kann je nach Version und Wayland-Modus abweichen."),
    "browser": ("Weitere Browser", "Browser-Kategorie, keine Aussage über interne Scroll-Physik."),
    "files": ("Dateimanager", "Verschiedene Ordneransichten können unterschiedlich scrollen."),
    "gtk": ("GNOME / GTK", "Desktop-Metadaten weisen auf GNOME oder GTK hin; tatsächliche Laufzeit nicht gemessen."),
    "qt": ("KDE / Qt", "Desktop-Metadaten weisen auf KDE oder Qt hin; tatsächliche Laufzeit nicht gemessen."),
    "office": ("Büro / Dokumente", "Office-Anwendungen und Dokumentbetrachter, teils unterschiedliche Ansichtsmodi."),
    "development": ("Editoren / Entwicklung", "Text- und Entwicklungsprogramme haben teilweise eigene Scrollfunktionen."),
    "other": ("Weitere Anwendungen", "Kein eindeutiges Gruppenmerkmal; globales Grundtempo als sicherer Ausgangspunkt."),
}
GECKO = frozenset(("firefox","firefox-esr","org.mozilla.firefox","org.mozilla.fireforesr",
    "zen","app.zen_browser.zen","one.ablaze.floorp","floorp"))
CHROMIUM = frozenset(("brave-browser","brave-browser-stable","brave","brave-origin","com.brave.browser","com.brave.origin",
    "chromium","chromium-browser","org.chromium.chromium","google-chrome","google-chrome-stable","com.google.chrome",
    "microsoft-edge","microsoft-edge-stable","com.microsoft.edge","vivaldi","vivaldi-stable","com.vivaldi.vivaldi",
    "opera","com.opera.opera"))
FILES = frozenset(("org.gnome.nautilus","nautilus","org.kde.dolphin","dolphin","thunar","org.xfce.thunar","nemo","caja","pcmanfm","pcmanfm-qt"))

@dataclass(frozen=True)
class DesktopEntry:
    ident: str
    name: str
    group: str

@dataclass(frozen=True)
class GroupPlan:
    group: str
    existing: tuple
    pending: tuple
    suggested: tuple
    reasoning: str
    uncertain: tuple = ()
    recommended: bool = False

def classify(ident,categories):
    categories = frozenset(x.strip().casefold() for x in categories if isinstance(x,str))
    if ident in GECKO:
        return "gecko"
    if ident in CHROMIUM:
        return "chromium"
    if "webbrowser" in categories:
        return "browser"
    if ident in FILES or "filemanager" in categories:
        return "files"
    # Office + development are more useful groups than a toolkit tag.
    if categories.intersection(("office","wordprocessor","spreadsheet","presentation","viewer","dictionary")):
        return "office"
    if categories.intersection(("development","texteditor","ide")):
        return "development"
    if categories.intersection(("gnome","gtk")):
        return "gtk"
    if categories.intersection(("kde","qt")):
        return "qt"
    return "other"

def inventory(appinfos):
    """Use only the authorized GIO desktop metadata surface."""
    entries={}
    for info in appinfos:
        try:
            if not info.should_show():
                continue
            ident=app_id(info.get_id())
            # No executable commands, paths or additional desktop properties.
            name=info.get_display_name() or ident
            category_text=info.get_categories() if hasattr(info,"get_categories") else ""
            categories=(category_text or "").split(";")
        except (ValueError,TypeError,AttributeError,RuntimeError):
            continue
        if not isinstance(name,str):
            name=ident
        # Labels only: no markup, execution, or interpretation of metadata.
        name=" ".join(name.split())[:180] or ident
        entry=DesktopEntry(ident,name,classify(ident,categories))
        prior=entries.get(ident)
        if prior is None or (entry.name.casefold(),entry.group)<(prior.name.casefold(),prior.group):
            entries[ident]=entry
    return tuple(sorted(entries.values(), key=lambda e:(e.name.casefold(),e.ident)))

def checked_existing(profiles):
    checked=validate_profiles(profiles)
    # Do not silently normalize an existing settings record on the user's behalf.
    if set(checked)!=set(profiles):
        raise ValueError("Bestehende Profil-IDs sind nicht kanonisch. Assistent ändert nichts.")
    return checked

def plan_groups(entries, profiles, review_ids=None):
    profiles=checked_existing(profiles)
    review=None if review_ids is None else frozenset(review_ids)
    plans=[]
    for group in GROUPS:
        matched=[entry for entry in entries if entry.group==group]
        reviewed=[entry for entry in matched if review is None or entry.ident in review]
        if not reviewed:
            continue
        # Older apps of the same group remain useful reference sources,
        # but are never pending proposals in a new-program scan.
        existing=tuple((entry,profiles[entry.ident]) for entry in matched if entry.ident in profiles)
        # A desktop filename can legitimately yield a stem ending in
        # .desktop. Our legacy profile-ID validator would strip again and
        # potentially target a different window. Keep it in inventory, but
        # do not propose an automatic runtime profile for that ambiguous ID.
        uncertain=tuple(entry for entry in reviewed if entry.ident not in profiles and app_id(entry.ident)!=entry.ident)
        pending=tuple(entry for entry in reviewed if entry.ident not in profiles and app_id(entry.ident)==entry.ident)
        # Existing profile factors are user-approved but are not measurements.
        # Offer a robust central estimate only for closely aligned references.
        # Do not silently use heterogeneous categories or divergent factors.
        suggested=(1.,1.)
        recommended=False
        narrow=group in ("gecko","chromium")
        if group in ("other","browser"):
            reasoning="Zu unterschiedliche oder unbekannte Programme. Globales Grundtempo; Faktor auf Wunsch wählen."
        elif not existing:
            reasoning="Noch keine Gruppenreferenz. Globales Grundtempo; keine Messung."
        elif len(existing)==1 and not narrow:
            reasoning="Nur ein Profil in einer breiten Gruppe. Globales Grundtempo, bis weitere Referenzen vorliegen."
        else:
            horizontal=[pair[0] for _,pair in existing]
            vertical=[pair[1] for _,pair in existing]
            close=all(max(values)/min(values)<=1.15+1e-9 for values in (horizontal,vertical))
            if close:
                suggested=tuple(round(median(values),3) for values in (horizontal,vertical))
                recommended=narrow and suggested!=(1.,1.)
                reasoning=(f"Ähnliche vorhandene Profile ({len(existing)}); Mittelwert der mittleren Werte. Nicht gemessen."
                           if len(existing)>1 else "Vorhandenes Profil derselben Browserfamilie. Nicht gemessen.")
            else:
                reasoning="Vorhandene Profile unterscheiden sich. Globales Grundtempo; Referenz bei Bedarf auswählen."
        plans.append(GroupPlan(group,existing,pending,suggested,reasoning,uncertain,recommended))
    return tuple(plans)

def merge_selected(latest_profiles, plans, choices):
    """choices: group -> (horizontal, vertical, selected_ids). Never overwrite."""
    latest=checked_existing(latest_profiles)
    result=dict(latest)
    additions=0
    kept=0
    for plan in plans:
        if plan.group not in choices:
            continue
        horizontal,vertical,selected=choices[plan.group]
        if isinstance(selected,str):
            raise ValueError("Ungültige Programmauswahl.")
        pending={entry.ident for entry in plan.pending}
        selected=set(selected)
        if not selected <= pending:
            raise ValueError("Auswahl enthält ein vorhandenes oder unbekanntes Programm.")
        # Validate even selected values are neutral. Avoid an explicit 1.0
        # override so these apps keep inheriting the global settings.
        checked_pair=next(iter(validate_profiles({"tracky-validation":(horizontal,vertical)}).values()))
        if abs(checked_pair[0]-1.)<1e-6 and abs(checked_pair[1]-1.)<1e-6:
            continue
        for ident in sorted(selected):
            if ident in latest:
                kept+=1
                continue
            if len(result)>=250:
                raise ValueError("Zu viele neue Profile (höchstens 250 insgesamt). Bitte Gruppen abwählen.")
            result[ident]=checked_pair
            additions+=1
    return result,additions,kept

def filtered_inventory(entries,query):
    query=query.casefold().strip()
    return tuple(e for e in entries if query in (e.name+" "+e.ident+" "+GROUPS[e.group][0]).casefold())

class InventoryViewer:
    """Explicit, one-shot, read-only view. No monitor, launches or profile writes."""
    def __init__(self,Gtk,Gio,GLib,settings,local,parent,provider=None,on_view=None):
        self.Gtk,self.Gio,self.GLib=Gtk,Gio,GLib
        self.settings,self.local=settings,local
        self.provider=provider or Gio.AppInfo.get_all
        self.on_view=on_view
        self.entries=()
        self.window=Gtk.Window(title="Alle erfassten Programme",transient_for=parent,modal=True,default_width=500,default_height=430)
        self.window.set_destroy_with_parent(True)
        root=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8)
        for side in ("top","bottom","start","end"):
            getattr(root,"set_margin_"+side)(12)
        self.window.set_child(root)
        root.append(Gtk.Label(label="Nur Übersicht der lokalen Programmstarter. Keine Messung, keine Änderungen, kein Programmstart.",xalign=0,wrap=True))
        self.search=Gtk.SearchEntry(placeholder_text="Name, Gruppe oder Programm-ID suchen")
        self.search.connect("search-changed",self.render)
        root.append(self.search)
        self.status=Gtk.Label(xalign=0,wrap=True)
        root.append(self.status)
        self.rows=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
        root.append(ElasticScroll(self.rows,self.local).outer)
        controls=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=6)
        refresh=Gtk.Button(label="Liste aktualisieren")
        refresh.connect("clicked",self.scan)
        close=Gtk.Button(label="Schließen",hexpand=True,halign=Gtk.Align.END)
        close.connect("clicked",lambda *_:self.window.close())
        controls.append(refresh);controls.append(close);root.append(controls)

    def present(self):
        self.window.present()

    def scan(self,*_):
        try:
            self.entries=inventory(self.provider())
            if self.on_view:
                self.on_view(self.entries)
            self.render()
        except (ValueError,TypeError,OSError,RuntimeError,self.GLib.Error) as error:
            self.status.set_text("Erfassung nicht möglich: "+str(error))

    def render(self,*_):
        Gtk=self.Gtk
        while self.rows.get_first_child():
            self.rows.remove(self.rows.get_first_child())
        profiles=self.settings.get_value("app-factors").unpack()
        known=known_ids(self.local)
        visible=filtered_inventory(self.entries,self.search.get_text())
        self.status.set_text(count_text(self.entries,known)+f" · {len(visible)} angezeigt")
        for entry in visible:
            frame=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=2)
            name=Gtk.Label(label=entry.name,xalign=0,wrap=True,wrap_mode=Pango.WrapMode.WORD_CHAR)
            name.add_css_class("heading")
            frame.append(name)
            state="Eigenes Profil vorhanden" if entry.ident in profiles else "Übernimmt global"
            if app_id(entry.ident)!=entry.ident and entry.ident not in profiles:
                state+=" · uneindeutige Profil-ID"
            known_text="Bekannt" if entry.ident in known else "Noch nicht gemerkt"
            detail=Gtk.Label(label=GROUPS[entry.group][0]+" · "+state+" · "+known_text,xalign=0,wrap=True,wrap_mode=Pango.WrapMode.WORD_CHAR)
            detail.add_css_class("dim-label")
            frame.append(detail)
            frame.set_tooltip_text(entry.ident)
            self.rows.append(frame)
            self.rows.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))

class ProfileAssistant:
    """Interactive review sheet; scan builds only proposals until Apply."""
    def __init__(self,Gtk,Gio,GLib,settings,local,parent,writer,provider=None,review_all=False):
        self.Gtk,self.Gio,self.GLib=Gtk,Gio,GLib
        self.review_all=review_all
        self.settings,self.local,self.writer=settings,local,writer
        self.provider=provider or Gio.AppInfo.get_all
        self.window=Gtk.Window(title="Automatische Grundeinstellung · Vorschläge",
                               transient_for=parent,modal=True,default_width=500,default_height=430)
        self.window.set_destroy_with_parent(True)
        root=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8)
        for side in ("top","bottom","start","end"):
            getattr(root,"set_margin_"+side)(12)
        self.window.set_child(root)
        note=Gtk.Label(label="Tracky gleicht neue Programme mit ähnlichen vorhandenen Profilen ab. Die Vorschläge werden erst mit deiner Bestätigung übernommen. Noch keine Messung.",xalign=0,wrap=True)
        root.append(note)
        scan_row=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8)
        self.scan_button=Gtk.Button(label="Programme jetzt erfassen",hexpand=True)
        self.scan_button.connect("clicked",self.start_scan)
        self.spinner=Gtk.Spinner()
        scan_row.append(self.scan_button);scan_row.append(self.spinner)
        root.append(scan_row)
        self.status=Gtk.Label(label="Noch keine Inventur. Bestehende Profile bleiben erhalten.",xalign=0,wrap=True)
        self.status.add_css_class("dim-label")
        root.append(self.status)
        self.rows=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=7)
        root.append(ElasticScroll(self.rows,self.local).outer)
        self.summary=Gtk.Label(xalign=0,wrap=True)
        root.append(self.summary)
        self.remember=Gtk.Button(label="Inventur merken (keine Scrollwerte ändern)")
        self.remember.set_sensitive(False)
        self.remember.connect("clicked",self.remember_reviewed)
        root.append(self.remember)
        buttons=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8)
        close=Gtk.Button(label="Schließen")
        close.connect("clicked",lambda *_:self.window.close())
        self.apply=Gtk.Button(label="Vorschläge übernehmen",hexpand=True)
        self.apply.add_css_class("suggested-action")
        self.apply.set_sensitive(False)
        self.apply.connect("clicked",self.apply_selected)
        buttons.append(close);buttons.append(self.apply)
        root.append(buttons)
        self.plans=()
        self.controls={}
        self.scan_pending=0
        self.applied=False
        self.review_ids=()
        self.initial_mode=True
        self.window.connect("close-request",self.on_close)

    def present(self):
        self.window.present()

    def on_close(self,*_):
        if self.scan_pending:
            self.GLib.source_remove(self.scan_pending)
            self.scan_pending=0
        return False

    def current(self):
        return self.settings.get_value("app-factors").unpack()

    def note(self,box,text):
        label=self.Gtk.Label(label=text,xalign=0,wrap=True,wrap_mode=Pango.WrapMode.WORD_CHAR)
        label.add_css_class("dim-label")
        box.append(label)
        return label

    def start_scan(self,*_):
        if not self.local.get_boolean("profile-assistant-enabled"):
            self.status.set_text("Profilassistent ist ausgeschaltet.")
            return
        if self.scan_pending:
            return
        self.spinner.start()
        self.scan_button.set_sensitive(False)
        self.apply.set_sensitive(False)
        self.remember.set_sensitive(False)
        self.review_ids=()
        self.status.set_text("Lokale Programmstarter werden erfasst. Bitte kurz warten …")
        self.summary.set_text("")
        self.scan_pending=self.GLib.timeout_add(60,self.finish_scan)

    def finish_scan(self):
        self.scan_pending=0
        self.spinner.stop()
        self.scan_button.set_sensitive(True)
        self.scan_button.set_label("Erneut erfassen")
        try:
            if not self.local.get_boolean("profile-assistant-enabled"):
                raise ValueError("Profilassistent ist ausgeschaltet.")
            entries=inventory(self.provider())
            self.initial_mode=not self.local.get_boolean(KEY_INITIALIZED)
            review=entries if self.initial_mode or self.review_all else new_entries(entries,known_ids(self.local))
            self.review_ids=tuple(entry.ident for entry in review)
            current=self.current()
            self.plans=plan_groups(entries,current,self.review_ids)
            self.controls={}
            self.applied=False
            self.rows.set_sensitive(True)
            while self.rows.get_first_child():
                self.rows.remove(self.rows.get_first_child())
            for plan in self.plans:
                self.build_group(plan)
            n_existing=sum(ident in current for ident in self.review_ids)
            if self.initial_mode:
                self.status.set_text(f"{len(review)} Programmstarter erfasst · {n_existing} bestehende Profile erkannt. Keine Fenster gemessen. Erstinventur merken, auch wenn du keine Vorschläge übernimmst.")
                self.remember.set_label("Erstinventur merken (auch ohne neue Profile)")
            elif self.review_all:
                self.status.set_text(f"{len(review)} Programmstarter erneut geprüft · {n_existing} Profile bleiben unverändert. Keine Fenster gemessen.")
                self.remember.set_label("Geprüfte Programme merken")
            else:
                self.status.set_text(f"{len(review)} neue Programmstarter erfasst · {n_existing} davon bestehende Profile. Keine Fenster gemessen.")
                self.remember.set_label("Geprüfte neue Programme merken")
            self.remember.set_sensitive(bool(self.review_ids))
            self.refresh_count()
        except (OSError,ValueError,TypeError,RuntimeError,self.GLib.Error) as error:
            self.apply.set_sensitive(False)
            self.remember.set_sensitive(False)
            self.review_ids=()
            self.applied=True
            self.status.set_text("Erfassung nicht möglich: "+str(error))
        return self.GLib.SOURCE_REMOVE

    def slider(self,box,label,initial):
        row=self.Gtk.Box(orientation=self.Gtk.Orientation.HORIZONTAL,spacing=6)
        row.append(self.Gtk.Label(label=label,xalign=0))
        scale=self.Gtk.Scale.new_with_range(self.Gtk.Orientation.HORIZONTAL,.1,3.,.05)
        protect_scale(scale)
        scale.set_value(initial)
        scale.set_draw_value(False)
        scale.set_hexpand(True)
        value=self.Gtk.Label(label=f"{initial:.2f}×")
        value.set_width_chars(6)
        scale.connect("value-changed",lambda w:(value.set_text(f"{w.get_value():.2f}×"),self.refresh_count()))
        row.append(scale);row.append(value);box.append(row)
        return scale

    def build_group(self,plan):
        Gtk=self.Gtk
        title,description=GROUPS[plan.group]
        header=Gtk.Expander(label=f"{title} · {len(plan.pending)} Vorschläge / {len(plan.existing)} Referenzen",expanded=False)
        self.rows.append(header)
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
        box.set_margin_start(10);box.set_margin_end(6)
        header.set_child(box)
        self.note(box,description)
        self.note(box,plan.reasoning)
        if plan.existing:
            self.note(box,"Vorhandene Referenzen (bleiben erhalten): "+", ".join(f"{e.name} [{x:.2f}× / {y:.2f}×]" for e,(x,y) in plan.existing))
        if plan.uncertain:
            self.note(box,"Unklare Desktop-ID (kein automatischer Profilvorschlag): "+", ".join(e.name for e in plan.uncertain))
        if not plan.pending:
            return
        select=Gtk.CheckButton(label="Alle neuen Programme dieser Gruppe auswählen")
        # Only recognized browser families may be preselected; broad
        # toolkit/category references require explicit selection.
        select.set_active(plan.recommended)
        box.append(select)
        options=Gtk.Expander(label="Referenz und Feinabstimmung",expanded=False)
        details=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5)
        options.set_child(details)
        box.append(options)
        if plan.existing:
            names=["Automatischer Vorschlag","Globales Grundtempo"]+[entry.name for entry,_ in plan.existing]
            reference=Gtk.DropDown.new_from_strings(names)
            details.append(Gtk.Label(label="Vorhandenes Referenzprofil wählen",xalign=0))
            details.append(reference)
        horizontal=self.slider(details,"Horizontal",plan.suggested[0])
        vertical=self.slider(details,"Vertikal",plan.suggested[1])
        if plan.existing:
            def use_reference(widget,*_):
                index=widget.get_selected()
                if index==0:pair=plan.suggested
                elif index==1:pair=(1.,1.)
                elif 2<=index<len(plan.existing)+2:pair=plan.existing[index-2][1]
                else:return
                horizontal.set_value(pair[0]);vertical.set_value(pair[1])
            reference.connect("notify::selected",use_reference)
        self.note(details,"1,00× übernimmt das globale Grundtempo. Andere Faktoren sind ungemessene Gruppenvorschläge.")
        list_box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=3)
        box.append(list_box)
        entries={}
        syncing=[False]
        for entry in plan.pending:
            toggle=Gtk.CheckButton(active=select.get_active())
            caption=Gtk.Label(label=entry.name,xalign=0,wrap=True,wrap_mode=Pango.WrapMode.WORD_CHAR,
                              ellipsize=Pango.EllipsizeMode.END,max_width_chars=34)
            toggle.set_child(caption)
            toggle.set_tooltip_text(entry.name+" · "+entry.ident)
            list_box.append(toggle);entries[entry.ident]=toggle
        def select_all(*_):
            if syncing[0]:
                return
            syncing[0]=True
            try:
                select.set_inconsistent(False)
                for toggle in entries.values():
                    toggle.set_active(select.get_active())
            finally:
                syncing[0]=False
            self.refresh_count()
        def individual_changed(*_):
            if syncing[0]:
                return
            syncing[0]=True
            try:
                count=sum(w.get_active() for w in entries.values())
                select.set_active(count==len(entries))
                select.set_inconsistent(0<count<len(entries))
            finally:
                syncing[0]=False
            self.refresh_count()
        select.connect("toggled",select_all)
        for toggle in entries.values():
            toggle.connect("toggled",individual_changed)
        self.controls[plan.group]=(horizontal,vertical,entries)

    def choices(self):
        return {key:(horizontal.get_value(),vertical.get_value(),
                    tuple(ident for ident,control in entries.items() if control.get_active()))
                for key,(horizontal,vertical,entries) in self.controls.items()}

    def refresh_count(self,*_):
        if self.scan_pending or self.applied:
            return
        try:
            _,count,kept=merge_selected(self.current(),self.plans,self.choices())
            self.summary.set_text(("1 neues relatives Profil" if count==1 else f"{count} neue relative Profile")+" vorgeschlagen. Details nach Wunsch aufklappen. Bestehende Werte unverändert.")
            self.apply.set_sensitive(count>0 and self.local.get_boolean("profile-assistant-enabled"))
        except (ValueError,TypeError) as error:
            self.summary.set_text(str(error))
            self.apply.set_sensitive(False)

    def remember_reviewed(self,*_):
        if self.scan_pending or not self.review_ids or not self.local.get_boolean(KEY_ENABLED):
            return
        try:
            count=remember_ids(self.local,self.review_ids,initialize=self.initial_mode)
            self.Gio.Settings.sync()
            self.remember.set_label("Inventur gemerkt")
            self.remember.set_sensitive(False)
            self.status.set_text(f"{count} Programm-IDs gemerkt. Keine Scrollwerte dadurch geändert. Künftig nur neue Programme anbieten.")
        except (ValueError,TypeError,self.GLib.Error) as error:
            self.status.set_text("Inventur nicht gemerkt: "+str(error))

    def apply_selected(self,*_):
        if self.applied or not self.local.get_boolean("profile-assistant-enabled"):
            return
        try:
            # Re-read at the instant of explicit acceptance. Newly existing
            # manual profiles always win over the staged suggestion.
            choices=self.choices()
            merged,count,kept=merge_selected(self.current(),self.plans,choices)
            if not count:
                self.status.set_text("Keine neuen Profile. Globale und bestehende Werte bleiben unverändert.")
                self.apply.set_sensitive(False)
                return
            if not self.writer(self.settings,"app-factors",self.GLib.Variant("a{s(dd)}",merged),"Gruppenprofile"):
                raise ValueError("Vorschläge konnten nicht gespeichert werden.")
            self.Gio.Settings.sync()
            self.applied=True
            self.apply.set_sensitive(False)
            self.rows.set_sensitive(False)
            self.summary.set_text(("1 neues Profil" if count==1 else f"{count} neue Profile")+f" übernommen · {kept} zwischenzeitlich vorhandene nicht überschrieben.")
            message="Übernommen. Ungemessene Startwerte; bei Bedarf manuell nachstellen. Rückgängig in Tracky möglich."
            if self.local.get_boolean(KEY_INITIALIZED):
                # The explicit application confirms these individual new IDs.
                selected={ident for x,y,ids in choices.values()
                          if abs(x-1.)>1e-6 or abs(y-1.)>1e-6 for ident in ids}
                try:
                    remembered=remember_ids(self.local,selected)
                    message+=f" {remembered} bearbeitete Programm-IDs gemerkt."
                except (ValueError,TypeError,self.GLib.Error) as error:
                    message+=" Profile gespeichert; Inventar noch nicht gemerkt: "+str(error)
            else:
                message+=" Bitte Erstinventur ausdrücklich merken, damit nur neue Programme angeboten werden."
            self.status.set_text(message)
        except (ValueError,TypeError,self.GLib.Error) as error:
            self.status.set_text("Nichts übernommen: "+str(error))
