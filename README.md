# Tracky / Apple Trackpad Steuerung für Linux 1.0.30 (Testversion)

## Neue KDE-Ausgabe: Tracky 0.8 (Entwicklungsvorschau, 2. Januar 2027)

Neben Zorin/GNOME gibt es jetzt einen **separaten KDE-Wayland-Prototyp**.
[Quellcode, Funktionen, reproduzierbare Tests und wichtige Hinweise](kde/README.md).
Getestet mit Magic Trackpad 2 Lightning unter KDE neon 24.04, KWin 6.8.4.
Native Drei-Finger-Ziehfunktion, Tipp-Klick und sanfter Scrollausgleich wurden
gemeinsam praktisch bestätigt. KDE ist derzeit eine Entwicklungsvorschau aus
Quellcode, keine distributionsübergreifend freigegebene Installationsdatei.
Die unten beschriebene Zorin-Version bleibt unverändert.

*English:* [Separate KDE Wayland development preview 0.8](kde/README.md),
including three-finger drag, tap-to-click, scroll calibration and test results.

Inoffizielle GNOME-App für Zorin OS 18.2 (GNOME Shell 46, Wayland).
Apple Magic Trackpad 1 und 2 Lightning stehen im Mittelpunkt.

## Entstehung und Transparenz / Project origins
Dieses Projekt entstand aus dem Wunsch eines Linux-Nutzers ohne eigene
Programmierkenntnisse, sein Apple Magic Trackpad unter Linux ähnlich angenehm
wie am Mac zu bedienen. Idee, Anforderungen und Praxistests kommen von ihm;
der Programmcode wurde mit Unterstützung von ChatGPT (KI) entwickelt.
Das Projekt ist experimentell. Beiträge, Code-Reviews und Verbesserungen
durch erfahrene Entwickler sind ausdrücklich willkommen.

*English:* This project was initiated and tested by a Linux user with no
programming background. Code was developed with ChatGPT (AI) assistance.
Contributions and careful reviews from experienced developers are welcome.

## Neu in 1.0.30 / What's new
- Kompakte Oberfläche, leicht verständliche Geschwindigkeitsskala 1–10;
  Feinregler eingeklappt, persönliche Mitte, Rückgängig und geschützte Regler.
- **Optionales Druckmodul 0.7:** Magic Trackpad 2 Lightning über USB und
  Bluetooth; Leicht/Mittel/Stark, Normal/Leise/Aus und auf Wunsch dauerhafte
  Druckautomatik. Gedrücktes Ziehen bei stärkerem Druck verbessert;
  Wiederverbindung wartet auf freie Finger und versucht nur sichere
  Vorab-Abbrüche erneut. Eine zusätzliche Maus bereithalten.
- **Optionales Mutter Test7-Modul:** Langsame Fingerwischbewegungen bleiben
  präzise; schnelle Gesten werden dynamisch beschleunigt. Zeigerkurve für
  Trackpad 1 und Trackpad 2 Lightning (USB/Bluetooth) mit Zusatztempo.
  Off by default; persönlicher Test empfohlen. Firefox/Brave nutzen native
  Randfederung; nicht zusätzlich Trägheit stapeln.
- Randfedern in Trackys eigenen Fenstern automatisch aktiv; reduzierte
  Systemanimationen werden respektiert. Kein Ersetzen von GTK.
- Verbesserter Profilabgleich anhand ähnlicher vorhandener Referenzen und
  Programmgruppen. Neue Programme erkennen, alte bei Bedarf erneut
  abgleichen; manuell gespeicherte Profile werden nicht überschrieben.
  **Noch keine echte automatische Scrollmessung.** Sie ist ein isoliertes
  Entwicklungsprojekt ([Profil-Abgleich](PROFIL-ABGLEICH-2027-01-01.md)).

