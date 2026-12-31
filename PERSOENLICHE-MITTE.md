# Persönliche Regler-Mitte · Tracky 1.0.21

Im Reiter Zeiger setzt **Aktuelle Werte als Mitte** ausschließlich lokale
Anzeige-Referenzen. Dabei werden der tatsächlich eingestellte Zorin-
Zeigerwert und, falls das passende optionale Mutter-Modul vorhanden ist,
die tatsächlich eingestellte Mac-Kurvenstärke ausgelesen. Kein persönlicher
Wert ist als allgemeiner Standard voreingestellt. Die nativen Einstellungen
werden beim Setzen, Abschalten oder Rücksetzen der Mitte nicht verändert.
Die tatsächlichen Istwerte stehen weiterhin direkt am Regler. Änderungen
durch Zorin werden in Tracky angezeigt; Verschieben des Reglers ändert die
tatsächliche GNOME-/optionale Mutter-Einstellung wie bisher. Die 300-ms-
Reglersicherung bleibt erhalten.

Bei aktiviertem Modus wird die persönliche Referenz zur mittleren Position
(50 %). Monotone stückweise lineare Zuordnung:
0 % → Originalminimum, 25 % → Referenz minus Feinzone,
50 % → Referenz, 75 % → Referenz plus Feinzone, 100 % → Originalmaximum.
Die jeweilige Feinzone ist höchstens 0,1 absolute Einheiten bzw. die Hälfte
des noch verfügbaren Bereichs. Der volle Originalbereich bleibt erreichbar.
Liegt die Referenz exakt am Anschlag, stellt die zugehörige Reglerhälfte
denselben Anschlag dar und der Istwert wird an der persönlichen Mitte
gezeigt; es gibt dort physikalisch keinen anderen Einstellungswert.
Eine klare Beschriftung weist darauf hin.

Persönliche Mitte ist standardmäßig aus. Aus zeigt wieder die normale
lineare Skala, die Istwerte bleiben unverändert. „Persönliche Mitte
zurücksetzen“ stellt nur die lokalen Anzeige-Referenzen zurück. Eigene
Referenzwerte und Modus werden getrennt gespeichert. Sicherung/Wiederherstellung
und Rückgängig berücksichtigen sie; alte Sicherungen ohne diese lokalen Werte
lassen die vorhandene persönliche Mitte unberührt.
