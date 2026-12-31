# Tracky 1.0.18: Randfedern ausschließlich in Tracky

Die Oberfläche ist nicht von einer privaten oder gepatchten GTK-Bibliothek
abhängig. Das normale GtkScrolledWindow scrollt weiterhin selbst; eine
zusätzliche Ereignisbeobachtung verarbeitet nur kontinuierliche Oberflächen-
Scrollereignisse, nicht gewöhnliche Mausräder. Die 300-ms-Sicherung der
Schieberegler kennzeichnet bewusst verarbeitete Regler-Ereignisse. Ein
app-lokaler GTK-LayoutManager verschiebt den Inhalt visuell mit einer
Allocation-Transformation, wodurch die Hit-Tests der Bedienelemente folgen.
Die echten GtkAdjustment-Werte bleiben begrenzt und werden nie vom Modell
geändert. Bei deaktivierten GTK-Animationen ist das Randfedern aus.

Start: deaktiviert. Reiter Scrollen → Randfedern in der App. Die eigenen
Regler (Federweg 20–160 logische Pixel, Rückkehr-Zeitkonstante 40–200 ms)
werden über ein lokales App-GSettings-Schema gespeichert und können gemeinsam
mit den anderen Einstellungen gesichert und rückgängig gemacht werden.
Die Testfläche und Sicherungsseite benutzen denselben Scrollcontainer.

Das frühere private GTK-Experiment (GTK 4.14.5) konnte den internen Rohwert
auch während nativer kinetischer Bewegung lesen. Die app-lokale Lösung kann
diesen privaten GTK-Wert bewusst nicht sehen. Deshalb schätzt sie den
übrigen Bewegungsweg aus dem beobachteten Delta und der tatsächlich
gescrollten, begrenzten Strecke. Bei einem durch native Trägheit erreichten
Rand verwendet sie eine kurze, unabhängige visuelle Auslenkung, wenn sich
aus den beobachteten Daten ein sinnvoller Impuls ergibt. Sie erzeugt keine
künstlichen Eingabeereignisse. Der getestete private Build bleibt vollständig
getrennt; das Gefühl der App-lokalen Version muss mit echtem Touchpad
abgenommen werden, insbesondere bei schnellem Anschlag/nativer Trägheit,
kleinen Bewegungen an beiden Enden, Slider-Fokus und Zeigerinteraktionen.

Unabhängige Referenzen / Messwerte (keine Apple-Implementierung kopiert):
* https://developer.apple.com/documentation/appkit/nsscrollview/elasticity
* https://trac.webkit.org/wiki/Scrolling
* https://apache.googlesource.com/maka/%2B/7e9a2e57a399ddc6279311e9308962e915dfdbbb/third-party/nsh/crates/nsh-platform-macos/src/scroll.rs
  Kommentar eines eigenen NSScrollView-Experiments unter macOS 26:
  maximal ungefähr 114 Punkte beim schnellen Anschlag nach ca. 70 ms,
  10 % nach 390 ms, unter einem Punkt nach 580–630 ms; langsame Züge mit
  300 Ereignis-Deltapunkten führten zu 15 sichtbaren Punkten, 719 zu 37.
  Das sind Messwerte Dritter, keine garantierten Apple-Konstanten.
* Eigene begrenzte Widerstandsfunktion (maximale Rohüberschreitung 100,
  exponentielle Sättigung, Maximalweg-Parameter 90 px), Rückkehrform
  (1+t/τ)exp(-t/τ), Standard τ=80 ms. Bei schneller kinetischer Ankunft
  optionale 70-ms visuelle Annäherung; kein Ersatz für die native
  GTK-Kinetik. Das Modell ist nicht identisch mit macOS.

Automatische Prüfungen: reines Modell; GTK-Smoke unter privatem Broadway-
Backend (loopback, kein sichtbares weiteres Desktopfenster, temporäres
HOME, privater D-Bus, Memory-GSettings); reales GtkAdjustment unverändert,
Hit-Testing nach geometrischer Inhaltsverschiebung, akzeptierte
Slider-Ereignisse bleiben Regleraktionen, Mausrad ohne Zusatzfederung,
reduzierte Animationen, Rückkehr der Allocation, modellierter kinetischer
Randkontakt, App-Start 460×400 und Sicherung/Undo/Altformat-Verträglichkeit.
Keine echte Touchpad-Eingabe und keine messbare Mac-Parität behauptet.
