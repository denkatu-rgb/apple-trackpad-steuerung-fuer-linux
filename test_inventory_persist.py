# SPDX-License-Identifier: GPL-2.0-or-later
"""Run write then read in separate processes with PRIVATE keyfile backend."""
import os,sys
assert os.environ.get("GSETTINGS_BACKEND")=="keyfile"
assert os.environ.get("TRACKY_PRIVATE_TEST")=="1"
sys.path.insert(0,sys.argv[1])
from gi.repository import Gio
from inventory_baseline import *
source=Gio.SettingsSchemaSource.new_from_directory(sys.argv[1]+"/ui-schemas", Gio.SettingsSchemaSource.get_default(),False)
settings=Gio.Settings.new_full(source.lookup("org.tracky.appearance",False),None,None)
if sys.argv[2]=="write":
    assert not settings.get_boolean(KEY_INITIALIZED)
    settings.set_boolean(KEY_ENABLED,True)
    assert remember_ids(settings,["org.mozilla.firefox","com.brave.browser"],initialize=True)==2
    Gio.Settings.sync()
else:
    assert settings.get_boolean(KEY_INITIALIZED)
    assert settings.get_boolean(KEY_ENABLED)
    assert known_ids(settings)=={"org.mozilla.firefox","com.brave.browser"}
    print("Private keyfile backend: baseline survived separate process start.")
