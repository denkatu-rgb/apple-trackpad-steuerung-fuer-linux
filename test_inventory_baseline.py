# SPDX-License-Identifier: GPL-2.0-or-later
import unittest
from inventory_baseline import *
from profile_assistant import inventory,plan_groups,merge_selected
from test_profile_assistant import MetadataOnly
class FakeLocal:
    def __init__(self):
        self.data={KEY_ENABLED:False,KEY_INITIALIZED:False,KEY_KNOWN:[]}
        self.signals={}
        self.next=0
    def connect(self,signal,callback):
        self.next+=1
        self.signals[self.next]=(signal,callback)
        return self.next
    def disconnect(self,i):del self.signals[i]
    def get_boolean(self,key):return self.data[key]
    def get_strv(self,key):return list(self.data[key])
    def set(self,key,value):
        if self.data[key]!=value:
            self.data[key]=value
            for signal,callback in list(self.signals.values()):
                if signal=="changed::"+key:callback(self,key)
        return True
    def set_boolean(self,key,v):return self.set(key,v)
    def set_strv(self,key,v):return self.set(key,list(v))
class FakeMonitor:
    def __init__(self):self.connected={}
    def connect(self,name,fn):
        self.connected[1]=fn
        return 1
    def disconnect(self,i):del self.connected[i]
    def emit(self):
        for fn in list(self.connected.values()):fn(self)
class FakeGLib:
    SOURCE_REMOVE=False
    Error=Exception
    def __init__(self):self.timers={};self.next=0
    def timeout_add(self,ms,callback):
        self.next+=1;self.timers[self.next]=callback
        return self.next
    def source_remove(self,id):self.timers.pop(id,None)
    def run(self):
        for id,cb in list(self.timers.items()):
            self.timers.pop(id,None);cb()
class View:
    def set_label(self,text):self.label=text
    def set_text(self,text):self.text=text
    def set_sensitive(self,value):self.sensitive=value
class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.local=FakeLocal()
        self.entries=inventory([MetadataOnly("a.desktop"),MetadataOnly("b.desktop")])
    def test_removed_known_stays_and_reinstall_not_new(self):
        known=merge_known([],["a","b"])
        self.assertEqual(new_entries(self.entries,known),())
        self.assertEqual(merge_known(known,["c"]),["a","b","c"])
        self.assertEqual([e.ident for e in new_entries(inventory([MetadataOnly("b.desktop"),MetadataOnly("c.desktop")]),known)],["c"])
        self.assertEqual(new_entries(self.entries,merge_known(known,["c"])),())
    def test_legitimate_dot_desktop_stem_kept_not_proposed(self):
        apps=inventory([MetadataOnly("com.bitwarden.desktop.desktop","Bitwarden")])
        self.assertEqual(apps[0].ident,"com.bitwarden.desktop")
        self.assertEqual(merge_known([],["com.bitwarden.desktop"]),["com.bitwarden.desktop"])
        self.assertEqual(new_entries(apps,["com.bitwarden.desktop"]),())
        plan=plan_groups(apps,{})[0]
        self.assertEqual(plan.pending,())
        self.assertEqual(plan.uncertain,apps)
    def test_disabled_no_memory_update(self):
        with self.assertRaises(ValueError):remember_ids(self.local,["a"],initialize=True)
        self.assertFalse(self.local.get_boolean(KEY_INITIALIZED))
        self.assertEqual(self.local.get_strv(KEY_KNOWN),[])
    def test_explicit_baseline_and_repeated_confirm(self):
        self.local.set_boolean(KEY_ENABLED,True)
        self.assertEqual(remember_ids(self.local,["a","b"],initialize=True),2)
        self.assertTrue(self.local.get_boolean(KEY_INITIALIZED))
        self.assertEqual(remember_ids(self.local,["a","b"]),0)
        self.local.set_boolean(KEY_ENABLED,False)
        self.assertEqual(self.local.get_strv(KEY_KNOWN),["a","b"])
    def test_new_only_plan_references_old_apps(self):
        apps=inventory([MetadataOnly("org.mozilla.firefox.desktop"),MetadataOnly("firefox-esr.desktop"),
                        MetadataOnly("floorp.desktop")])
        p=plan_groups(apps,{"org.mozilla.firefox":(.7,.8)},review_ids={"floorp"})[0]
        self.assertEqual(p.suggested,(.7,.8))
        self.assertEqual([e.ident for e in p.pending],["floorp"])
        self.assertEqual([e.ident for e,_ in p.existing],["org.mozilla.firefox"])
        merged,count,kept=merge_selected({"org.mozilla.firefox":(.7,.8),"floorp":(.2,.3)},[p],
                                           {"gecko":(.7,.8,["floorp"])})
        self.assertEqual((count,kept),(0,1))
        self.assertEqual(merged["floorp"],(.2,.3))
        self.assertNotIn("firefox-esr",merged)
    def test_monitor_disabled_and_debounced(self):
        glib=FakeGLib();monitor=FakeMonitor();status=View();button=View()
        calls=[]
        data=[MetadataOnly("a.desktop"),MetadataOnly("b.desktop")]
        def provider():
            calls.append(1)
            return list(data)
        watcher=InventoryMonitor(None,glib,self.local,status,button,provider,lambda:monitor)
        self.assertFalse(button.sensitive)
        self.assertFalse(glib.timers)
        self.local.set_boolean(KEY_ENABLED,True)
        self.assertTrue(button.sensitive)
        self.assertIn("Erste Inventur",button.label)
        self.assertFalse(glib.timers)
        self.assertFalse(monitor.connected)
        remember_ids(self.local,["a","b"],initialize=True)
        self.assertEqual(len(glib.timers),1)
        self.assertTrue(monitor.connected)
        glib.run()
        self.assertEqual(len(calls),1)
        self.assertFalse(button.sensitive)
        data.append(MetadataOnly("c.desktop"))
        monitor.emit();monitor.emit();monitor.emit()
        self.assertEqual(len(glib.timers),1)
        glib.run()
        self.assertEqual(len(calls),2)
        self.assertIn("(1)",button.label)
        self.assertTrue(button.sensitive)
        self.assertEqual([e.ident for e in watcher.unseen],["c"])
        self.assertEqual(self.local.get_strv(KEY_KNOWN),["a","b"])
        remember_ids(self.local,["c"])
        glib.run()
        self.assertFalse(button.sensitive)
        data.pop(0)
        monitor.emit();glib.run()
        self.assertFalse(button.sensitive)
        self.assertEqual(self.local.get_strv(KEY_KNOWN),["a","b","c"])
        monitor.emit()
        self.local.set_boolean(KEY_ENABLED,False)
        self.assertFalse(glib.timers)
        self.assertFalse(monitor.connected)
        self.assertFalse(button.sensitive)
        self.assertEqual(self.local.get_strv(KEY_KNOWN),["a","b","c"])
        watcher.close()
        self.assertFalse(self.local.signals)
