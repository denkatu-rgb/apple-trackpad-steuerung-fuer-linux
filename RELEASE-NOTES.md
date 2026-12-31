## 1.0.22 – Durchsuchbare Programmübersicht
- Vollständige lokale Programmliste auch bei 0 neuen Einträgen; Suche, Programmgruppe und Profilstatus.
- Erkennung neuer Desktop-IDs nach bestätigter Erstinventur; bestehende Profile unverändert.
- Aktuelle persönliche Zeiger-Mitte, app-lokale Randfederung, native Browseroptionen und optionaler Mutter-Test4 wie unten beschrieben.
- Echte automatische Messung ist noch nicht integriert; keine automatischen Änderungen ohne Übernahme.

## 1.0.21 – Persönliche Zeiger-Mitte

- Aktuelle native Zeigergeschwindigkeit und optionale Mac-Kurvenstärke auf ausdrücklichen Klick als persönliche 50%-Position speichern.
- Feinere Stufen um die Mitte bei weiterhin vollem ursprünglichem Bereich; tatsächliche Istwerte sichtbar und bidirektional synchron.
- Modus standardmäßig aus, Rücksetzen/Aus ändert keine tatsächlichen Zeigerwerte.
- Lokale Referenzen, Backup und Undo, alte Sicherungen kompatibel.

## 1.0.20 – Nur neue Programme prüfen (Prototyp)

- Nach ausdrücklicher Erstinventur werden nur bereits betrachtete Desktop-IDs lokal gemerkt.
- Bei aktiviertem Assistenten: Nur neue IDs beim nächsten App-Start und bei GIO-Metadatenänderungen entdecken. Kein Hintergrunddienst.
- Neue Gruppen-Vorschläge nur auf Klick; keine automatische Übernahme oder Messung. Bestehende Einstellungen haben Vorrang.
- Aus beendet die Suche, gemerkte IDs und Profile bleiben erhalten.

## 1.0.19 – Lokaler Profil-Vorschlagsassistent (Prototyp)

- Standardmäßig ausgeschalteter Assistent unter Profile erfasst auf Klick
  ausschließlich sichtbare installierte Desktop-App-Einträge.
- Gruppen und ungemessene Startvorschläge aus vorhandenen gleichartigen
  Benutzerprofilen. Ohne Referenz bleibt 1,00× global.
- Einzel- und Gruppenauswahl; explizite Übernahme und Undo.
- Manuelle und zwischenzeitlich vorhandene Profile haben Vorrang. Ein/Aus
  betrifft nur den Assistenten. Keine echte automatische Fenstermessung.
- Details und kontrollierter weiterer Messweg: PROFIL-ASSISTENT.md.

## 1.0.18 – App-lokale Randfedern (Prototyp)

- Optionale Federung in Trackys eigenen GTK-Seiten (standardmäßig aus),
  90 px / 80 ms, fein regelbar. Keine private oder globale GTK-Bibliothek.
- Native GTK-Scrollbewegung/kinetisches Scrollen bleibt aktiv; visuelle
  Randüberschreitung aus beobachteten Deltas geschätzt.
- Brave Flatpak kann über den vorhandenen optionalen Randfedern-Startmodus
  gestartet werden, nur bei vollständig geschlossenem Browser.
- Frühere Einstellungen bleiben vorhanden. Details: RAND-APP-LOKAL.md.

## 1.0.17 – Kompakte Bedienung (Testkandidat)
 
- Vier Hauptreiter: Zeiger, Scrollen, Gesten, Profile; Sicherung und Testfläche im Kopfmenü.
- Direkte Synchronisierung der nativen GNOME-Einstellungen bleibt bestehen.
- Detailregler für Anlauf, Ausrollen, Browser, Gesten und Zoom lassen sich aufklappen.
- Schnelle Profilkorrektur "Zu schnell" / "Zu langsam" verändert nur die Vorschau; explizit speichern.
- Eine lokale Rückgängig-Funktion für die letzte direkte Änderung bzw. einen Reset oder eine geladene Sicherung; keine Überschreibung neuerer externer Systemeinstellungen.
- Keine Änderung der Mutter- oder GTK-Systembibliotheken im App-Paket. Experimentelle Funktionen setzen das passende separate Modul voraus.
- Vorhandene Profildateien, GNOME-Erweiterung 9 und 300-ms-Reglerschutz bleiben kompatibel.

# Version 1.0.16 – Testversion

- Einstellungen direkt in eine sichtbare und editierbare JSON-Datei sichern, ohne Dateidialog.
- Vorhandene Trackpad-Sicherung wird beim erneuten Speichern archiviert; fremde Dateien werden nicht überschrieben.
- Laden aus dem eingetragenen Pfad; Dateiauswahl optional.

# Version 1.0.7 – Kompakte Testversion

- Kleines Fenster (480 × 440) mit vier Reitern: Zeiger & Scrollen, Gesten, Zoom & Firefox, System & Sicherung.
- Kompakte Regler mit Wertanzeige und Erläuterungen als Tooltips; 300-ms-Reglerschutz bleibt aktiv.
- Systemweite Scrollfaktoren können bequem zurückgesetzt werden. Anwendungen wie Browser können unterschiedliche Ausgangsgeschwindigkeiten haben.
- Keine gepatchte GNOME-Systembibliothek im normalen App-Paket.

# Version 1.0.6 – Testversion

- Alle Schieberegler sind gegen unbeabsichtigtes Verstellen beim Scrollen geschützt. Klicken/Ziehen bleiben sofort; Scrollen auf einem Regler wird erst nach 300 ms ruhigem Verweilen und einer Pause vorheriger Scrollereignisse aktiv.
- Experimenteller Mutter-Scrollfaktor: 0,02–3,00 mit 0,01 Schritten, auch beim Wiederherstellen von Sicherungen.
- Keine gepatchte Systembibliothek im App-Paket.

# Apple Trackpad Steuerung für Linux 1.0.5 – Testrelease

- Vier-Finger-Swipe aufwärts öffnet die GNOME-Übersicht.
- Abwärts öffnet den Fensterwähler der aktiven Anwendung. In der Übersicht
  schließt abwärts die Übersicht.
- Links und rechts wechseln zwischen benachbarten Arbeitsflächen.
- Schalter und Empfindlichkeitsregler in der App.
- Bisherige Drei-Finger-Gesten einschließlich Zeigermitführung bleiben erhalten.

Die Vier-Finger-Gesten sind experimentell und wurden noch nicht auf echter
Hardware bestätigt. Aktionen erfolgen nach dem Loslassen.

- Anlaufdauer bis 1000 ms bei entsprechendem Scrollmodul; alte Module behalten ihre bisherige Grenze.

- Anlaufdauer bis 3000 ms mit entsprechendem neuen Schema.

- Anlaufdauer bis 6000 ms mit passendem Schema.

- Erkennung neuer Firefox-Flatpak- und XDG-Profilpfade.

- Experimenteller Fenster-Wähler für individuelle Scrollprofile; GNOME-Erweiterung 9. Einmalige lokale Programm-ID, keine Titel oder Inhalte, keine Änderung vor ausdrücklichem Übernehmen.
