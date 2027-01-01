#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT
lib="$stage/usr/lib/trackpad-steuerung"
uuid="trackpad-window-drag@codex.local"
system="$stage/usr/share/gnome-shell/extensions/$uuid"
mkdir -p "$stage/DEBIAN" "$lib/extension/schemas" "$lib/ui-schemas" "$stage/usr/bin" \
  "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/scalable/apps" \
  "$stage/usr/share/doc/trackpad-steuerung" "$stage/etc/xdg/autostart" build
install -m 644 debian-control "$stage/DEBIAN/control"
install -m 644 app.py pressure_control.py setup_extension.py zoom_scroll.py firefox_scroll.py slider_guard.py settings_storage.py scroll_preferences.py browser_edge.py change_history.py elastic_scroll.py profile_assistant.py inventory_baseline.py personal_center.py "$lib/"
install -m 644 extension.js geometry.js settingsBridge.js fourFinger.js metadata.json "$lib/extension/"
install -m 644 ./*.gschema.xml "$lib/extension/schemas/"
glib-compile-schemas --strict "$lib/extension/schemas"
install -m 644 ui-schemas/*.gschema.xml "$lib/ui-schemas/"
glib-compile-schemas --strict "$lib/ui-schemas"
mkdir -p "$(dirname "$system")"
cp -R "$lib/extension" "$system"
install -m 755 trackpad-steuerung "$stage/usr/bin/"
install -m 644 org.*.desktop "$stage/usr/share/applications/"
install -m 644 ./*.svg "$stage/usr/share/icons/hicolor/scalable/apps/"
install -m 644 trackpad-steuerung-autostart.desktop "$stage/etc/xdg/autostart/"
install -m 644 LICENSE "$stage/usr/share/doc/trackpad-steuerung/copyright"
install -m 644 README.Debian "$stage/usr/share/doc/trackpad-steuerung/"
dpkg-deb --root-owner-group --build "$stage" build/Apple-Trackpad-Steuerung-fuer-Linux-1.0.30-Test-Zorin.deb
