#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
chmod 755 "$stage"
install -d "$stage/DEBIAN" "$stage/usr/lib/tracky-pressure" "$stage/usr/share/doc/tracky-pressure" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/prerm "$stage/DEBIAN/prerm"
install -m 644 driver.py proxy.py protocol.py supervisor.py "$stage/usr/lib/tracky-pressure/"
install -m 755 packaging/start "$stage/usr/lib/tracky-pressure/start"
install -m 644 packaging/sound-v1 "$stage/usr/lib/tracky-pressure/sound-v1"
install -D -m 644 packaging/tracky-pressure@.service "$stage/usr/lib/systemd/system/tracky-pressure@.service"
install -m 644 packaging/README.Debian "$stage/usr/share/doc/tracky-pressure/"
install -m 644 /usr/share/common-licenses/GPL-2 "$stage/usr/share/doc/tracky-pressure/copyright"
dpkg-deb --root-owner-group --build "$stage" build/tracky-pressure_0.7-test1_all.deb
