#!/bin/bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
root="$PWD"; app="$root/Pakete/Apple-Trackpad-Steuerung-fuer-Linux-1.0.30-Test-Zorin.deb"
pressure="$root/Pakete/tracky-pressure_0.7-test1_all.deb"
unit="tracky-pressure@$(id -u).service"
verify(){
    sha256sum -c SHA256SUMS.txt
    [[ $(dpkg-deb -f "$app" Package) == trackpad-steuerung && $(dpkg-deb -f "$app" Version) == '1:1.0.30~test1-1' ]]
    [[ $(dpkg-deb -f "$pressure" Package) == tracky-pressure && $(dpkg-deb -f "$pressure" Version) == '0.7~test1-1' ]]
    (cd Mutter; sha256sum -c SHA256SUMS.txt)
}
system_check(){
    [[ $(id -u) -ge 1000 ]] || { echo 'Als normaler Benutzer starten, nicht mit sudo.'; exit 1; }
    source /etc/os-release
    [[ "$ID" == zorin && "${VERSION:-}" == 18.2 && $(dpkg --print-architecture) == amd64 && "${XDG_SESSION_TYPE:-}" == wayland ]] ||
      { echo 'Dieses Testpaket ist für Zorin 18.2 amd64 / Wayland gedacht. Abbruch.'; exit 1; }
    [[ $(gnome-shell --version) =~ ^GNOME[[:space:]]Shell[[:space:]]46([.]|$) ]] || { echo 'Nur GNOME Shell 46. Abbruch.'; exit 1; }
    [[ -z $(dpkg --audit) ]] || { echo 'Paketverwaltung hat offene Fehler. Abbruch.'; exit 1; }
}
confirm(){ read -rp "$1 JA eingeben: " answer; [[ "$answer" == JA ]]; }
install_plan(){
    local f="$1" package version installed plan
    package=$(dpkg-deb -f "$f" Package);version=$(dpkg-deb -f "$f" Version)
    installed=$(dpkg-query -W -f='${Version}' "$package" 2>/dev/null || true)
    if [[ -n "$installed" ]] && dpkg --compare-versions "$installed" gt "$version";then echo 'Neuere Version bereits installiert. Kein Downgrade.';exit 1;fi
    plan=$(LC_ALL=C apt-get -s --no-remove install "$f")
    printf '%s\n' "$plan"
    ! grep -q '^Remv ' <<<"$plan" || { echo 'Unerwartete Entfernung. Abbruch.';exit 1; }
}
stop_manual(){
    /usr/bin/python3 -B - <<'PY'
import sys,time
sys.path.insert(0,"/usr/lib/trackpad-steuerung")
try:import pressure_control as p
except ImportError:sys.exit(0)
if p.request("STATUS"):
    p.request("STOP")
    for i in range(40):
        if p.request("STATUS") is None:break
        time.sleep(.2)
    else:raise SystemExit("Manueller Druckmodus läuft noch; in Tracky beenden.")
PY
}
if [[ "${1:-}" == "--selftest" ]];then verify;echo 'Paketprüfung bestanden.';exit 0;fi
verify
system_check
case "${1:-}" in
  basis)
    echo 'Nur die gewöhnliche Tracky-App. Keine Mutter- oder Drucksystembibliothek.'
    install_plan "$app"
    confirm 'Basis installieren oder aktualisieren?' || exit 0
    sudo apt-get --no-remove install "$app"
    echo 'Tracky im App-Menü öffnen, ggf. ab- und anmelden.'
    ;;
  druck)
    dpkg-query -W trackpad-steuerung >/dev/null 2>&1 || { echo 'Zuerst die Tracky-Basis installieren.';exit 1; }
    echo 'EXPERIMENTELL: Nur Apple Magic Trackpad 2 Lightning USB/BT. Ein root-Helfer erzeugt Klicks; zweite Maus und Rückweg bereithalten. Keine Autostart-Aktivierung bei Erstinstallation.'
    install_plan "$pressure"
    confirm 'Optionales Druckmodul installieren oder aktualisieren?' || exit 0
    was_enabled=$(systemctl is-enabled "$unit" 2>/dev/null || true)
    if systemctl is-active --quiet "$unit";then sudo systemctl stop "$unit";fi
    stop_manual
    sudo apt-get --no-remove install "$pressure"
    sudo systemctl daemon-reload
    if [[ "$was_enabled" == enabled ]];then sudo systemctl start "$unit";fi
    echo 'Tracky öffnen. Unter Zeiger Druckmodus starten, klicken, ziehen und scrollen. Wenn es funktioniert, wieder diesen Installer öffnen und Druckautomatik behalten wählen.'
    ;;
  behalten)
    [[ $(dpkg-query -W -f='${Version}' tracky-pressure 2>/dev/null || true) == '0.7~test1-1' ]] || { echo 'Zuerst Druckmodul 0.7 installieren und in Tracky testen.';exit 1; }
    echo 'Der zuvor freiwillig getestete Dienst bleibt bei Anmeldung aktiv. Keine pauschale Rechtefreigabe. Jederzeit ausschaltbar.'
    confirm 'Manueller Drucktest erfolgreich und automatische Aktivierung erwünscht?' || exit 0
    if ! systemctl is-active --quiet "$unit";then stop_manual;fi
    sudo systemctl daemon-reload
    sudo systemctl enable --now "$unit"
    if ! /usr/bin/python3 -B - <<'PY'
