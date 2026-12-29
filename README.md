# Apple Trackpad Steuerung für Linux 1.0.8 (Testversion)

Inoffizielle GNOME-App für Zorin mit GNOME Shell 46 und Wayland.

## Entstehung und Transparenz / Project origins

Dieses Projekt entstand aus dem Wunsch eines Linux-Nutzers ohne eigene Programmierkenntnisse, sein Apple Magic Trackpad unter Linux ähnlich angenehm wie am Mac zu bedienen. Idee, Anforderungen und Praxistests kommen von ihm; der Programmcode wurde mit Unterstützung von ChatGPT (KI) entwickelt. Das Projekt ist experimentell. Beiträge, Code-Reviews und Verbesserungen durch erfahrene Entwickler sind ausdrücklich willkommen.

*English:* This project was initiated and tested by a Linux user with no programming background, with code developed using ChatGPT (AI). It is experimental; contributions, code reviews and improvements from experienced developers are very welcome.

**Aktueller Stand:** kompakte App mit vier Reitern (Zeiger & Scrollen,
Gesten, Zoom & Firefox, System & Sicherung), kleinerem Fenster und 300-ms-
Scrollschutz für Regler. Klicken und Ziehen bleiben unmittelbar möglich.

Die optionale systemweite Scrolltempo-Funktion wurde mit einem echten Magic
Trackpad 1 unter Zorin OS 18.2 / GNOME 46 / Wayland qualitativ getestet.
Dafür ist ein **separater, experimenteller Mutter-Patch** erforderlich;
das normale App-Paket ersetzt keine GNOME-Systembibliotheken. Andere
Distributionen oder Mutter-Versionen sind nicht bestätigt.

## Installation – zwei strikt getrennte Downloads

1. **Normale App** (`Apple-Trackpad-Steuerung-fuer-Linux-1.0.8-Test-Zorin.deb`): Das .deb öffnen und installieren. Installiert die App und zugehörige GNOME-Erweiterung, ersetzt keine Mutter-Bibliotheken.
2. **Optionales Scrollmodul – EXPERIMENTELL** (`Trackpad-Scrollmodul-Installer-Zorin-18.2-EXPERIMENTELL.deb`): separater Assistent, ausschließlich für exakt Zorin 18.2 / amd64 / GNOME 46 / Wayland und Mutter 46.2-1ubuntu0.24.04.19+zorin2. Die Installation des Assistenten allein ersetzt keine Systembibliotheken. Der Menüeintrag „Trackpad Scrollmodul (Experiment)“ prüft den Paketstand, sichert die Originalpakete, erstellt/verifiziert einen Timeshift-Schnappschuss und verlangt ausdrücklich eine zweite Bestätigung. **Benutzung auf eigene Gefahr; die grafische Anmeldung kann ausfallen.** Zuerst in einer VM testen und den Rückweg kennen. Siehe [Scrollmodul-Installation und Rückweg](SCROLL-INSTALLER.md).

 Nach einem Upgrade bei Bedarf ab- und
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
- Einstellungen lassen sich direkt in einer sichtbaren, editierbaren JSON-Datei sichern und laden; frühere gültige Sicherungen werden beim Überschreiben archiviert. Firefox-Profile
  werden separat bearbeitet und sind in dieser Sicherung nicht enthalten.

## Grenzen

Das normale GNOME-46-Paket bietet keinen globalen Scrolltempo-Regler. Mit dem separaten experimentellen Mutter-Patch werden die zwei Regler für vertikales und horizontales Tempo verfügbar (0,02–3,00×). Dieser Faktor skaliert echte Finger-Scrollereignisse; verschiedene Programme und Browser können trotzdem unterschiedliche Ausgangsgeschwindigkeiten haben.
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
zum Ausprobieren der Faktoren im Browser. Die normale App enthält keine gepatchte Systembibliothek. Der getrennte Test-Assistent enthält genau die erprobten vier Pakete mit strenger Versionsprüfung und ausdrücklicher Zustimmung. Er ist keine allgemeine Freigabe und deaktiviert keine Sicherheitsupdates. Bitte zuerst in einer separaten VM testen und einen geprüften Wiederherstellungsweg vorsehen.
