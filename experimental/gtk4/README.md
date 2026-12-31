# Unabhängiger GTK4-Entwicklungsversuch / Independent experiment

Nur Quellpatch für GTK 4.14.5+ds-0ubuntu0.10. Er wurde separat und ausschließlich pro Prozess geprüft; niemals als globale GTK-Systembibliothek installieren. Der experimentelle Nautilus-Startmodus ist nicht Bestandteil der öffentlichen App und benötigt Sicherheits- und Kompatibilitätsreview. Die öffentliche App besitzt eine unabhängig entwickelte eigene Federung ohne privaten GTK-Build. Apple [NSScrollView elasticity](https://developer.apple.com/documentation/appkit/nsscrollview/elasticity) dient der Funktionsbeschreibung; es wurde kein proprietärer Apple-Code übernommen.

Source patch only for an exact GTK source version, for developer review. Do not replace system GTK.
