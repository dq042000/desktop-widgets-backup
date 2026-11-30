#!/usr/bin/env bash
# Wi-Fi quick switcher: pick a saved Wi-Fi connection and activate it.
set -euo pipefail

active=$(nmcli -t -f NAME,TYPE connection show --active \
  | awk -F: '$2=="802-11-wireless"{print $1}')

choice=$(nmcli -t -f NAME,TYPE connection show \
  | awk -F: '$2=="802-11-wireless"{print $1}' \
  | zenity --list --title="切換 Wi-Fi" --text="目前：${active:-未連線}" \
      --column="已儲存的網路" --height=400 2>/dev/null) || exit 0

[ -z "$choice" ] && exit 0

if nmcli connection up id "$choice" >/dev/null 2>&1; then
  notify-send "Wi-Fi" "已連線：$choice"
else
  notify-send -u critical "Wi-Fi" "連線失敗：$choice"
fi
