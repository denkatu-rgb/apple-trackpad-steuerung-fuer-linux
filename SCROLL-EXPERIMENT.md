# Experimenteller systemweiter Scrolltest

Der normale App-Build ersetzt keine GNOME-Systembibliotheken. Der separate
Patch für Mutter 46.2 ergänzt Faktoren für vertikales und horizontales
Finger-Scrollen von 0,02 bis 3,00. Der unveränderte Standard ist 1,00.
Der im Browser ausprobierte Startwert beträgt 0,25 für beide Richtungen.

## Stand

Der Patch ließ sich auf den Zorin-Quellstand
46.2-1ubuntu0.24.04.19+zorin2 anwenden. Ein Entwicklungsbuild mit
deaktivierten optionalen Funktionen gelang. In einer getrennten Zorin-VM
wurden Distributionspakete gebaut und installiert. Dateimanager und Firefox
ließen sich dort mit Mauseingaben benutzen. Die Einstellwerte wurden geprüft.

Am 28.12.2026 wurde die Änderung mit einem echten Magic Trackpad der ersten Generation zunächst in einer getrennten Zorin-VM und anschließend auf einem Zorin-18.2-Testrechner mit Wayland qualitativ bestätigt. Faktoren 0,02 und 3,00 wirkten deutlich unterschiedlich. Die App 1.0.6 und ihr Reglerschutz wurden vor Ort getestet. Das ist keine allgemeine Freigabe und kein quantitativer Messnachweis. Browser und Programme verarbeiten Scrollereignisse unterschiedlich; die Faktoren skalieren relativ zu deren Ausgangsgeschwindigkeit. Der separate HTML-Test simuliert Scrollfaktoren nur auf der Seite.

## Vorsicht beim Testen

Der Patch ändert Mutter und kann die grafische Anmeldung beeinträchtigen.
Nicht auf einem produktiven System installieren. Vor Tests eine getrennte
Installation oder VM und einen geprüften Wiederherstellungsweg vorsehen.
Die experimentellen Pakete sind nicht Teil des normalen App-Releases. Ein separat gekennzeichneter, kompatibilitätsgeprüfter Assistent ist als Testdownload verfügbar. Siehe SCROLL-INSTALLER.md.
Mutter-Patches müssen zur jeweiligen Distributionsversion passen.
