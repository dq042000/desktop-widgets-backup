#!/usr/bin/env bash
# Wi-Fi quick switcher: scan nearby Wi-Fi networks and connect to the chosen one.
set -euo pipefail

notify-send "Wi-Fi" "掃描附近的網路…"

# 已儲存的連線：SSID → UUID
declare -A saved
while IFS=: read -r uuid type; do
  [ "$type" = "802-11-wireless" ] || continue
  ssid=$(nmcli -g 802-11-wireless.ssid connection show uuid "$uuid")
  saved[${ssid//\\:/:}]=$uuid
done < <(nmcli -t -f UUID,TYPE connection show)

# 掃描附近網路，目前連線的排最上面，其餘依訊號由強到弱；同名網路（多個基地台）只留訊號最強的
declare -A seen security
rows=()
active=""
while IFS= read -r line; do
  inuse=${line%%:*}; rest=${line#*:}
  signal=${rest%%:*}; rest=${rest#*:}
  sec=${rest%%:*}; ssid=${rest#*:}
  ssid=${ssid//\\:/:}
  [ "$sec" = "--" ] && sec=""
  [ -z "$ssid" ] && continue
  [ -n "${seen[$ssid]:-}" ] && continue
  seen[$ssid]=1
  security[$ssid]=$sec
  cur=""; [ "$inuse" = "*" ] && { cur=✓; active=$ssid; }
  sv="";  [ -n "${saved[$ssid]:-}" ] && sv=✓
  rows+=("$cur" "$signal" "${sec:-無}" "$ssid" "$sv")
done < <(nmcli -t -f IN-USE,SIGNAL,SECURITY,SSID device wifi list --rescan yes | sort -t: -k1,1r -k2,2nr)

if [ ${#rows[@]} -eq 0 ]; then
  notify-send -u critical "Wi-Fi" "找不到附近的網路"
  exit 0
fi

choice=$(zenity --list --title="切換 Wi-Fi" --text="目前：${active:-未連線}" \
    --column="目前" --column="訊號" --column="加密" --column="名稱" --column="已儲存" \
    --print-column=4 --width=520 --height=400 "${rows[@]}" 2>/dev/null) || exit 0

[ -z "$choice" ] && exit 0

if [ -n "${saved[$choice]:-}" ]; then
  nmcli connection up uuid "${saved[$choice]}" >/dev/null 2>&1 && ok=1 || ok=0
elif [[ "${security[$choice]}" == *802.1X* ]]; then
  notify-send -u critical "Wi-Fi" "$choice 是企業網路（802.1X），請第一次先用系統設定連線"
  exit 0
else
  args=()
  if [ -n "${security[$choice]}" ]; then
    pw=$(zenity --password --title="連線到 $choice" 2>/dev/null) || exit 0
    args=(password "$pw")
  fi
  before=$(nmcli -g UUID connection show)
  if nmcli device wifi connect "$choice" "${args[@]}" >/dev/null 2>&1; then
    ok=1
  else
    ok=0
    # 連線失敗（例如密碼錯）時 nmcli 仍會留下新的連線設定，刪掉避免下次直接用錯的密碼
    nmcli -g UUID connection show | grep -vxFf <(echo "$before") \
      | xargs -r -n1 nmcli connection delete uuid >/dev/null 2>&1 || true
  fi
fi

if [ "$ok" = 1 ]; then
  notify-send "Wi-Fi" "已連線：$choice"
else
  notify-send -u critical "Wi-Fi" "連線失敗：$choice"
fi
