# KDE 0.8 – Testbericht / test report (2027-01-02)

**Testkonfiguration:** KDE neon 24.04, KWin 6.8.4, Qt 6.12.0, Wayland; Apple Magic Trackpad 2 Lightning per USB. Separater VM- und Hauptsystemtest. Keine personenbezogenen Konfigurationen oder Rohprotokolle veröffentlicht.

## Drei-Finger-Ziehen

| Umgebung | libinput | Normaler Tipp-Klick | Doppeltipp-Ziehen | Ergebnis |
|---|---|---|---|---|
| Hauptsystem, ursprünglicher Treiber | 1.31.1 | an | aus | Drei-Finger-Ziehen nicht zuverlässig |
| Hauptsystem, ursprünglicher Treiber | 1.31.1 | aus | aus | Drei-Finger-Ziehen vom Nutzer bestätigt |
| VM, private korrigierte Bibliothek | 1.31.3 | an | an | 3 Tipp-Klicks und 6 Ziehvorgänge |
| Hauptsystem, private korrigierte Bibliothek | 1.31.3 | an | an | 1 Tipp-Klick und 4 Ziehvorgänge; Fensterziehen vom Nutzer bestätigt |

Die kleine GTK-Testfläche zählt nur eigene linke Tastendrücke/-freigaben und Bewegungen innerhalb des Prüffensters. Kein globaler Eingabemitschnitt. Bei den VM-Ziehvorgängen betrug die gemessene Distanz 74,6–284,5 logische Pixel, auf dem echten Desktop 158,8–274,5 Pixel. Tester führte die physischen Gesten aus. Die Messung belegt übergebene Ziehereignisse, nicht deren allgemeine Zuverlässigkeit auf allen Geräten.

Die tatsächlich gemappte libinput-Bibliothek des KWin-Prozesses wurde sowohl in VM als auch Hauptsystem geprüft. Das offizielle Paket blieb unverändert. Vor der Aktivierung und danach wurden die übrigen Trackpad-Einstellungen verglichen; Zeiger, normales Tippen, Doppeltipp-Ziehen, Zwei-Finger-Scrollen und vorhandenes Scrollprofil blieben unverändert. Die KWin-Aktivierungsflag und der Tracky-Autostart-Helfer sind geprüft. Ein zusätzlicher Neustart mit **bereits aktivem** Drei-Finger-Modul steht noch aus.

## Scrollausgleich

- Referenz Firefox: ca. 4 CSS-Pixel pro normalisiertem Wayland-Fingerdelta; zwei Qt-Quick-Messungen im aktualisierten Hauptsystem ergaben ca. 5,64.
- Qt-Widgets-Standardlistentest: ca. 8,39 Pixel pro normalisiertem Delta bei 28-Pixel-Zeilen. Die zehn synthetischen Größenvarianten bestätigten die lokale Standardlisten-Geometrieformel.
- Dolphin-Testordner mit 500 künstlichen Dateien: ca. 12,89 Pixel pro Delta bei langsamen und schnelleren Gesten. Mit langsamer Korrektur 0,31×, schneller 1× und einem sanften Anlauf von 1,5 s fühlte es sich im subjektiven Test wesentlich angenehmer an. Kein allgemeiner Standardwert für andere Dateimanager.
- In der VM wurden 30/30 originale/skalierte Eingabeereignispaare für den statischen Faktor 0,7 rechnerisch bestätigt.
- 44 Python-Tests bestanden. Native KWin-Erweiterungen separat gebaut, Verknüpfungen geprüft sowie in isolierten KWin-Sitzungen geladen und entladen.

Die Anwendungs-Randfederung ist weiterhin von Browser/Toolkit abhängig. Kein systemweites GTK- oder Qt-Federungsmodul, keine vollständige automatische Kalibrierung jeder App, kein bestätigter Bluetooth-Drei-Finger-Test unter KDE. Diese Einschränkungen sind bewusst dokumentiert.
