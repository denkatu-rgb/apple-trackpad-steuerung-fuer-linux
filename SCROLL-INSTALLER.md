# Trackpad-Scrollmodul – EXPERIMENTELL

Der separate Assistent ist ausschließlich für Zorin OS 18.2, amd64, GNOME 46,
Wayland und genau `46.2-1ubuntu0.24.04.19+zorin2` vorgesehen. Er enthält vier
Testpakete mit `+trackpadtest1`, deren Wirkung an einem Magic Trackpad 1
qualitativ bestätigt wurde. Andere Versionen und Hardware sind nicht getestet.

**Risiko:** Mutter ist die Kernbibliothek der grafischen Oberfläche. Eine
Änderung kann die grafische Anmeldung, Stabilität oder Systemupdates
beeinträchtigen. Es gibt keine Garantie. Der Assistent installiert die
Mutter-Pakete nicht automatisch bei seiner eigenen .deb-Installation.

1. Erst die normale Trackpad-App installieren (ohne veränderte Mutter-Pakete).
2. Dieses separate .deb installieren. Im App-Menü erscheint der Eintrag
   „Trackpad Scrollmodul (Experiment)“. Vorab Timeshift einrichten und einen
   funktionierenden Zorin-Live-USB bereithalten. Teste zunächst in einer VM.
3. Menüeintrag starten, Risiko lesen und bewusst bestätigen. Der Assistent
   prüft inkompatible Versionen, Paketprüfsummen und den APT-Plan, legt die
   offiziellen Originalpakete unter ~/Trackpad-Scrollmodul-Rueckweg ab und
   erstellt/verifiziert einen Timeshift-Schnappschuss. Erst danach wird eine
   zweite Bestätigung für die experimentelle Installation eingeholt.
4. Rechner selbst neu starten und danach die beiden Scrollregler in der
   normalen Trackpad-App verwenden. Programme können unterschiedlich schnell
   scrollen: Der Eingabefaktor wirkt relativ zur jeweiligen Anwendung.

**Rückweg:** Strg+Alt+F3, mit dem eigenen Linux-Benutzer anmelden und
`bash ~/Trackpad-Scrollmodul-Rueckweg/Original-Mutter-wiederherstellen.sh`
ausführen. Danach neu starten. Wenn dies nicht möglich ist, Timeshift vom
Live-USB nutzen. Das Entfernen des Assistenten stellt Mutter NICHT zurück.
Sicherheitsupdates niemals blockieren oder zurückstufen, damit der Patch passt.
Ein neuerer Update-Stand braucht einen neu gebauten Patch.

Der komplette verwendete Mutter-Quellstand (.dsc und tar.xz), die Änderungen,
Build-Anleitung sowie der Quellcode des Assistenten werden im separaten
Quellcode-Archiv bereitgestellt. Dieses ist für den Nachbau in einer VM
gedacht, nicht für das Ausführen auf produktiven Rechnern.
