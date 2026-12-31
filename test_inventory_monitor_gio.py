# SPDX-License-Identifier: GPL-2.0-or-later
"""Real GIO monitor events from a PRIVATE temporary desktop metadata directory."""
import os,sys,time,traceback
from pathlib import Path
assert os.environ.get("GSETTINGS_BACKEND")=="memory"
assert os.environ.get("TRACKY_PRIVATE_TEST")=="1"
sys.path.insert(0,sys.argv[1])
from gi.repository import Gio,GLib
from inventory_baseline import *
from profile_assistant import inventory
directory=Path(os.environ["XDG_DATA_HOME"])/"applications"
def write(ident):
    dest=directory/(ident+".desktop")
    tmp=directory/(ident+".tmp")
    tmp.write_text(f"[Desktop Entry]\nType=Application\nName=Tracky fixture {ident}\nExec=/bin/true\nCategories=GTK;\n")
    tmp.replace(dest)
directory.mkdir(parents=True,exist_ok=True)
write("tracky-fixture-old")
source=Gio.SettingsSchemaSource.new_from_directory(sys.argv[1]+"/ui-schemas", Gio.SettingsSchemaSource.get_default(),False)
settings=Gio.Settings.new_full(source.lookup("org.tracky.appearance",False),None,None)
settings.set_boolean(KEY_ENABLED,True)
entries=inventory(Gio.AppInfo.get_all())
assert {e.ident for e in entries}=={"tracky-fixture-old"},entries
remember_ids(settings,["tracky-fixture-old"],initialize=True)
class View:
    def set_text(self,x):self.text=x
    def set_label(self,x):self.label=x
    def set_sensitive(self,x):self.sensitive=x
status=View();button=View()
watcher=InventoryMonitor(Gio,GLib,settings,status,button)
errors=[]
loop=GLib.MainLoop()
phase=[0]
start=time.monotonic()
def spin():
    try:
        # Wait for the real monitor (and its debounce) rather than manually
        # invoking schedule. Changes occur only in this test's tmp directory.
        if phase[0]==0 and not watcher.timer:
            assert not button.sensitive
            write("tracky-fixture-new")
            phase[0]=1
        elif phase[0]==1 and not watcher.timer and [e.ident for e in watcher.unseen]==["tracky-fixture-new"]:
            assert button.sensitive
            assert known_ids(settings)=={"tracky-fixture-old"}
            remember_ids(settings,["tracky-fixture-new"])
            phase[0]=2
        elif phase[0]==2 and not watcher.timer and not watcher.unseen:
            (directory/"tracky-fixture-old.desktop").unlink()
            phase[0]=3
            # Reinstall later; the old ID must remain remembered.
            GLib.timeout_add(1000,lambda:(write("tracky-fixture-old"),False)[1])
            GLib.timeout_add(2500,lambda:(phase.__setitem__(0,4),False)[1])
        elif phase[0]==4 and not watcher.timer:
            assert not watcher.unseen
            assert known_ids(settings)=={"tracky-fixture-old","tracky-fixture-new"}
            settings.set_boolean(KEY_ENABLED,False)
            assert watcher.monitor is None
            watcher.close()
            print("Actual GIO AppInfoMonitor: new desktop ID, debounce, explicit remember, removed/reinstalled ID retained, off OK.",flush=True)
            loop.quit();return False
        if time.monotonic()-start>14.:
            raise TimeoutError("GIO fixture monitor timeout, phase="+str(phase[0]))
    except BaseException as e:
        errors.append(e);traceback.print_exc();watcher.close();loop.quit();return False
    return True
GLib.timeout_add(100,spin)
loop.run()
if errors: sys.exit(1)
