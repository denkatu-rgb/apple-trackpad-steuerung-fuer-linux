# Apple Trackpad Steuerung für Linux 1.0

GNOME-App für Drei-Finger-Fensterziehen und Größenänderung an Fensterecken
und -kanten. Die App stellt Zeiger- und Ziehgeschwindigkeit sowie
GNOME-Trackpad-Schalter ein und kann Einstellungen sichern und laden.

## Installation

Die .deb-Datei aus dem Release für Zorin installieren. Danach
„Trackpad-Steuerung“ öffnen und bei Bedarf „GNOME-Erweiterung einrichten“
wählen. Anschließend abmelden und erneut anmelden.

## Unterstützungsstand

Ziel ist Zorin mit GNOME Shell 46 und Wayland. Ubuntu 24.04 mit GNOME 46
ist ein Kandidat für weitere Tests. Andere GNOME-Versionen und KDE werden
derzeit nicht unterstützt. Der vollständige Installationstest auf mehreren
Distributionen steht noch aus. Ein systemweiter Scrollregler ist im normalen
Paket nicht enthalten. Die Benutzererweiterung bleibt beim Entfernen des
Debian-Pakets bestehen.

## Bauen und prüfen

Für den Paketbau werden dpkg-deb, glib-compile-schemas und die üblichen
Unix-Werkzeuge benötigt. `sh build.sh` erzeugt das .deb unter build/.
Für die App werden Python 3, PyGObject, GTK 4 und GNOME Shell 46 benötigt.
TESTPLAN.md enthält die Prüfschritte für echte Trackpads.

## Mitwirken

Fehlerberichte bitte mit Distributionsversion, GNOME-Version, Sitzungstyp
und Trackpad-Modell einreichen. Keine persönlichen Einstellungen oder
vollständigen Logs ungefragt veröffentlichen.

Der Code steht unter GPL-2.0-or-later. Lizenztext siehe LICENSE.
