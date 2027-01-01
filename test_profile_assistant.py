# SPDX-License-Identifier: GPL-2.0-or-later
import unittest
from profile_assistant import inventory, classify, plan_groups, merge_selected

class MetadataOnly:
    def __init__(self,ident,name=None,category="",visible=True):
        self.ident=ident;self.name=name or ident;self.category=category;self.visible=visible
    def should_show(self):return self.visible
    def get_id(self):return self.ident
    def get_display_name(self):return self.name
    def get_categories(self):return self.category
    def __getattr__(self,name):
        raise AssertionError("Unexpected metadata or application action: "+name)

class ProfileAssistantTests(unittest.TestCase):
    def setUp(self):
        self.entries=inventory([
            MetadataOnly("org.mozilla.firefox.desktop","Firefox","Network;WebBrowser;GTK;"),
            MetadataOnly("firefox-esr.desktop","Firefox ESR","Network;WebBrowser;"),
            MetadataOnly("floorp.desktop","Floorp","Network;WebBrowser;"),
            MetadataOnly("com.brave.Browser.desktop","Brave","Network;WebBrowser;"),
            MetadataOnly("org.gnome.Nautilus.desktop","Dateien","GTK;GNOME;FileManager;"),
            MetadataOnly("org.test.Viewer.desktop","Dokumente","GTK;Office;"),
            MetadataOnly("org.test.Editor.desktop","Editor","GTK;Development;"),
            MetadataOnly("org.test.Separate.desktop","Sonstige",""),
        ])
    def test_inventory_metadata_only_and_duplicates(self):
        result=inventory([MetadataOnly("a.desktop","A"),MetadataOnly("A.desktop","A duplicate"),
                          MetadataOnly("hidden.desktop","Hidden",visible=False),MetadataOnly(None,"Invalid"),
                          MetadataOnly("bad id.desktop","Bad")])
        self.assertEqual(len(result),1)
        self.assertEqual(result[0].ident,"a")
        self.assertEqual(result[0].name,"A")
    def test_group_classification(self):
        lookup={entry.ident:entry.group for entry in self.entries}
        self.assertEqual(lookup["org.mozilla.firefox"],"gecko")
        self.assertEqual(lookup["com.brave.browser"],"chromium")
        self.assertEqual(lookup["org.gnome.nautilus"],"files")
        self.assertEqual(lookup["org.test.viewer"],"office")
        self.assertEqual(lookup["org.test.editor"],"development")
        self.assertEqual(classify("foo-firefox",["WebBrowser"]),"browser")
    def test_no_invented_start_values(self):
        plans=plan_groups(self.entries,{})
        self.assertTrue(all(plan.suggested==(1.,1.) for plan in plans))
        choices={p.group:(*p.suggested,[e.ident for e in p.pending]) for p in plans}
        self.assertEqual(merge_selected({},plans,choices),({},0,0))
    def test_group_reference_existing_value(self):
        profiles={"org.mozilla.firefox":(.65,.75),"hidden-manual":(.4,.6)}
        plans=plan_groups(self.entries,profiles)
        gecko=next(x for x in plans if x.group=="gecko")
        self.assertEqual(gecko.suggested,(.65,.75))
        self.assertEqual([e.ident for e,_ in gecko.existing],["org.mozilla.firefox"])
        merged,count,kept=merge_selected(profiles,plans,{"gecko":(.65,.75,["firefox-esr"])})
        self.assertEqual(count,1)
        self.assertEqual(kept,0)
        self.assertEqual(merged["firefox-esr"],(.65,.75))
        self.assertEqual(merged["hidden-manual"],(.4,.6))
        self.assertEqual(merged["org.mozilla.firefox"],(.65,.75))
        self.assertNotIn("floorp",merged)
        self.assertNotIn("firefox-esr",profiles)
    def test_consensus_close_references(self):
        p=next(x for x in plan_groups(self.entries,{"org.mozilla.firefox":(.65,.75),"firefox-esr":(.69,.80)}) if x.group=="gecko")
        self.assertEqual(p.suggested,(.67,.775))
        self.assertTrue(p.recommended)
        self.assertIn("Nicht gemessen",p.reasoning)
        self.assertEqual([e.ident for e in p.pending],["floorp"])
    def test_broad_category_single_reference_not_recommended(self):
        entries=inventory([MetadataOnly("file-one.desktop","File One","FileManager;"),MetadataOnly("file-two.desktop","File Two","FileManager;")])
        p=plan_groups(entries,{"file-one":(.5,.8)})[0]
        self.assertEqual(p.suggested,(1.,1.))
        self.assertFalse(p.recommended)
    def test_existing_references_not_overwritten_on_full_review(self):
        current={"org.mozilla.firefox":(.65,.75),"firefox-esr":(.69,.80)}
        plans=plan_groups(self.entries,current)
        p=next(x for x in plans if x.group=="gecko")
        merged,n,kept=merge_selected(current,plans,{"gecko":(*p.suggested,["floorp"])})
        self.assertEqual((n,kept),(1,0))
        self.assertEqual(merged["org.mozilla.firefox"],current["org.mozilla.firefox"])
        self.assertEqual(merged["firefox-esr"],current["firefox-esr"])
        self.assertEqual(merged["floorp"],(.67,.775))
    def test_conflicting_refs_inherit(self):
        plans=plan_groups(self.entries,{"org.mozilla.firefox":(.5,.8),"firefox-esr":(.9,1.)})
        gecko=next(x for x in plans if x.group=="gecko")
        self.assertEqual(gecko.suggested,(1.,1.))
        self.assertIn("unterscheiden",gecko.reasoning)
    def test_fresh_manual_profile_wins(self):
        plans=plan_groups(self.entries,{"org.mozilla.firefox":(.65,.75)})
        latest={"org.mozilla.firefox":(.6,.7),"firefox-esr":(.3,.4),"manual-other":(1.,.2)}
        merged,count,kept=merge_selected(latest,plans,{"gecko":(.65,.75,["firefox-esr","floorp"])})
        self.assertEqual((count,kept),(1,1))
        self.assertEqual(merged["firefox-esr"],(.3,.4))
        self.assertEqual(merged["org.mozilla.firefox"],(.6,.7))
        self.assertEqual(merged["manual-other"],(1.,.2))
    def test_deleted_existing_not_reintroduced(self):
        plans=plan_groups(self.entries,{"org.mozilla.firefox":(.65,.75)})
        merged,count,kept=merge_selected({},plans,{"gecko":(.65,.75,["floorp"])})
        self.assertNotIn("org.mozilla.firefox",merged)
        self.assertEqual(count,1)
    def test_bad_values_and_selection(self):
        plans=plan_groups(self.entries,{"org.mozilla.firefox":(.65,.75)})
        for choice in [(.05,.5,["firefox-esr"]),(.5,.5,["org.mozilla.firefox"]),
                       (.5,float("nan"),["firefox-esr"]),(.5,.5,["unknown"])]:
            with self.assertRaises(ValueError):
                merge_selected({"org.mozilla.firefox":(.65,.75)},plans,{"gecko":choice})
        with self.assertRaises(ValueError):
            plan_groups(self.entries,{"ORG.Mozilla.Firefox":(.5,.5)})
    def test_unknown_group_reference_never_inferred(self):
        apps=inventory([MetadataOnly("foo.desktop","Foo"),MetadataOnly("bar.desktop","Bar")])
        p=plan_groups(apps,{"foo":(.3,.4)})[0]
        self.assertEqual(p.suggested,(1.,1.))
    def test_limit_no_partial_changes(self):
        latest={f"manual{i}":(.4,.5) for i in range(250)}
        plans=plan_groups(self.entries,latest)
        with self.assertRaises(ValueError):
            merge_selected(latest,plans,{"gecko":(.6,.7,["firefox-esr"])})
        self.assertEqual(len(latest),250)
        self.assertNotIn("firefox-esr",latest)
