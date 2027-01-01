# Mac-ähnliches Trackpad-Verhalten – Recherche und Entwicklungsplan

Stand 29.12.2026. Nur öffentlich dokumentierte Verfahren und eigene Implementierung; keine Apple-Treiber, kein fremder Quellcode übernommen.

## Technische Quellen

- [Apple-Gesten](https://support.apple.com/de-at/102482), [Zeigersteuerung](https://support.apple.com/guide/mac-help/unac899/mac): Tippen, Sekundärklick, Scrollen, Zoom, Drehen, Seitennavigation, Drei-Finger-Ziehen, Übersicht und Arbeitsflächen; Force Touch benötigt entsprechende Hardware. Apple bietet Scrolltempo und Trägheit, aber keine öffentlich belegte exakte aktuelle Beschleunigungskurve.
- [Apple NSEvent momentumPhase](https://developer.apple.com/documentation/appkit/nsevent/momentumphase): präzise Ereignisse mit Momentum-Phase und abnehmenden Deltas, an das ursprüngliche Ziel gerichtet.
- [Quinn et al., UIST 2012](https://gery.casiez.net/publications/UIST2012-scrolling.pdf): historischer generischer Mac-Scrolltreiber glättete acht Ereignisse, gewichtet nach Bewegung und Zeit. Nicht Beweis für heutige Trackpad-Firmware. Unsere zeitabhängige Smoothstep-Anlauframpe ist eigenständig.
- [libinput Scrollen 1.24](https://wayland.freedesktop.org/libinput/doc/1.24.0/scrolling.html), [Gesten](https://wayland.freedesktop.org/libinput/doc/1.24.0/gestures.html): Schwelle zum Beginn, Ende per Scroll-Stop, Momentum Sache des jeweiligen Widgets. Hold kann Momentum stoppen.
- [Wayland Scroll Factor](https://github.com/daniel-g-carrasco/wayland-scroll-factor) (MIT): alternative user-level Preload-Architektur für Scrollachsen und Pinch-Zoom/Rotation. Kein Mutter-Austausch, aber Eingriff in GNOME-Shell-Sitzung; nicht parallel mit unserem Mutter-Patch betreiben. Kompatibilität in einer separaten VM prüfen.
- [Touchpad Speed Control](https://github.com/ritesh-777/touchpad-speed-control) (GPL-3.0): Profile und Messkalibrierung pro Anwendung, Cursor-Ziel statt nur Tastaturfokus. Unser GPL-2.0-or-later Projekt übernimmt keinen Code; der eigene Ansatz arbeitet im Mutter-Wayland-Zielpfad.
- [rinertia](https://github.com/JimMoen/rinertia) (MIT): erzeugt Momentum über evdev/uinput. Privilegien für Eingabegeräte und mögliche Dopplung mit anwendungseigenem Momentum sind für dieses Projekt unerwünscht. Keine Installation oder Geräteberechtigungen.
- [libinput FAQ](https://wayland.freedesktop.org/libinput/doc/latest/faqs.html): nachträglich erzeugte Scrollereignisse können beim Zielwechsel in falschem Fenster landen. Darum Momentum nicht als ungezieltes Mausrad simulieren.

## 1.0.9 – implementiert, noch experimentell

1. Unabhängige horizontale und vertikale Geschwindigkeiten wie zuvor.
2. Anlauf von 0 bis 300 ms; 0 unverändert, zunächst 100–120 ms testen. Erste Bewegung sofort mit 35 % der eingestellten Geschwindigkeit, danach Kurve zur vollen Geschwindigkeit, keine verzögert abgespielten Bewegungen. Getrennte Achsen und Gerätezustände; neue Geste, Richtungstausch, längere Pause oder Stop setzen zurück. Nur Finger-Scrollen.
3. Programmprofile: pro Anwendung getrennte relative Faktoren 0,10–3,00; allgemeine Faktoren bleiben unverändert. Tatsächlicher Wayland-Empfänger bestimmt Profil. GTK-App-ID, Sandbox-ID, WM_CLASS (normalisiert) werden geprüft. Keine Garantie für Paketvarianten; Profile werden erst nach Klick übernommen.
4. Rechtsklick-/Mehrfingertippen, Zeigerbeschleunigung, Tipp-Ziehen, Ziehsperre und Tastatur-Unterdrückung in der App gebündelt.
5. Sicherung umfasst die neuen Einstellungen; alte Sicherungen bleiben lesbar. Neue Modulfunktionen werden nur angezeigt, wenn Schema verfügbar ist. Keine Systembibliotheken im normalen DEB.

## Weiterentwicklung und Abnahmekriterien

- Vollständige Zorin-Pakete in VM bauen, neue Version nur dort installieren. Getrennte VM-Kopie oder Snapshot; kein Hauptsystem-Upgrade vor Hardwaretest.
- A/B: 0/80/120/200 ms, kurze langsame und schnelle Wischbewegungen, Richtungswechsel, Stop, beide Achsen, mehrere Geräte und Mausrad unverändert. Dateimanager, Firefox, Brave; Profile nur für jeweiliges Ziel prüfen. Beim Wechsel zu Standard/Übersicht darf kein Profil hängen bleiben. Unterschiedliche Ausgangsgeschwindigkeit zunächst messen (gleiche Bewegung, Pixelweg in Referenzseiten) und relative Korrekturen wählen.
- Momentum: zunächst messen, welche Apps schon einen Fling erzeugen. Eigener opt-in experimenteller Pfad erst nach Proof-of-concept: Ende nicht doppelt an Client weiterreichen, abklingende Deltas an ursprüngliches Fenster, Zeitlimit und sofortiger Abbruch bei neuer Berührung, Maus-/Fensterwechsel, Tastendruck, Sperren, Geräteverlust und Profilwechsel; keine Injection in beliebige Fenster. Apps mit eigener Trägheit nicht doppelt beschleunigen. Native Werkzeugkasten-/Browserparameter als alternative Lösung prüfen; keine globalen Versprechen ohne Messung.
- Zoom- und Rotationssensitivität auf unterstützten Anwendungen vergleichen; Smart-Zoom, Seitennavigation, Desktop/Apps-Pinch, App-Exposé getrennt prüfen. GNOME-Standardgesten nicht versehentlich überschreiben. Drei-Finger-Ziehen und vorhandene Vier-Finger-Gesten regressionsprüfen. Force Touch/Haptik beim batteriebetriebenen Magic Trackpad 1 technisch nicht nachrüstbar.
- Einfache Installation und Rückkehr; Sicherheitsupdates nicht blockieren. Lizenztexte und vollständigen korrespondierenden Quellcode bei späterer Veröffentlichung mitliefern. Keine Übernahme unveröffentlichter Apple-Software. Die genannten Projekte werden nur als technische Referenzen verwendet; bei etwaiger späterer Übernahme genaue Lizenz und Urheberhinweise neu prüfen.


## 1.0.10 – Praxistest am 29. Dezember
Der Testnutzer spürt bei exakt 300 ms ein langsameres Anlaufen, wünscht aber eine längere Kurve. Schema bis 1000 ms, dynamische App-Grenze (alte Schemata weiterhin bis 300 ms), unveränderte Rampenfunktion. Erst 600 ms, dann bei Bedarf 1000 ms testen.


## 1.0.11 – längerer Regelbereich
Der Testnutzer empfindet 1000 ms deutlich angenehmer, möchte längeres Anlaufen. Bereich 0–3000 ms, Test 1500–2000 ms. Initiale Dämpfung bleibt unverändert (35%).


## 1.0.12 – unabhängiger Momentum-Prototyp
Der Entwickler von https://github.com/Attacktive/htx-trackpad#scrolling berichtet Messungen an einem MacBook Pro Mac16,8 mit Standardscrolltempo: ca. 6 Punkte/mm langsam, ca. 11 Punkte/mm schnell, Momentum startet mit Faktor 2,4 der letzten 50 ms und Zeitkonstante 224 ms. MIT-Projekt; hier nur Messwerte als Referenz, kein Quellcode übernommen. Eigenes Modell integriert exponentielle Abklingkurve in realer Zeit. Chromium verarbeitet kontinuierliche Ereignisse als feine Scrollbewegung und cancelt native Fling bei neuen Ereignissen: https://chromium.googlesource.com/chromium/src/+/5e11b3b15bd7a46469d32a749635a0a1d54821fd/ui/ozone/platform/wayland/host/wayland_event_source.cc . Nur im explizit gewählten App-Fenster, ohne Veränderung des physischen Finger-Stopps; auf Pointer-/Tastatur-/Hold-/Fokusereignisse abbrechen. Native Apps können sich unterscheiden; zuerst VM testen, Standard leer. Keine Behauptung über Apples exakte proprietäre Funktion, erster eigener empirisch motivierter Test.


## 1.0.13 – Reserve und Randtest
User bestätigt das Ausrollen 1.0.12 als sehr gut, wünscht mehr Reglerreserve; Anlauf bis 6000 ms. Randfedern getrennte Funktion, da Mutter nicht weiß, wann z.B. eine Webseite endet. Chromium-Quellen enthalten ElasticOverscroll, Linux-Testpaket mit separatem Brave-Profil läuft.


## 1.0.14 – Browser-Randfedern
Der Testnutzer bestätigt den separaten Brave-Origin-Test mit --enable-features=ElasticOverscroll --ozone-platform=wayland als fast perfekt. Eigenes Startfeld nutzt Chromium-Funktion, ohne Browserprofil/Standardbrowser zu ersetzen; vollständig schließen erforderlich. Quelle https://chromium.googlesource.com/chromium/src/+/refs/heads/main/third_party/blink/web_tests/VirtualTestSuites . Firefox aktiviert Overscroll ab Version 130 standardmäßig auf Linux: https://bugzilla.mozilla.org/show_bug.cgi?id=1752246 . Die zwei dokumentierten nativen Optionen apz.gtk.kinetic_scroll.enabled und apz.overscroll.enabled werden nur nach ausdrücklichem Speichern im gewählten Firefox-Profil verwaltet; kein Mutter-Ausrollfallback für Firefox. Quelle https://raw.githubusercontent.com/mozilla-firefox/firefox/main/modules/libpref/init/StaticPrefList.yaml .
