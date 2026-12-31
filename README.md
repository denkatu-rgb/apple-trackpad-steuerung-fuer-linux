# Tracky / Apple Trackpad Steuerung für Linux 1.0.22 (Testversion)

Inoffizielle GNOME-App für Zorin mit GNOME Shell 46 und Wayland.

## Entstehung und Transparenz / Project origins

Dieses Projekt entstand aus dem Wunsch eines Linux-Nutzers ohne eigene Programmierkenntnisse, sein Apple Magic Trackpad unter Linux ähnlich angenehm wie am Mac zu bedienen. Idee, Anforderungen und Praxistests kommen von ihm; der Programmcode wurde mit Unterstützung von ChatGPT (KI) entwickelt. Das Projekt ist experimentell. Beiträge, Code-Reviews und Verbesserungen durch erfahrene Entwickler sind ausdrücklich willkommen.

*English:* This project was initiated and tested by a Linux user with no programming background, with code developed using ChatGPT (AI). It is experimental; contributions, code reviews and improvements from experienced developers are very welcome.

## Neu in 1.0.22 / What's new

- Kompakte Oberfläche mit persönlicher Zeiger-Regler-Mitte, Rückgängig und geschützten Schiebereglern.
- Eigene einstellbare Randfederung innerhalb Trackys; Firefox und Brave (auch Flatpak) können ihre native Browser-Federung verwenden.
- Programmübersicht mit Suche, lokalen Gruppen-Vorschlägen und Erkennung neuer Desktop-Einträge. Bestehende Profile bleiben erhalten; Änderungen erst nach ausdrücklicher Übernahme. **Keine automatische Scrollmessung bisher.**
- Mit dem **separaten** experimentellen Mutter-Test4-Modul: getrennte Scrollfaktoren, Anlauf, optionales Ausrollen pro App und Mac-ähnliche Zeigerkurve für Magic Trackpad 1.

*English:* The 1.0.22 pre-release adds a compact UI, personal slider center, undo, optional app-local elastic edges, Brave Flatpak support, searchable desktop application inventory and explicitly reviewed group suggestions. The optional Mutter Test4 module adds scroll factors, start ramp, per-app coast and an experimental pointer curve for Magic Trackpad 1. The inventory is not an automatic scroll speed measurement.

