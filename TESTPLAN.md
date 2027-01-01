# Prüfschritte für 1.1

1. Auf Zorin mit GNOME 46 und Wayland installieren, ab- und anmelden.
2. App öffnen und den Erweiterungsstatus prüfen. Bei einem Upgrade von 1.0
   Sicherung der früheren Benutzererweiterung und erneute Anmeldung prüfen.
3. Zeigergeschwindigkeit und Schalter in GNOME ändern. Die Übersicht und
   Regler der App müssen die Änderungen anzeigen.
4. Fenster mit drei Fingern an der Titelleiste bewegen und an Kanten sowie
   Ecken vergrößern. Ziehgeschwindigkeit ändern und erneut prüfen.
5. In GNOME Dateien einen Testordner und eine entbehrliche Testdatei anlegen.
   Mit drei Fingern vom Symbol in den Testordner ziehen. Loslassen muss die
   Ablage beenden. Auch zwischen zwei Fenstern und mit ausgeschalteter
   Ordnergeste prüfen.
6. Geste während des Ziehens abbrechen und die Erweiterung deaktivieren.
   Die Maustaste darf nicht gedrückt bleiben.
7. Einstellungen sichern und laden. Paket entfernen und prüfen, dass der
   Autostart und die Systemerweiterung entfernt sind.

## Zusätzliche Prüfung für 1.2

1. Nach Upgrade ab- und anmelden. In der App Version und Status prüfen.
2. Einen entbehrlichen Testordner auf dem Desktop mit drei Fingern ziehen.
   Position nach Loslassen und nach erneuter Anmeldung prüfen.
3. Datei zwischen Desktop und GNOME Dateien ziehen. Verhalten beim Ablegen
   und bei Abbruch prüfen.
4. Desktop-Ziehen ausschalten. Drei-Finger-Ziehen in GNOME Dateien muss
   weiterhin funktionieren.
5. Mit geöffnetem Fenster über dem Desktop prüfen, dass nur das sichtbare
   Fenster angesprochen wird.

## Version 1.3

1. App öffnen und im Zoom-Testfeld mit zwei Fingern zoomen. Bestehende
   Zoomgesten in anderen Apps prüfen.
2. GNOME-Bildschirmlupe nur bei Bedarf aktivieren und Faktor testen.
   Anschließend wieder ausschalten.
3. Firefox vollständig schließen. Im passenden Profil optional z. B.
   vertikal 75 % speichern, Firefox starten und eine lange Seite scrollen.
   Bei Bedarf mit 100 % zurücksetzen. Auch das Mausrad prüfen.
4. Drei-Finger-Ziehen auf Desktop und im Dateimanager erneut prüfen.

## Version 1.0.5

1. Zeiger auf die Titelleiste setzen und mit drei Fingern das Fenster ziehen.
2. Prüfen, ob der Zeiger den ursprünglichen Abstand zur Fensterecke behält.
3. Ziehgeschwindigkeit ändern und erneut prüfen.
4. Mitführen in der App ausschalten und den früheren Zustand prüfen.
5. Fenster an Bildschirmränder und bei mehreren Monitoren bewegen.
6. Desktop- und Datei-Ziehen erneut prüfen.

## Version 1.0.5 · Vier-Finger-Swipes

1. Nach Installation ab- und anmelden und Erweiterungsstatus prüfen.
2. Vier Finger nach oben bewegen und loslassen. Die Übersicht soll erscheinen.
3. Nach unten streichen. In der Übersicht soll sie schließen. Im normalen
   Desktop soll ein Fensterwähler für die aktive App erscheinen.
4. Links und rechts zwischen vorhandenen Arbeitsflächen wechseln.
5. Empfindlichkeit verstellen und kurze sowie lange Swipes testen.
6. Vier-Finger-Swipes ausschalten und Drei-Finger-Ziehen erneut prüfen.
7. Bei fehlender Reaktion prüfen, ob das Trackpad vier Finger meldet und
   ob andere Gestenerweiterungen aktiv sind.

## Version 1.0.6 – Reglerschutz
- Über einem Regler in der laufenden App scrollen: der Regler bleibt zunächst unverändert; die Seite kann weiter scrollen.
- Fortlaufendes Scrollen während der 300-ms-Frist darf auch nach Fristablauf den Wert nicht verändern.
- Zeiger 300 ms ruhig über dem Regler halten, dann mit Mausrad verstellen.
- Klicken, Ziehen, Pfeiltasten und externe Einstellungsänderungen reagieren direkt.
- Beide systemweiten Mutter-Regler auf 0,02 und 3,00 stellen; Sicherung und Wiederherstellung testen.

## Version 1.0.7 – Kompakte Oberfläche
- Standardfenster 480 × 440; vier direkt erreichbare Reiter, vertikale Rollfläche nur bei Platzbedarf.
- Alle bisherigen Regler, Schalter und Sicherungsfunktionen sind erreichbar; Tooltip-Erläuterungen und 300-ms-Schutz prüfen.
- Scrolltempo auf Standardwerte zurücksetzen. Unterschiedliche Ausgangsgeschwindigkeiten von Anwendungen bleiben möglich.

## 1.0.30 / 0.7 release checks
- Current app built and exercised with a memory-GSettings private GTK/DBus
  preview; previews cannot talk to the installed pressure service. Pointer,
  profile preservation, dynamic controls, backup/Undo, sound and presets passed.
- Pressure module's 16 Python tests passed: button lifecycle, release hysteresis,
  limited drag pressure handling, authenticated socket commands, private config,
  USB/BT selection, rejecting ambiguity and bounded pretransition retries.
- USB and Bluetooth Lightning tested on one physical system: scroll/pointer,
  click pressure, silent click, held drag, Bluetooth power-off/on and successful
  reactivation after a pretransition finger-contact deferral.
- The combined install menu was tested with mock apt/sudo and no real changes:
  basis-only plan, declined confirmation, no autostart on new optional pressure
  installation, deliberate retain step, and secure selection. Package hashes,
  archive integrity, desktop launcher and script syntax checked.
- The combined installer has **not** been run end-to-end on another clean
  machine. Users should use a VM and report issues. Mutter Test7 was built and
  privately started in a VM, but no complete distribution test suite was run.