## Installation – ein Download, drei getrennte Komponenten
[Release 1.0.30-test1](https://github.com/denkatu-rgb/apple-trackpad-steuerung-fuer-linux/releases/tag/v1.0.30-test1)

Empfohlen: `Tracky-1.0.30-Komplettpaket.zip` entpacken und den Installer
öffnen. **Standardmäßig nur Basis.** Druckmodul und Mutter-Scrollmodul sind
ausdrücklich freiwillig und einzeln testbar. Sie werden nicht automatisch
mit der Basis installiert. Ein erfolgreicher Drucktest kann durch den
ausdrücklichen Schritt „Druckautomatik behalten“ dauerhaft aktiviert werden.
Beim Mutter-Modul ist nach der Installation der vier Pakete ein Neustart nötig;
die ausprobierten Einstellungen bleiben anschließend gespeichert.
[Anleitung](INSTALLATION-KOMPLETTPAKET.txt).

| Bestandteil | Einsatz |
|---|---|
| Tracky-Basis (.deb) | GNOME-Einstellungen, Gesten, Profile, App-Federung; keine Systembibliothek ersetzt |
| Druckmodul (.deb) | Optional, nur Lightning Trackpad 2, ausdrücklich per Benutzerfreigabe bzw. separatem Autostart-Dienst |
| Mutter Test7 (tar.gz) | Experimenteller exakt passender Zorin-Compositor; Sicherung, Rückweg und Test-VM Pflicht |

Einzelpakete und vollständige zugehörige Quellen stehen ebenfalls bereit.
Das Druckmodul installiert keinen automatisch aktivierten Dienst, keine
udev-Regel mit breiten Berechtigungen und kein Kernelmodul. Beim Mutter-Modul
kann ein Fehler die grafische Anmeldung verhindern; nicht auf abweichenden
Versionen installieren. Offizielle Systemupdates nicht blockieren. Siehe
[SCROLL-INSTALLER.md](SCROLL-INSTALLER.md) und [Druckmodul](pressure-module/packaging/README.Debian).
Die optionalen Zusatzmodule sind ausdrücklich auf eigenes Risiko, keine
allgemeine Freigabe und keine Garantie anderer Hardware oder Distributionen.

## Sonstige Funktionen
Drei-Finger-Ziehen von Fenstern, Dateien und Desktop-Symbolen; Vier-Finger-
Gesten, GNOME-Tippen, natürliche Scrollrichtung, Zwei-Finger-Scrollen und
Bedienungshilfen. Einstellungen lassen sich als JSON sichern. Firefox-Optionen
werden ausdrücklich und separat für das ausgewählte Profil geändert. Visuelle
Randfederung hängt von der jeweiligen Anwendung ab; der historische private
Nautilus-GTK-Test ist **nicht** Teil der normalen Pakete.

## Entwicklungsstand und Mitarbeit
Gebaut und auf einer konkreten Zorin-Installation mit Magic Trackpad 1/2
qualitativ getestet. Test7 wurde in einer VM gebaut und privat gestartet;
gezielte Modelle und GUI-Tests bestanden. Druckmodul 0.7 enthält Tests für
Klickzustände, Transport, Schutzfilter, Socketbefehle und sichere Wiederholung.
Das ist kein vollständiger Distributionstest. Fehlerberichte bitte nur mit
Version, Modell, Verbindungstyp und reproduzierbaren Schritten, keine privaten
Einstellungsdumps, Geräteadressen, Dokumente oder ungeprüften Logs posten.

Bauen: `sh build.sh` (App); `cd pressure-module && sh build.sh` (Druck).
Die vollständigen entsprechenden Mutter-Quellen sind in einem separaten
Release-Archiv. App GPL-2.0-or-later; Druckmodul separat GPL-2.0-only.
Lizenzdateien und Hinweise im Quellcode. Kein Apple-Code, keine Apple-Freigabe.

*English summary:* Single optional-component download. Base app is independent.
Pressure 0.7 supports Lightning Trackpad 2 USB/Bluetooth, presets, silent
clicks, guarded dragging and explicitly enabled automatic reconnection. Mutter
Test7 supplies opt-in dynamic finger scrolling and pointer physics, restricted
to the exact Zorin package version. Profiles are suggestions, not measured
calibration. Keep a second mouse; verify snapshots and original packages before
any compositor test. Software is a pre-release and hardware verification is
limited to one setup.