**Downloads:** [v1.0.22-test1 release](https://github.com/denkatu-rgb/apple-trackpad-steuerung-fuer-linux/releases/tag/v1.0.22-test1)

**Sicherheit / Safety:** Normales App-Paket und experimentelles Mutter-Modul sind getrennt. Das App-Paket ersetzt weder Mutter noch GTK. Das Mutter-Modul ist nur für den exakt passenden Zorin-18.2/amd64/GNOME-46/Wayland-Quellstand vorgesehen; eine VM und ein vollständiger, geprüfter Rückweg sind dringend empfohlen. Ein Fehler im Compositor kann den Desktop unbenutzbar machen. Keine allgemeine Freigabe, keine Garantie der Kompatibilität mit anderen Distributionen. Weitere Hinweise unter [SCROLL-INSTALLER.md](SCROLL-INSTALLER.md).

## Installation

Das .deb öffnen und installieren. Nach einem Upgrade bei Bedarf ab- und
wieder anmelden. Die App heißt „Apple Trackpad Steuerung für Linux“.
Die Erweiterung wird beim GNOME-Login eingerichtet. Frühere Benutzerkopien
werden unter ~/.local/share/trackpad-steuerung-backups/ gesichert.

## Funktionen

- Beim Drei-Finger-Verschieben eines Fensters folgt der Zeiger dem Fenster.
  Sein Abstand zur oberen linken Fensterecke bleibt möglichst erhalten.
  Der Schalter „Zeiger beim Fensterziehen mitführen“ kann dies abschalten.
- Drei Finger ziehen Fenster an Titelleisten und ändern die Größe an Kanten
  und Ecken. Ziehgeschwindigkeit und Zeigergeschwindigkeit sind einstellbar.
- Dateien, Ordner und Desktop-Symbole lassen sich mit drei Fingern ziehen.
  Der Benutzer hat das Desktop-Ziehen mit 1.2 bestätigt.
- GNOME-Tippen, Zwei-Finger-Scrollen und natürliche Scrollrichtung sind
  einstellbar. Die Übersicht übernimmt Änderungen aus GNOME.
- Optional kann die GNOME-Bildschirmlupe samt Faktor eingestellt werden.
  Das Zoom-Testfeld reagiert auf geeignete Zwei-Finger-Zoomgesten. Zoom in
  anderen Apps bleibt deren eigener Funktion überlassen.
- Optional lässt sich das vertikale und horizontale Scrolltempo für ein
  Firefox-Profil vorbereiten. Firefox muss geschlossen sein. Die App
  ergänzt einen eigenen Abschnitt in user.js und sichert eine vorhandene
  Datei vorher. Die Werte werden beim nächsten Firefox-Start übernommen.
  Sie können auch das Mausrad beeinflussen. Die Wirkung kann je nach
  Firefox-Version und Eingabegerät abweichen. Zum Zurücksetzen beide Werte
  auf 100 % setzen und erneut speichern. Andere Apps bleiben unverändert.
- Einstellungen lassen sich als JSON sichern und laden. Firefox-Profile
  werden separat bearbeitet und sind in dieser Sicherung nicht enthalten.

## Grenzen

Es gibt im normalen GNOME-46-Paket keinen globalen Scrolltempo-Regler.
Die App verändert keine bestehenden Zoomgesten in Browsern. Bildschirmzoom
vergrößert den gesamten Bildschirm und ist eine Bedienungshilfe.

[Vergleich mit Apples Gesten](APPLE-GESTEN-VERGLEICH.md)

## Bauen und prüfen

`sh build.sh` benötigt dpkg-deb und glib-compile-schemas. Für die App
werden Python 3, PyGObject, GTK 4 und GNOME Shell 46 benötigt.
`python3 test_firefox_scroll.py` prüft die Firefox-Dateiverarbeitung mit
temporären Testprofilen. TESTPLAN.md enthält die praktischen Prüfschritte.

## Mitwirken

Fehlerberichte bitte mit Distributionsversion, GNOME-Version, Sitzungstyp und
Trackpad-Modell einreichen. Keine persönlichen Einstellungen oder
vollständigen Logs ungefragt veröffentlichen.

Der Code steht unter GPL-2.0-or-later. Lizenztext siehe LICENSE.

## Vier-Finger-Swipes

- Aufwärts öffnet die GNOME-Fensterübersicht.
- Abwärts zeigt einen Fensterwähler für die aktive Anwendung auf der
  aktuellen Arbeitsfläche. In der Übersicht schließt die Geste die Übersicht.
- Links wechselt zur nächsten Arbeitsfläche, rechts zur vorherigen.
- In der App lassen sich die Gesten abschalten und die Mindestbewegung
  einstellen. Kleine Werte reagieren früher.

Die Aktionen erfolgen beim Ende der Geste. Die Hardware muss Vier-Finger-
Swipes melden. Die neue Funktion benötigt praktische Tests auf Zorin mit
GNOME 46 und Wayland. Andere Gestenerweiterungen können sich überschneiden.

## Experimenteller Scrolltest

[Scroll-Experiment](SCROLL-EXPERIMENT.md) beschreibt den separaten
Mutter-Patch und den Teststand. Die Datei Trackpad-Scrolltest.html dient
zum Ausprobieren der Faktoren im Browser. Die normale App enthält keinen
systemweiten Scroll-Patch.

### Fenster erkennen (experimentell)

Im Reiter Profile einmal „Fenster erkennen (4 Sekunden)“ wählen, gewünschtes Wayland-Fenster anklicken, nach vier Sekunden zurück zur App, Faktoren einstellen und Profil übernehmen. Nur die Programm-ID wird einmalig lokal gelesen, ohne Fenstertitel oder Inhalte; die Antwort wird wieder gelöscht. Manuelle Auswahl funktioniert weiterhin. Die neue GNOME-Erweiterung erfordert gegebenenfalls eine neue Anmeldung.


### Kompakte Oberfläche 1.0.17
Vier Hauptreiter (Zeiger, Scrollen, Gesten, Profile) und aufklappbare
Detailregler. Zeiger- und Touchpad-Einstellungen greifen direkt auf dieselben
GNOME-Einstellungen wie Zorin zu. Unter Profile passen die Schnellschaltflächen
„Zu schnell“ und „Zu langsam“ die beiden noch nicht gespeicherten Faktoren an;
erst „Profil übernehmen“ aktiviert sie. Beim Rücksetzen auf Standardtempo gilt
wieder das globale Tempo. Browser-Randfedern und Firefox-Optionen sind unter
Scrollen/Browser erreichbar, Zoom unter Gesten. Sicherung, Modulstatus und
Testfläche befinden sich im Kopfmenü. Die Rückgängig-Schaltfläche gilt für
die letzte direkte Tracky-Systemänderung; extern geänderte Werte werden
nicht überschrieben. Browserdateien werden separat gesichert.

### App-lokale Randfedern 1.0.18
Unter **Scrollen → Randfedern in Tracky** optional einschalten. Das Modul verändert nur Trackys eigene Fenster, nicht GTK oder andere Apps. [Details, Quellen und Testgrenzen](RAND-APP-LOKAL.md).

### Profil-Vorschlagsassistent 1.0.19
Unter **Profile → Grundeinstellung** optional einschalten und Programme erfassen. Lokale Gruppenreferenzen sind ungemessene Vorschläge; ohne Referenz globales Tempo. Erst nach individueller Auswahl und expliziter Übernahme entstehen neue Profile. Bestehende Werte bleiben unverändert. [Details und Mess-Roadmap](PROFIL-ASSISTENT.md).

### Neue Programme 1.0.20
Nach aktivierter und ausdrücklich gemerkter Erstinventur bietet Tracky nur neue Desktop-IDs zur Prüfung an. Eigenständige lokale Baseline, keine automatischen Faktoränderungen. Bei ausgeschaltetem Assistenten keine Suche.

### Persönliche Regler-Mitte 1.0.21
Unter Zeiger die aktuellen Istwerte auf ausdrücklichen Klick als persönliche Mitte setzen. Die Skala passt sich an, die Zeigerwerte selbst bleiben dabei unverändert.


### Durchsuchbare Programmübersicht 1.0.22
Alle lokal erfassten Desktop-Einträge sind auch bei null neuen Programmen
sichtbar. Die Übersicht zeigt Profilstatus und Programmgruppe. Der getrennte
Assistent kann abgeschaltet werden; vorhandene Profile bleiben erhalten.
Das experimentelle Messprotokoll in [experimental/calibration](experimental/calibration)
verarbeitet derzeit nur synthetische Bilddaten und ist nicht im laufenden
Desktop integriert.

### Optionales Dateimanager-Experiment
Ein privater GTK4-Testbuild für Nautilus wurde qualitativ erprobt, ist aber
nicht Teil dieses App-Pakets und wird nicht als normale Systembibliothek
verteilt. Der historische unabhängige [GTK4-Patch](experimental/gtk4) ist
ausschließlich als Entwicklungsreferenz für einen exakt passenden GTK-Build
gedacht. Keine GTK-Systembibliothek ersetzen.