import sys,time
from gi.repository import Gio
sys.path.insert(0,"/usr/lib/trackpad-steuerung")
import pressure_control as p
ss=Gio.SettingsSchemaSource.new_from_directory("/usr/lib/trackpad-steuerung/ui-schemas", Gio.SettingsSchemaSource.get_default(),False)
prefs=Gio.Settings.new_full(ss.lookup("org.tracky.appearance",False),None,None)
val=round(prefs.get_double("pressure-threshold"));sound=prefs.get_int("click-feedback")
for i in range(30):
    if p.auto_request("STATUS") is not None:break
    time.sleep(.2)
else:raise SystemExit("Dienst nicht erreichbar")
if p.auto_request(f"SET {val}") is None or p.sound_request(sound,automatic=True) is None or p.auto_request("ON") is None:raise SystemExit("Aktivierung nicht bestätigt")
print("Automatik gewählt. Status:",p.auto_request("STATUS"))
PY
    then sudo systemctl disable --now "$unit";exit 1;fi
    echo 'Automatik bleibt eingeschaltet. Neu in Tracky prüfen. Wenn kein passendes Gerät verbunden ist, wartet sie.'
    ;;
  aus)
    confirm 'Druckautomatik abschalten und normalen Hardwaremodus benutzen?' || exit 0
    if systemctl is-active --quiet "$unit";then
      /usr/bin/python3 -B - <<'PY'
import sys
sys.path.insert(0,"/usr/lib/trackpad-steuerung")
import pressure_control as p
p.auto_request("OFF")
PY
    fi
    if systemctl is-active --quiet "$unit" || systemctl is-enabled --quiet "$unit";then sudo systemctl disable --now "$unit";fi
    stop_manual
    echo 'Automatik ausgeschaltet. Falls ein Bluetooth-Ausfall die Rückstellung verhindert, Trackpad aus- und einschalten.'
    ;;
  mutter)
    exec bash "$root/Mutter/Installieren-EXPERIMENTELL.sh"
    ;;
  scroll-behalten)
    echo 'Nach dem Neustart in Tracky die gewünschten Scrollfunktionen einschalten und ausprobieren. Wenn sie gefallen, bleiben die Einstellungen gespeichert. Kein weiterer Installationsschritt.'
    echo 'Falls das Modul nicht passt, verwende den beim Installieren gesicherten Rückweg oder Timeshift.'
    ;;
  *)
    echo 'Unbekannte Auswahl. Keine Änderung.';exit 2;;
esac
