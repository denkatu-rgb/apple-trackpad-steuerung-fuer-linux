# SPDX-License-Identifier: GPL-2.0-or-later
import os,sys,traceback
assert os.environ.get("GSETTINGS_BACKEND")=="memory"
sys.path.insert(0,sys.argv[1])
from app import TrackpadApp
from gi.repository import GLib
from test_profile_assistant import MetadataOnly
app=TrackpadApp()
errors=[]
def activate(_):
    GLib.timeout_add(300,begin)
def begin():
    try:
        assert not app.appearance.get_boolean("profile-assistant-enabled")
        assert not app.profile_assistant_button.get_sensitive()
        initial={"org.mozilla.firefox":(.65,.75),"manual-other":(.2,.3)}
        app.scroll_settings.set_value("app-factors",GLib.Variant("a{s(dd)}",initial))
        app.appearance.set_boolean("profile-assistant-enabled",True)
        assert app.profile_assistant_button.get_sensitive()
        app.page_stack.set_visible_child_name("profiles")
        app.profile_assistant_button.emit("clicked")
        sheet=app.profile_assistant
        assert sheet.window.get_visible()
        assert sheet.scan_pending
        sheet.provider=lambda:[
          MetadataOnly("org.mozilla.firefox.desktop","Firefox","WebBrowser;GTK;"),
          MetadataOnly("firefox-esr.desktop","Firefox ESR","WebBrowser;GTK;"),
          MetadataOnly("floorp.desktop","Floorp","WebBrowser;"),
          MetadataOnly("com.brave.Browser.desktop","Brave","WebBrowser;"),
          MetadataOnly("org.gnome.Nautilus.desktop","Dateien","FileManager;GNOME;"),
        ]
        def verify():
            try:
                assert "5 Programmstarter erfasst" in sheet.status.get_text()
                assert app.scroll_settings.get_value("app-factors").unpack()==initial
                assert "moeglich" not in sheet.summary.get_text()
                h,v,entries=sheet.controls["gecko"]
                assert abs(h.get_value()-.65)<1e-6 and abs(v.get_value()-.75)<1e-6
                assert entries["firefox-esr"].get_active() and entries["floorp"].get_active()
                assert not sheet.controls["chromium"][2]["com.brave.browser"].get_active()
                # Individual deselect/reselect is staged and never writes.
                entries["floorp"].set_active(False)
                assert app.scroll_settings.get_value("app-factors").unpack()==initial
                entries["floorp"].set_active(True)
                latest={**initial,"firefox-esr":(.3,.4)}
                app.scroll_settings.set_value("app-factors",GLib.Variant("a{s(dd)}",latest))
                sheet.apply.emit("clicked")
                result=app.scroll_settings.get_value("app-factors").unpack()
                assert result=={**latest,"floorp":(.65,.75)},result
                assert "1 neues Profil übernommen" in sheet.summary.get_text()
                assert "1 zwischenzeitlich" in sheet.summary.get_text()
                assert not app.appearance.get_boolean("profile-inventory-initialized")
                assert not app.appearance.get_strv("profile-inventory-known-ids")
                sheet.remember.emit("clicked")
                assert app.appearance.get_boolean("profile-inventory-initialized")
                assert len(app.appearance.get_strv("profile-inventory-known-ids"))==5
                assert app.scroll_settings.get_value("app-factors").unpack()==result
                sheet.window.close()
                # Undo affects profiles, not explicit inventory confirmation.
                assert app.history.undo()[0]
                assert app.scroll_settings.get_value("app-factors").unpack()==latest
                base=sheet.provider()
                app.inventory_monitor.provider=lambda:base
                if app.inventory_monitor.timer: GLib.source_remove(app.inventory_monitor.timer)
                app.inventory_monitor.check()
                assert not app.profile_assistant_button.get_sensitive()
                assert "5 Programme insgesamt · 0 neue · 5 bereits bekannt" in app.inventory_status.get_text()
                assert "nichts zu prüfen" in app.inventory_status.get_text()
                assert app.inventory_view_button.get_sensitive()
                app.inventory_view_button.emit("clicked")
                viewer=app.inventory_view
                assert viewer.window.get_visible() and len(viewer.entries)==5
                assert "5 angezeigt" in viewer.status.get_text()
                assert app.scroll_settings.get_value("app-factors").unpack()==latest
                viewer.search.set_text("firefox-esr")
                viewer.render()
                assert "1 angezeigt" in viewer.status.get_text()
                viewer.window.close()
                installed=base+[MetadataOnly("one.ablaze.floorp.desktop","Floorp Flatpak","WebBrowser;")]
                app.inventory_monitor.provider=lambda:installed
                app.inventory_monitor.schedule()
                def verify_delta():
                    try:
                        assert "(1)" in app.profile_assistant_button.get_label()
                        assert app.profile_assistant_button.get_sensitive()
                        app.profile_assistant_button.emit("clicked")
                        delta=app.profile_assistant
                        delta.provider=lambda:installed
                        def verify_new():
                            try:
                                assert "1 neue Programmstarter erfasst" in delta.status.get_text()
                                assert delta.review_ids==("one.ablaze.floorp",)
                                assert set(delta.controls["gecko"][2])=={"one.ablaze.floorp"}
                                assert app.scroll_settings.get_value("app-factors").unpack()==latest
                                h,v,choices=delta.controls["gecko"]
                                h.set_value(.65);v.set_value(.75)
                                choices["one.ablaze.floorp"].set_active(True)
                                delta.apply.emit("clicked")
                                final={**latest,"one.ablaze.floorp":(.65,.75)}
                                assert app.scroll_settings.get_value("app-factors").unpack()==final
                                assert "one.ablaze.floorp" in app.appearance.get_strv("profile-inventory-known-ids")
                                delta.window.close()
                                app.appearance.set_boolean("profile-assistant-enabled",False)
                                assert not app.profile_assistant_button.get_sensitive()
                                assert app.inventory_monitor.monitor is None
                                assert app.inventory_view_button.get_sensitive()
                                app.inventory_view_button.emit("clicked")
                                assert len(app.inventory_view.entries)==6
                                assert app.inventory_monitor.monitor is None
                                app.inventory_view.window.close()
                                assert app.scroll_settings.get_value("app-factors").unpack()==final
                                print("GUI: explicit first baseline, new-only delta, existing references/values preserved, explicit new profile and ID remembered, Off untouched, Undo OK",flush=True)
                            except BaseException as e:
                                errors.append(e);traceback.print_exc()
                            app.quit()
                            return False
                        GLib.timeout_add(350,verify_new)
                    except BaseException as e:
                        errors.append(e);traceback.print_exc();app.quit()
                    return False
                GLib.timeout_add(950,verify_delta)
                return False
            except BaseException as e:
                errors.append(e);traceback.print_exc()
            app.quit()
            return False
        GLib.timeout_add(350,verify)
    except BaseException as e:
        errors.append(e);traceback.print_exc();app.quit()
    return False
app.connect("activate",activate)
app.run([sys.argv[0]])
if errors: sys.exit(1)
