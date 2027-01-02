# Tracky für KDE / Tracky for KDE – 0.8 (Entwicklungsvorschau)

**Separat von der Zorin/GNOME-Ausgabe.** Getestete Konfiguration: KDE neon 24.04 (noble), Plasma/KWin 6.8.4, Qt 6.12.0, Wayland, Apple Magic Trackpad 2 Lightning (USB). Stand 2. Januar 2027. Nicht als allgemeines Installationspaket freigegeben.

## Was funktioniert?

- Native KWin-Einstellungen für Zeigergeschwindigkeit, Scrolltempo, Beschleunigung, natürliche Scrollrichtung und Tippgesten. Tracky ändert nur bewusst bestätigte, unterstützte Werte der Apple-Gerätegruppe.
- Optionale KWin-Erweiterungen für programmspezifischen Scrollausgleich, geschwindigkeitsabhängige Kurve und sanften Anlauf (bis 6 Sekunden). Horizontales Scrollen und Mausrad bleiben in diesen Erweiterungen unangetastet.
- Erkennung installierter sichtbarer Programme und neuer Einträge, Referenz- und Profilvorschläge; keine universelle automatische Messung beliebiger Programme. Manuelle Profile werden geschützt.
- Druckmodul-Schnittstelle für das getrennte optionale Druckmodul 0.7; der dauerhafte Druckdienst wurde auf dem KDE-Hauptsystem nicht aktiviert.
- **Native Drei-Finger-Ziehfunktion** (Fenster verschieben, Markieren und Drag-and-Drop), ohne eigene Eingabeinjektion. Einfacher Tipp-Klick und Doppeltippen-Ziehen wurden mit der korrigierten libinput-Version gemeinsam geprüft.
- Schalter für die Erweiterungen; gespeicherte Aktivierung beim Anmelden. Die PyGObject-Oberfläche selbst muss nicht im Hintergrund offen sein.

### Wichtiger Treiberbefund

libinput 1.31.1 kann langsame Drei-Finger-Bewegungen fehlerhaft als schnelle Wischgesten erkennen. Die Upstream-Korrektur ist ab 1.31.2 enthalten:
[libinput commit fdd43a4f](https://cgit.freedesktop.org/wayland/libinput/commit/src/evdev-mt-touchpad-gestures.c?id=fdd43a4fcdc5d0c68e9c10b73804e170bf079ed4).
Die Wartungsversion **1.31.3** wurde zunächst privat in einer VM gebaut und nur in deren KWin-Prozess geladen. Danach wurde genau dieselbe Bibliothek in einem vom Systempaket getrennten, root-geschützten Verzeichnis ausschließlich für KWin einer Testinstallation eingesetzt. Die Paketmanager-Dateien blieben unverändert. Das ist eine vorübergehende Testlösung, kein empfehlenswerter allgemeiner Treiberaustausch.

Für andere Systeme: bevorzugt die offizielle korrigierte libinput-Version der eigenen Distribution verwenden. Die Kompatibilität zusätzlicher Module muss separat geprüft werden. Keine Pakete für GNOME/Zorin in KDE installieren.

## Quellcode, Ausführen und Bauen

Die **native Oberfläche** kann in einer passenden Wayland-Sitzung mit Python 3, PyGObject/GTK3, Gio sowie den KDE-Werkzeugen qdbus6, kreadconfig6, kwriteconfig6 gestartet werden:

```sh
cd kde
python3 tracky_kde.py
python3 -m unittest discover -s . -p 'test_*.py'
```

Der Start liest die Geräteeinstellungen. Änderungen werden erst nach ausdrücklichem Übernehmen oder Betätigen eines Modulschalters gesetzt.

Die optionalen C++-Module liegen getrennt unter `kwin/cloud-test`, `kwin/curve`, `kwin/ramp` und `kwin/drag`. Sie sind standardmäßig deaktiviert und wurden mit den **genauen** KWin-6.8.4- und Qt-6.12.0-Entwicklungsbibliotheken, ECM, CMake und C++23 kompiliert. Für `drag` wird libinput ≥1.31 benötigt; `device.h` ist der öffentliche KWin-Header des Tags v6.8.4, mit seiner eigenen GPL-Lizenz-/Urheberangabe.

Beispiel-Build nur in einer Test-VM:

```sh
cmake -S kwin/drag -B build-drag
cmake --build build-drag
ldd -r build-drag/tracky_kwin_drag.so
```

Die Python-Kompatibilitätsprüfung pinnt Versionen und Prüfsummen der konkret geprüften Module. Eigene Builds besitzen in der Regel andere Prüfsummen; einen kompatiblen, überprüften Build und eine passende Prüfsummenfreigabe erarbeiten, nicht die Schutzprüfung blind entfernen. Es werden hier **keine vorgebauten Systemmodule oder privaten Installationsarchive** verteilt. Die vorhandene Zorin-Release-Datei ist nicht der KDE-Installer.

Der private libinput-Prototyp wurde aus dem [offiziellen 1.31.3-Quellarchiv](https://gitlab.freedesktop.org/libinput/libinput/-/archive/1.31.3/libinput-1.31.3.tar.gz) mit Meson und Ninja gebaut. `kwin/private-libinput/kwin-launcher` dokumentiert die versions- und prüfsummenbegrenzte Startidee der Testinstallation; **keine automatische Installation**. Bei einem Fehler in KWin kann die grafische Anmeldung ausfallen. Vor allen Experimenten eine Wiederherstellungsmöglichkeit, zweite Maus und Test-VM bereitstellen. Auf der Testinstallation führte ein separat vorbereiteter Rückweg zur normalen KWin-Startdefinition zurück. Offizielle Updates nicht blockieren. Private Bibliothek nach Verfügbarkeit des offiziellen korrigierten Pakets ablösen.

## Tests und Grenzen

[TEST-RESULTS.md](TEST-RESULTS.md) – konkrete Messergebnisse, Grenzen und Testaufbau. Kein vollständiger Distro-, Hardware-, Bluetooth- oder langfristiger Stabilitätstest. Fehlerberichte bitte mit Modell, Anschlussart, KDE-/libinput-Version und reproduzierbaren Schritten, keine privaten Einstellungen, Geräteadressen oder Rohprotokolle.

## Entstehung und Lizenz / Transparency

Dieses Projekt wurde von einem Linux-Nutzer ohne eigene Programmierkenntnisse initiiert und in der Praxis getestet. Code und technische Untersuchungen entstanden mit ChatGPT/KI-Unterstützung. Erfahrene Entwickler sind ausdrücklich willkommen, den Code zu überprüfen, Fehler zu melden und Verbesserungen beizutragen. Kein Apple-Code, keine Apple-Freigabe. GPL-2.0-or-later für die KDE-Projektdateien; siehe [Projektlizenz](../LICENSE) und die jeweiligen Quellcode-Hinweise. Der KWin-Header behält seine ursprüngliche Urheberangabe.

**English:** This is a separate, source-only KDE Wayland development preview initiated and tested by a Linux user with no programming background, with ChatGPT-assisted implementation. Tested on KDE neon 24.04, KWin 6.8.4, Qt 6.12.0 and Magic Trackpad 2 USB. Native three-finger drag and tap-to-click worked together with libinput 1.31.3 in a VM and on the tester's actual desktop; no system library was replaced. Optional KWin plugins are version/hash-pinned and are not general-purpose packages. Prefer official distribution packages, keep rollback options, and test in a VM. See the [test report](TEST-RESULTS.md). Reviews and contributions welcome.
