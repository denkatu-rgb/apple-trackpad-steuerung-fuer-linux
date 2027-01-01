# Tracky – vereinfachter Profilabgleich

## Jetzt umgesetzt (Vorschläge, nicht gemessen)
- Neue Programme werden weiterhin erkannt. Ein erneuter Abgleich bekannter
  Programme muss ausdrücklich gestartet werden und verändert keine bestehenden Profile.
- Ähnliche Browserfamilien nutzen ein vorhandenes Profil oder den Median mehrerer
  eng übereinstimmender Referenzen. Bei breiten Kategorien werden mindestens zwei
  passende Referenzen benötigt. Streuung je Achse höchstens 15 %; sonst global.
- Andere Gruppen übernehmen ohne ausreichende Evidenz keine willkürlichen Faktoren.
- Gruppen und Feinregler sind eingeklappt. Eine vorhandene Referenz kann ausgewählt
  werden; übernommen wird erst nach Bestätigung. Neu entstandene manuelle Werte
  werden beim Speichern erneut berücksichtigt. Keine App wird gestartet.
- Die alte Inventur bleibt erhalten; unbekannte oder unklare IDs werden nicht automatisch
  zugeordnet. Vorhandene manuelle Profile werden grundsätzlich nie überschrieben.

## Forschung und weiterer Weg
Touchpad Speed Control bietet eine einmalige Referenzmessung mit zwei unterschiedlich
langen virtuellen Gesten und Bildverschiebungsmessung. Die zweite Messung hilft,
scrollbare Inhalte von Rändern und uneindeutigen Bewegungen zu unterscheiden.
Quelle: https://github.com/ritesh-777/touchpad-speed-control (README, Abschnitt
Matching Apps Automatically; GPL-3.0). Trackys Implementierung ist eigenständig,
keine Übernahme des Quellcodes. Der lokale GJS-Prototyp prüft die Messmathematik
sowie die Reihenfolge der Messschritte. In GNOME 46 ist die virtuelle Scroll-
Benachrichtigung ohne fest gebundenes Zielfenster nicht sicher genug für eine
unbeaufsichtigte Anwendung. Deshalb keine automatischen Eingaben an echte Benutzerfenster
und kein Zugriff auf deren Inhalt in diesem App-Paket.

Alternative: Die AT-SPI-Werteschnittstelle stellt aktuelle und Grenzwerte
zugänglicher Bedienelemente bereit, garantiert aber keine einheitlichen Pixel-Einheiten
über verschiedene Programme: https://gnome.pages.gitlab.gnome.org/at-spi2-core/devel-docs/doc-org.a11y.atspi.Value.html
Eine echte Messung bleibt ein getrenntes Entwicklungsziel: gezielt gewähltes Fenster,
klare Benutzerfreigabe, gültige tatsächliche Messung, lokales flüchtiges Ergebnis,
Abbruch bei Fokuswechsel, Sperre oder Eingabe. Gemessene und geschätzte Referenzen
müssen getrennt bleiben. Keine Anpassung ohne Zustimmung.
