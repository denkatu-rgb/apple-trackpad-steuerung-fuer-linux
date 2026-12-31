# SPDX-License-Identifier: GPL-2.0-or-later
"""Computer-local remembered desktop IDs and read-only new-entry monitoring."""
import re
MAX_IDS=4096
KEY_KNOWN="profile-inventory-known-ids"
KEY_INITIALIZED="profile-inventory-initialized"
KEY_ENABLED="profile-assistant-enabled"

def valid_ids(values):
    if not isinstance(values,(list,tuple,set,frozenset)):
        raise ValueError("Ungültige Inventarliste.")
    result=set()
    for value in values:
        # A desktop entry stem can legitimately end in ".desktop",
        # e.g. com.bitwarden.desktop.desktop -> com.bitwarden.desktop.
        # Baseline stores that exact normalized stem, not a repeatedly
        # stripped runtime-window ID.
        if not isinstance(value,str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,199}",value):
            raise ValueError("Ungültige Programm-ID im Inventar.")
        result.add(value)
        if len(result)>MAX_IDS:
            raise ValueError("Zu viele Inventar-Einträge.")
    return frozenset(result)

def new_entries(entries,known):
    known=valid_ids(known)
    return tuple(entry for entry in entries if entry.ident not in known)

def inventory_counts(entries, known):
    new=len(new_entries(entries,known))
    return len(entries),new,len(entries)-new

def count_text(entries,known):
    total,new,old=inventory_counts(entries,known)
    return f"{total} Programme insgesamt · {new} neue · {old} bereits bekannt"

def merge_known(known,reviewed):
    # Keep removed/uninstalled IDs too; reinstalling the same desktop ID
    # isn't a new program. Existing manual scroll profiles are never touched.
    return sorted(valid_ids(valid_ids(known)|valid_ids(reviewed)))

def known_ids(local):
    return valid_ids(local.get_strv(KEY_KNOWN))

def remember_ids(local,reviewed,initialize=False):
    if not local.get_boolean(KEY_ENABLED):
        raise ValueError("Vorschlagsassistent ist ausgeschaltet.")
    if not reviewed:
        return 0
    before=known_ids(local)
    merged=merge_known(before,reviewed)
    additions=len(merged)-len(before)
    if additions and not local.set_strv(KEY_KNOWN,merged):
        raise ValueError("Programm-IDs konnten nicht gemerkt werden.")
    # IDs first, flag second: if interrupted, no unconfirmed initialized
    # state is created; first-inventory confirmation can be retried.
    if initialize and not local.get_boolean(KEY_INITIALIZED):
        if not local.set_boolean(KEY_INITIALIZED,True):
            raise ValueError("Inventur konnte nicht bestätigt werden.")
    return additions

class InventoryMonitor:
    """Only while Tracky is open and assistant + initial baseline are enabled."""
    def __init__(self,Gio,GLib,local,status,button,provider=None,monitor_provider=None):
        self.Gio,self.GLib,self.local=Gio,GLib,local
        self.status,self.button=status,button
        self.provider=provider or Gio.AppInfo.get_all
        self.monitor_provider=monitor_provider or Gio.AppInfoMonitor.get
        self.monitor=None
        self.monitor_id=0
        self.timer=0
        self.unseen=()
        self.last_entries=None
        self.closed=False
        self.connections=[]
        for key in (KEY_ENABLED,KEY_INITIALIZED,KEY_KNOWN):
            self.connections.append(local.connect("changed::"+key,self.configure))
        self.configure()

    def stop_monitor(self):
        if self.timer:
            self.GLib.source_remove(self.timer)
            self.timer=0
        if self.monitor is not None and self.monitor_id:
            self.monitor.disconnect(self.monitor_id)
        self.monitor=None
        self.monitor_id=0
        self.unseen=()

    def close(self):
        self.closed=True
        self.stop_monitor()
        for connection in self.connections:
            self.local.disconnect(connection)
        self.connections=[]

    def configure(self,*_):
        if self.closed:
            return
        if not self.local.get_boolean(KEY_ENABLED):
            self.stop_monitor()
            self.button.set_label("Programme erfassen und Vorschläge prüfen")
            self.button.set_sensitive(False)
            self.status.set_text(self.status_counts()+" · Aus: keine automatische Suche. Profile bleiben erhalten.")
            return
        if not self.local.get_boolean(KEY_INITIALIZED):
            self.stop_monitor()
            self.button.set_label("Erste Inventur durchführen")
            self.button.set_sensitive(True)
            self.status.set_text(self.status_counts()+" · Erste Inventur noch nicht gemerkt. Nur nach deinem Klick erfassen.")
            return
        if self.monitor is None:
            try:
                self.monitor=self.monitor_provider()
                self.monitor_id=self.monitor.connect("changed",self.schedule)
            except (RuntimeError,AttributeError,self.GLib.Error):
                self.monitor=None
                self.monitor_id=0
        self.schedule()

    def status_counts(self):
        if self.last_entries is None:
            return f"Gesamt / neu: noch nicht erfasst · {len(known_ids(self.local))} IDs gemerkt"
        return count_text(self.last_entries,known_ids(self.local))+" (letzte Erfassung)"

    def manually_viewed(self,entries):
        self.last_entries=entries
        if not self.local.get_boolean(KEY_ENABLED) or not self.local.get_boolean(KEY_INITIALIZED):
            self.configure()

    def schedule(self,*_):
        if self.closed or not self.local.get_boolean(KEY_ENABLED) or not self.local.get_boolean(KEY_INITIALIZED):
            return
        if self.timer:
            self.GLib.source_remove(self.timer)
        self.button.set_label("Neue Programme prüfen")
        self.button.set_sensitive(False)
        self.status.set_text(self.status_counts()+" · Neue Programmstarter werden gesucht …")
        self.timer=self.GLib.timeout_add(700,self.check)

    def check(self):
        self.timer=0
        if self.closed or not self.local.get_boolean(KEY_ENABLED) or not self.local.get_boolean(KEY_INITIALIZED):
            return self.GLib.SOURCE_REMOVE
        try:
            from profile_assistant import inventory
            self.last_entries=inventory(self.provider())
            self.unseen=new_entries(self.last_entries,known_ids(self.local))
            count=len(self.unseen)
            self.button.set_label(f"Neue Programme prüfen ({count})" if count else "Neue Programme prüfen")
            self.button.set_sensitive(count>0)
            if count:
                self.status.set_text(count_text(self.last_entries,known_ids(self.local))+". Vorschläge prüfen, keine Messung oder Übernahme.")
            else:
                self.status.set_text(count_text(self.last_entries,known_ids(self.local))+". 0 neue Programme – nichts zu prüfen.")
        except (ValueError,TypeError,OSError,RuntimeError,self.GLib.Error) as error:
            self.unseen=()
            self.button.set_label("Neue Programme prüfen")
            self.button.set_sensitive(True)
            self.status.set_text("Neue Programme konnten nicht automatisch erkannt werden. Du kannst erneut prüfen.")
        return self.GLib.SOURCE_REMOVE
