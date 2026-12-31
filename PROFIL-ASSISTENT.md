# Tracky 1.0.19 – Lokaler Vorschlagsassistent für die Grundeinstellung

**Keine automatische Scrollmessung.** Der Prototyp beantwortet die Frage,
welche grafischen Programme auf diesem Rechner als Desktop-Einträge vorhanden
sind. Er startet keine Programme, liest keine Fenstertitel, privaten Dateien,
Anwendungsdaten, Browser-Verläufe oder Bildschirmdaten. Ausschließlich
GIO-Desktop-Metadaten (Sichtbarkeit, Desktop-ID, Anzeigename und Kategorien)
werden auf ausdrücklichen Klick lokal ausgewertet. Anzeigenamen sind niemals
Befehle und werden nicht als Markup oder Anweisungen interpretiert.

Unter Profile ist der Schalter Gruppen-Vorschlagsassistent standardmäßig aus.
Bei Ein kann die Inventur begonnen werden; Scan-Status und Spinner erklären,
dass dies kurz dauern kann. Die Gruppen sind Firefox/Gecko, Chromium-Browser,
andere Browser, Dateimanager, Office/Dokumente, Editoren/Entwicklung,
GNOME/GTK-Indiz, KDE/Qt-Indiz und weitere Anwendungen. Desktop-Kategorien
sind Hinweise, kein Beweis des tatsächlichen Toolkits oder des Scrollverhaltens.

* Vorhandene explizite Profile werden immer erhalten. Unsichtbare oder nicht
  erfasste Anwendungs-IDs bleiben ebenfalls unverändert.
* Wenn passende vorhandene Profile innerhalb einer Gruppe exakt denselben
  Faktor besitzen, kann dieser Benutzerwert als Startvorschlag anderen
  Programmen der Gruppe zugeordnet werden. Das ist keine Messung. Nur identifizierte Browserfamilien werden ggf. vorausgewählt; breitere Gruppen erfordern ausdrückliche Auswahl. Unbekannte bzw. sehr heterogene Gruppen erhalten keine abgeleiteten Referenzwerte.
* Ohne übereinstimmende Referenz gilt 1,00×: keine explizite Ausnahme
  erforderlich, die Anwendung erbt die globale Einstellung.
* Der Benutzer kann je Gruppe beide Faktoren abändern und einzelne Programme
  aus- oder abwählen. Die Vorschau zeigt die genaue Zahl neuer Ausnahmen.
* Nur der explizite Klick auf Vorschläge übernehmen schreibt die ausgewählte
  neue Ausnahmenliste; das Modell liest bestehende Profile unmittelbar davor
  neu und schützt auch inzwischen manuell hinzugekommene Profile.
  Undo kann die letzte Übernahme sicher zurücknehmen. 250 Profile maximal.
* Aus schaltet ausschließlich den **Vorschlagsassistenten** ab. Schon bewusst
  übernommene Profile sind normale explizite Profile und bleiben wie
  manuell erstellte Einstellungen gespeichert. Es gibt keinen behaupteten
  Schalter für eine noch nicht implementierte automatische Messung oder
  automatische laufende Anpassung.

## Nächster Schritt: tatsächliche lokale Messung, kontrolliert und getrennt

Der eigenständige vorhandene GJS-Prototyp in
`work/tracky-calibration-prototype/calibration.js` arbeitet bereits mit
übergebenen Graustufenbildern, ohne Bildschirmzugriff oder Eingabeeinspeisung:

1. `estimateShift(before, after, width, height, axis, limit)` schätzt
   Verschiebungen nur in einem vorhandenen Bildausschnitt. Zu wenig Struktur,
   mehrdeutige Muster, Grenzwerte und sich ändernde Inhalte werden abgewiesen.
2. `confirmDouble(first, second)` benötigt eine zweite, ungefähr doppelte
   reproduzierbare Bewegung mit gleichem Vorzeichen.
3. `proposeFactor(reference, target, referenceFactor, targetFactor)` bildet
   einen relativen Profil-Vorschlag, berücksichtigt vorhandenen Zielfaktor,
   prüft den erlaubten Bereich 0,10–3,00 und schreibt selbst nichts.

