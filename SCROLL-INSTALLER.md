# Optionales Mutter-Test7-Modul (experimentell)

**Nur exakt Zorin OS 18.2, amd64, GNOME Shell 46, Wayland und Mutter
46.2-1ubuntu0.24.04.19+zorin2.** Ein Fehler am Compositor kann den Desktop
unbenutzbar machen. Zuerst eine getrennte Testinstallation oder VM verwenden.
Ein frisches, geprüftes Systemabbild und ein offline erreichbarer Rückweg
mit allen vier Originalpaketen sind Pflicht. Das Installationsskript verweigert
andere Paketstände; frühere Tracky-Testmodule erst mit ihrem jeweiligen
Rückweg auf den Originalstand zurücksetzen und neu starten. Keine Systemupdates
sperren, keine Paketstände erzwingen.

Die normale Tracky-App ersetzt Mutter nicht. Das separate Modul ermöglicht
vertikale/horizontale Faktoren, sanften Anlauf, Programmprofile, optionale
Trägheit, Mac-ähnliche Zeigerkurve für Magic Trackpad 1 und 2 Lightning (USB/BT)
und optional dynamisches Finger-Scrollen. Die neue Dynamik ist standardmäßig
aus; zum ersten Test etwa 40–50 % wählen. Die persönlichen Werte bleiben
gespeichert. Andere Eingabegeräte und visuelle Randfederung werden dadurch
nicht zu Apple-Software. Die Zeigerkurve basiert teilweise auf dem MIT-lizenzierten
Projekt [libtouchpadphysics](https://github.com/linuxtouchpad/libtouchpadphysics);
Lizenzhinweise befinden sich im zugehörigen vollständigen Quellpaket.

Die vier .deb-Dateien gehören zusammen. Das Skript sichert die exakt passenden
Originalpakete aus den konfigurierten APT-Quellen, prüft den Paketplan und verlangt
eine ausdrückliche Bestätigung der Systemsicherung und Installation. Danach
selbst neu starten. Fehler: aus der Textkonsole (Strg+Alt+F3) mit dem im
Home-Ordner gesicherten Rueckweg.sh den Originalstand wiederherstellen, oder
Systemabbild zurückspielen. Bei späteren Zorin-Updates auf den offiziellen
aktualisierten Paketstand wechseln, nicht unser altes Testmodul erzwingen.

Test7 wurde in einer VM gebaut; mathematische Tests, Schemas, Bibliotheksauflösung
und isolierter Wayland-Start bestanden. Ein Nutzer bestätigte die Wirkung in
Firefox auf eigener Hardware. Keine vollständige Distributions-Testsuite,
keine allgemeine Freigabe. Firefox/Brave nutzen eigene native Trägheit, deshalb
zusätzliches Tracky-Ausrollen für diese Browser ausschalten.

**English:** Exact-version experimental compositor package, off-by-default
dynamic finger scrolling. Test in a VM, make a verified system snapshot and
keep all four official original packages available offline. A reboot or new
session is required; do not install on other package versions. The ordinary
app and optional pressure helper are independent. Hardware verification is
limited to one user's setup. No GTK replacement, no universal overscroll.
