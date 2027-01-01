#!/bin/bash
set -euo pipefail
root="$(dirname "$(realpath "$0")")"
if [[ "${1:-}" == "--selftest" ]];then exec bash "$root/Aktionen.sh" --selftest;fi
if [[ "${1:-}" != "--menu-terminal" ]] && command -v zenity >/dev/null;then
    action=$(zenity --list --radiolist --title='Tracky 1.0.30 – Installation und Test' --width=680 --height=430 --text='Wähle einen Schritt. Zusatzmodule werden nie automatisch mit der Basis installiert.' --column='Auswahl' --column='Aktion' --column='Beschreibung' --hide-column=2 --print-column=2 TRUE basis 'Tracky-Basis installieren / aktualisieren' FALSE druck 'Druckmodul (USB/Bluetooth) freiwillig testen' FALSE behalten 'Erfolgreichen Drucktest behalten: Automatik einschalten' FALSE aus 'Druckautomatik ausschalten' FALSE mutter 'Mutter-Scrollmodul experimentell testen (Sicherung + Neustart)' FALSE scroll-behalten 'Erfolgreichen Scrolltest behalten / Rückweg ansehen') || exit 0
else
    echo 'Tracky – Installation'
    echo '1 Basis · 2 Druck testen · 3 Druck behalten · 4 Druck aus · 5 Mutter testen · 6 Scroll behalten'
    read -rp 'Auswahl: ' selected
    case "$selected" in 1)action=basis;;2)action=druck;;3)action=behalten;;4)action=aus;;5)action=mutter;;6)action=scroll-behalten;;*)exit 0;;esac
fi
case "$action" in basis|druck|behalten|aus|mutter|scroll-behalten) ;; *)exit 2;;esac
if command -v gnome-terminal >/dev/null && [[ "${1:-}" != "--menu-terminal" ]];then
    exec gnome-terminal --title='Tracky – Installation' -- bash -c 'bash "$1" "$2"; rc=$?; echo; echo "Status: $rc"; read -rp "Enter zum Schließen: "' bash "$root/Aktionen.sh" "$action"
fi
exec bash "$root/Aktionen.sh" "$action"