Integration erfordert eine getrennte, gezielt geprüfte GNOME-Shell/Mutter-
Komponente. Die GIO-Inventur allein kann keine Fensterbewegung messen.
Zunächst nur ein ausdrücklich gewähltes, geöffnetes Testfenster mit eindeutig
scrollbarem Inhalt und sichtbarem Countdown. Keine Apps automatisch starten.
Für spätere Mehrfachmessung vorher die konkreten Anwendungen bestätigen,
jeweils aktiven Zielbereich sichtbar ankündigen und Abbruch ermöglichen.
Nur der begrenzte ausgewählte Ausschnitt, ausschließlich im Arbeitsspeicher;
keine Aufnahmeablage, Netzübertragung oder Fenstertitel-Erfassung.
Bei Fokus-/Geometrieänderung, realer Benutzereingabe, Tastatur, Sperre oder
abweichendem Ziel sofort abbrechen. Keine künstlichen Events an fremde Fenster.
Zwei langsame, kurze definierte Bewegungen (einmal, doppelt), ausreichend
Stillstand nach jeder Bewegung, getrennte Achsen. Ausroll-, Randfedern- oder
Snap-Effekte dürfen die Messung nicht verfälschen; gegebenenfalls abbrechen,
nicht blind zurückscrollen. Die ursprüngliche Position nur bei verifiziertem
identischem Ziel und nachgewiesener Reversibilität wiederherstellen.
Virtuelle kontinuierliche FINGER-Ereignisse und Renderer-Skalierung müssen
zunächst in einem isolierten Testfenster mit exakt diesem Mutter-Build
gemessen werden; bestehende Profilfaktoren können in diesem Pfad wirken,
physische Start-Rampe und Hardware-Kurve gegebenenfalls nicht.

Langfristig automatische Messprofile getrennt von manuellen speichern,
z. B. unabhängige `auto-app-factors` plus `auto-profiles-enabled` im
experimentellen Mutter-Schema. Auflösung: explizites manuelles Profil hat
Vorrang, sonst bei aktiviertem Auto-Modus ein bestätigtes Automatikprofil,
sonst globaler Faktor. Der Aus-Schalter muss nur Automatikprofile
deaktivieren; manuelle Werte bleiben unangetastet. Separate Speicherung der
Referenz, Messqualität, Achse, Paketkennung, Monitor-Skalierung und Zeitpunkt
(nicht der Bildschirmaufnahmen). Bei Änderungen bewusst neu kalibrieren.
Diese echte Messung und getrennte Laufzeitauflösung sind in 1.0.19
ausdrücklich noch **nicht** implementiert; keine systemweite Komponente geändert.

## 1.0.20 – Auf diesem Computer nur neue Programme prüfen

Nach der ausdrücklich gewählten Erstinventur muss der Nutzer **Erstinventur
merken** bestätigen (auch ohne neue Profile). Erst dann speichert Tracky eine
lokale Baseline aus kanonischen Desktop-IDs. Keine Fensterinhalte, Titel,
Dateien, Bilder oder Zeitverläufe. Bei aktiviertem Assistenten wird beim
nächsten Tracky-Start und bei Änderungen des GIO.AppInfoMonitor (debounced)
nur der Unterschied zwischen derzeit sichtbaren Desktop-Einträgen und den
gemerkten IDs angezeigt. Dies ist ein Hinweis „Neue Programme prüfen“, keine
Messung, kein Programmlaunch und keine automatische Übernahme.
Das Hintergrund-Monitoring existiert ausschließlich während Tracky geöffnet
ist; kein zusätzlicher dauerhaft laufender Dienst. Bei Aus wird es
abgemeldet, ausstehende Suche verworfen, die Baseline bleibt erhalten.

Beim Öffnen der neuen Vorschläge sind ausschließlich neue IDs auswählbar.
Bestehende Programme können nur als ungemessene Gruppenreferenzen angezeigt
werden; alte und inzwischen manuell hinzugekommene Profile bleiben unverändert.
Nach ausdrücklicher Übernahme eines neuen Profils werden dessen ausgewählte
IDs gemerkt; alternativ **Geprüfte neue Programme merken** bestätigt alle
angezeigten neuen IDs ohne Scrollwertänderung. Entfernte IDs bleiben gemerkt,
damit eine Wiederinstallation derselben Desktop-ID keine Wiederholung
verursacht. Erstinventur muss ausdrücklich bestätigt sein; die erste
Profilübernahme allein setzt keine vollständige Baseline. Die IDs sind
computerbezogen und absichtlich nicht Teil der allgemeinen Profil-Sicherung,
die man gegebenenfalls auf einen anderen Rechner mitnimmt.

Die für später geplante echte Messung und getrennte, abschaltbare
Automatikprofile sind weiterhin nicht implementiert.
