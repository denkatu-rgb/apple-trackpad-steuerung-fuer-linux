# Apple-Trackpad-Gesten im Vergleich zu Version 1.2

Stand der Anleitung am 27. Dezember 2026. Grundlage sind Apples öffentliche
Mac-Anleitungen. Die verfügbaren Gesten hängen von macOS-Version, Trackpad
und den gewählten Optionen ab. Die Linux-Spalte beschreibt den Code und
bekannte GNOME-Funktionen. Eine praktische Prüfung aller Kombinationen steht
aus.

## Trackpad-Gesten

| Apple-Geste | Stand unter Zorin / GNOME 46 |
| --- | --- |
| Ein Finger tippen, klicken | GNOME-Tippen zum Klicken ist in unserer App schaltbar. Physischer Klick hängt vom Gerät ab. |
| Zwei Finger klicken oder tippen, Rechtsklick | GNOME kann Sekundärklick anbieten. Unsere App hat dafür keinen eigenen Regler. |
| Zwei Finger auf/ab, scrollen | GNOME-Zwei-Finger-Scrollen und natürliche Richtung sind schaltbar. Kein globaler Scrolltempo-Regler im Paket. |
| Zwei Finger auseinander/zusammen, Zoom | Nicht von unserer App implementiert. Unterstützung hängt von Anwendung und Eingabeverarbeitung ab. |
| Zwei Finger drehen, Objekt drehen | Nicht von unserer App implementiert. Anwendung muss dies unterstützen. |
| Zwei Finger doppeltippen, intelligenter Zoom | Fehlt. Benötigt passende Unterstützung in der jeweiligen Anwendung. |
| Zwei Finger links/rechts, vorige/nächste Seite | Nicht von unserer App implementiert. Browser können eigene Gesten anbieten. |
| Vom rechten Rand mit zwei Fingern nach links, Mitteilungszentrale | Keine entsprechende Zuordnung in unserer App. |
| Drei Finger ziehen | Fensterleisten und Fensterkanten sind angepasst. Ziehen in GNOME Dateien funktionierte laut Rückmeldung mit 1.1. Desktop-Symbole sind in 1.2 experimentell ergänzt. |
| Drei Finger tippen, Nachschlagen und Datenerkennung | Fehlt. |
| Daumen und drei Finger auseinander, Schreibtisch zeigen | Keine entsprechende Geste in unserer App. |
| Daumen und drei Finger zusammen, Apps anzeigen | Keine entsprechende Geste in unserer App. |
| Vier Finger nach oben, Mission Control | GNOME bietet eine eigene Übersicht. Eine identische Zuordnung wird von unserer App nicht eingerichtet. |
| Vier Finger nach unten, App-Exposé | Keine entsprechende Zuordnung in unserer App. |
| Vier Finger links/rechts, Schreibtische/Vollbild-Apps | GNOME hat Arbeitsflächenwechsel. Die konkrete Geste und Fingerzahl hängen von der Umgebung ab. Unsere App richtet sie nicht ein. |

Apple weist darauf hin, dass bei manchen macOS-Versionen drei statt vier
Finger für die letzten drei Gesten verwendet werden. Die Apple-Anleitung
beschreibt Drei-Finger-Ziehen teils mit Klick/Tippen zum Ablegen. In unserer
App endet Ziehen beim Loslassen. Die Fenstergrößenänderung an Kanten ist
eine eigene Zusatzfunktion.

## Weitere Optionen aus Apples Bedienungshilfen

| Option | Stand |
| --- | --- |
| Doppelklickgeschwindigkeit | Kein Regler in unserer App. |
| Ordner beim Darüberhalten öffnen und Wartezeit einstellen | Keine eigene Einstellung. Verhalten hängt vom Dateimanager ab. |
| Scrollen ein/aus | Zwei-Finger-Scrollen ist schaltbar. |
| Scrollträgheit und Scrolltempo | Kein entsprechender globaler Regler im Paket. |
| Ziehen ohne oder mit Ziehsperre nach Doppeltippen | Nicht implementiert. |
| Drei-Finger-Ziehen | Für Fenster und GNOME Dateien umgesetzt, Desktop experimentell. |

Kraftklick und haptisches Feedback erfordern passende Hardware. Das ältere
Apple-Trackpad mit Batterien bietet kein Force Touch. Die App erzeugt keine
Force-Touch-Funktion.

## Quellen

- [Apple: Multi-Touch-Gesten auf dem Mac verwenden](https://support.apple.com/de-de/102482)
- [Apple: Mit drei Fingern bewegen aktivieren](https://support.apple.com/de-de/102341)
- [Apple: Zeigersteuerung in den Bedienungshilfen](https://support.apple.com/guide/mac-help/unac899/mac)

## Nächste sinnvolle Tests

Desktop-Ziehen zunächst mit einem entbehrlichen Testordner prüfen. Wenn
Symbole nicht reagieren, kann die Desktop-Erkennung der verwendeten
Erweiterung abweichen. Den Schalter „Drei Finger auf dem Desktop ziehen“
bei unerwünschtem Verhalten ausschalten. Dateimanager-Ziehen bleibt separat
einstellbar. Die neue Desktop-Geste wurde noch nicht auf echter Hardware
bestätigt.
