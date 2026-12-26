#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
lib="$stage/usr/lib/trackpad-steuerung"
mkdir -p "$stage/DEBIAN" "$lib/extension/schemas" "$stage/usr/bin" \
  "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/scalable/apps" \
  "$stage/usr/share/doc/trackpad-steuerung" build
install -m 644 debian-control "$stage/DEBIAN/control"
install -m 644 app.py setup_extension.py "$lib/"
install -m 644 extension.js geometry.js settingsBridge.js metadata.json "$lib/extension/"
install -m 644 ./*.gschema.xml "$lib/extension/schemas/"
glib-compile-schemas --strict "$lib/extension/schemas"
install -m 755 trackpad-steuerung "$stage/usr/bin/"
install -m 644 ./*.desktop "$stage/usr/share/applications/"
install -m 644 ./*.svg "$stage/usr/share/icons/hicolor/scalable/apps/"
install -m 644 LICENSE "$stage/usr/share/doc/trackpad-steuerung/copyright"
install -m 644 README.Debian "$stage/usr/share/doc/trackpad-steuerung/"
dpkg-deb --root-owner-group --build "$stage" build/Trackpad-Steuerung-1.0-Zorin.deb
