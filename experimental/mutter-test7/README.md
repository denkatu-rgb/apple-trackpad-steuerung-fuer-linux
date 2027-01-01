# Tracky – Dynamisches Scrollen (Mutter Test7)

Ziel: Langsame präzise Fingerbewegungen beibehalten, schnelle kurze Bewegungen
nicht durch den bisherigen zeitbasierten Scrollanlauf unnötig abbremsen.

## Analyse des bisherigen Verhaltens

Mutter test6 verarbeitet libinput-Finger-Scrolldeltas zunächst durch eine
zeitabhängige Smoothstep-Anlaufkurve (35 % auf 100 %) und danach mit
horizontalem/vertikalem sowie ggf. Programm-Faktor. Das ist keine
Geschwindigkeitsbeschleunigung. Bei einer Anlaufdauer von rund 2 Sekunden
bleibt ein typischer schneller 100–200-ms-Wisch bei ca. 35–37 % der
eingestellten Geschwindigkeit, während längere Wischgesten bis 100 % erreichen.
Firefox' aktive GTK-Pixel-Pangesten sind linear; native kinetische Animation
läuft erst nach dem Loslassen. Der derzeit deaktivierte Mutter-Ausrollmodus
ist daher nicht Ursache einer aktiven Geschwindigkeitsbremse.

Quellen:

* https://raw.githubusercontent.com/mozilla-firefox/firefox/main/widget/gtk/nsWindow.cpp
* https://raw.githubusercontent.com/mozilla-firefox/firefox/main/gfx/layers/apz/src/AsyncPanZoomController.cpp
* https://wayland.freedesktop.org/libinput/doc/1.25.0/pointer-acceleration.html
* https://cgit.freedesktop.org/wayland/libinput/commit/src/evdev-mt-touchpad-gestures.c?id=93135c201223c2e8f6a66ba1f0d95b1022f51790

## Test7-Experiment (eigene Implementation)

* Vor dem bisherigen Anlauf und allen Faktoren wird aus libinput-Scrollwerten
  und Sensor-Zeitstempeln eine Geschwindigkeit bestimmt, pro Eingabegerät.
  Einheiten sind normierte libinput-Scrolleinheiten pro Sekunde, NICHT
  Millimeter pro Sekunde; die hier verwendeten Schwellen 100/1600 sind
  zunächst experimentell und nicht am konkreten Trackpad ausgemessen.
* 24 ms EMA glättet Geschwindigkeit zeitabhängig und unabhängig von
  der Sensormeldenrate; Pause, Zeitstempelfehler, Richtungswechsel, Ende,
  deaktivierter Zustand und Modifikator-Scrollen setzen Zustand zurück.
* Eine stetige Smoothstep-Verstärkung ist bei langsamen Bewegungen 0 und
  erreicht bei sehr schnellen Bewegungen 1. Schnelle Bewegungen umgehen
  anteilig den bisherigen Zeit-Anlauf und werden zusätzlich verstärkt.
  Die Verstärkung erreicht eine obere Grenze (2,5-fach bei Stärke 1),
  **die Scrollgeschwindigkeit selbst wird aber nicht begrenzt**:
  doppeltes schnelles Eingabetempo liefert doppeltes Ausgabetempo.
* Nur aktive Finger-Scrollereignisse. Rad/Continuous/Pointer/Pinch/Gesten,
  natürliche Richtung, Stop-Flags, bestehende globale und pro-App-Faktoren,
  per-App-Ausrolllogik und bestehende Profile unverändert. Shift/Ctrl/Alt/Super
  sowie weitere Modifikatortasten (außer Caps- und Numlock) oder gedrückte
  Maustasten deaktivieren den NEUEN Geschwindigkeitsboost für das Ereignis;
  das alte Verhalten bleibt dabei bestehen.
* Der Modus erzeugt keine eigenen Scroll- oder Eingabeereignisse und
  verändert kein libinput-Profil. Der Mac-Zeigermodus bleibt unverändert.

## Einstellungsoberfläche

Schema org.gnome.mutter.trackpad-scroll:

* dynamic-scroll-enabled (bool, Standard **false**): "Dynamisches Scrollen"
* dynamic-scroll-strength (double, 0.0..2.0, Standard 1.0): optionaler
  Expertenregler 0–200 %. 0 ergibt exakt das bisherige Verhalten.
  Für den erstmaligen Hardwaretest vorsichtig mit 40–50 % beginnen,
  denn bei sehr langem eingestelltem Anlauf kann ein schneller Wisch
  gegenüber dem bisherigen Verhalten erheblich schneller werden.
* Geschwindigkeit, Anlauf und die sonstigen Einstellungen wirken wie
  bisher, bei schneller Fingerbewegung wird der Anlauf jedoch absichtlich
  abgemildert. Eine Erhöhung der Stärke betrifft primär schnelle Bewegungen.

## Mathematische Tests

`cc -std=c11 -Wall -Wextra -Werror -pedantic -fsanitize=undefined -o test_dynamic_scroll test_dynamic_scroll.c -lm && ./test_dynamic_scroll`

Testwerte für unveränderten alten Anlauffaktor 0,35: Langsam 0,35;
mittlere Bewegung ca. 1,076; schnell 2,50 bei Stärke 1.0; schnell 4,0 bei
Stärke 2.0. Alle Werte konvergieren identisch für künstliche Sensor-Melderaten
60/125/240 Hz. Richtungen, Stopp, Pause, Richtungswechsel, ungültige Eingaben,
Modifikatoren und exakte unveränderte Ausgaben bei aus/0 % getestet.
Das sind **Modellwerte**, keine empirische Bestätigung der Haptik oder
Frametiming am realen Trackpad.

Das bisherige Test6-System bleibt vollständig erhalten; Test7 muss nach
sicherer vollständiger Paketinstallation und neuer Sitzung explizit aktiviert
werden. Nur ein echter kurzer/rascher Wischvergleich kann zeigen, ob die
gewählten Schwellen und Stärke für den persönlichen Geschmack passen.
