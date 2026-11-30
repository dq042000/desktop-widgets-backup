#!/usr/bin/env bash
# VPN quick switcher: pick a VPN connection and toggle it on or off.
set -euo pipefail

active=$(nmcli -g UUID connection show --active)

# 列出 VPN 連線；NAME 放最後，名稱含冒號也不會切錯
rows=()
while IFS= read -r line; do
  uuid=${line%%:*}; rest=${line#*:}
  type=${rest%%:*}; name=${rest#*:}
  [ "$type" = "vpn" ] || [ "$type" = "wireguard" ] || continue
  state=""; grep -qxF "$uuid" <<<"$active" && state=✓
  rows+=("$state" "${name//\\:/:}" "$uuid")
done < <(nmcli -t -f UUID,TYPE,NAME connection show | sort -t: -k3)

if [ ${#rows[@]} -eq 0 ]; then
  notify-send -u critical "VPN" "找不到 VPN 連線，請先到系統設定新增"
  exit 0
fi

uuid=$(zenity --list --title="切換 VPN" --text="選已連線的會中斷，選未連線的會連線" \
    --column="已連線" --column="名稱" --column="UUID" --hide-column=3 \
    --print-column=3 --width=400 --height=400 "${rows[@]}" 2>/dev/null) || exit 0

[ -z "$uuid" ] && exit 0
name=$(nmcli -g connection.id connection show uuid "$uuid")

if grep -qxF "$uuid" <<<"$active"; then
  if nmcli connection down uuid "$uuid" >/dev/null 2>&1; then
    notify-send "VPN" "已中斷：$name"
  else
    notify-send -u critical "VPN" "中斷失敗：$name"
  fi
else
  notify-send "VPN" "連線中：$name"
  if nmcli connection up uuid "$uuid" >/dev/null 2>&1; then
    notify-send "VPN" "已連線：$name"
  else
    notify-send -u critical "VPN" "連線失敗：$name"
  fi
fi
