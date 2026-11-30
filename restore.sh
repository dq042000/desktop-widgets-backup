#!/usr/bin/env bash
# 桌面小工具設定還原腳本（conky：時鐘 + 系統監控；Wi-Fi 切換；VPN 切換）
# 用法：在本資料夾內執行
#   ./restore.sh            全部安裝
#   ./restore.sh conky      只裝時鐘與系統監控
#   ./restore.sh wifi       只裝 Wi-Fi 切換
#   ./restore.sh vpn        只裝 VPN 切換
#   ./restore.sh conky wifi 可一次指定多個
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WIDGETS=(conky wifi vpn)

usage() {
  echo "用法：./restore.sh [小工具...]"
  echo "不帶參數時全部安裝；可用的小工具：${WIDGETS[*]}"
}

# 以 apt 安裝傳入的套件；沒有套件就略過
install_pkgs() {
  if [ $# -eq 0 ]; then
    return
  elif command -v apt-get >/dev/null 2>&1; then
    sudo apt-get install -y "$@"
  else
    echo "    錯誤：非 apt 系統，請手動安裝 $*"
    exit 1
  fi
}

restore_conky() {
  echo "==> [conky] 1/4 安裝 conky、中文字型與 node"
  local pkgs=()
  if command -v conky >/dev/null 2>&1; then
    echo "    conky：已安裝，略過"
  else
    echo "    conky：未安裝，將安裝 conky-all"
    pkgs+=(conky-all)
  fi
  if fc-list 'Noto Sans CJK TC' 2>/dev/null | grep -q .; then
    echo "    Noto Sans CJK TC 字型：已安裝，略過"
  else
    echo "    Noto Sans CJK TC 字型：未安裝，將安裝 fonts-noto-cjk"
    pkgs+=(fonts-noto-cjk)
  fi
  # 農曆由 conky/lunar.sh 透過 node 計算；nvm 安裝的 node 不在 PATH，需另外找
  if command -v node >/dev/null 2>&1 || ls "$HOME"/.nvm/versions/node/*/bin/node >/dev/null 2>&1; then
    echo "    node：已安裝，略過"
  else
    echo "    node：未安裝，將安裝 nodejs"
    pkgs+=(nodejs)
  fi
  install_pkgs "${pkgs[@]}"

  echo "==> [conky] 2/4 還原 conky 設定"
  mkdir -p "$HOME/.config/conky"
  cp -f "$DIR"/conky/*.conf "$HOME/.config/conky/"
  cp -f "$DIR"/conky/*.sh "$HOME/.config/conky/" 2>/dev/null || true
  echo "    完成"

  echo "==> [conky] 3/4 還原開機自動啟動"
  mkdir -p "$HOME/.config/autostart"
  cp -f "$DIR/conky.desktop" "$HOME/.config/autostart/conky.desktop"
  echo "    完成"

  echo "==> [conky] 4/4 重啟 conky"
  pkill -x conky || true
  # 等舊的 conky 完全結束，避免新舊視窗衝突導致新的一啟動就結束
  while pgrep -x conky >/dev/null; do sleep 0.2; done
  conky -d -c "$HOME/.config/conky/conky.conf" >/dev/null 2>&1
  conky -d -c "$HOME/.config/conky/sysmon.conf" >/dev/null 2>&1
  echo "    conky 已重啟"
  echo "    若監控資訊與時鐘重疊，請調整 ~/.config/conky/sysmon.conf 的 gap_y 後重新執行 ./export.sh"
}

# Wi-Fi、VPN 切換共用：zenity 顯示清單、notify-send 顯示通知
install_dialog_pkgs() {
  local pkgs=()
  if command -v zenity >/dev/null 2>&1; then
    echo "    zenity：已安裝，略過"
  else
    echo "    zenity：未安裝，將安裝 zenity"
    pkgs+=(zenity)
  fi
  if command -v notify-send >/dev/null 2>&1; then
    echo "    notify-send：已安裝，略過"
  else
    echo "    notify-send：未安裝，將安裝 libnotify-bin"
    pkgs+=(libnotify-bin)
  fi
  install_pkgs "${pkgs[@]}"
}

restore_wifi() {
  echo "==> [wifi] 1/2 安裝 zenity 與 notify-send"
  install_dialog_pkgs

  echo "==> [wifi] 2/2 還原 Wi-Fi 切換腳本"
  mkdir -p "$HOME/.local/bin"
  cp -f "$DIR/wifi/wifi-switch.sh" "$HOME/.local/bin/wifi-switch.sh"
  chmod +x "$HOME/.local/bin/wifi-switch.sh"
  echo "    完成（快速鍵需手動設定，見 README）"
}

restore_vpn() {
  echo "==> [vpn] 1/2 安裝 zenity 與 notify-send"
  install_dialog_pkgs

  echo "==> [vpn] 2/2 還原 VPN 切換腳本"
  mkdir -p "$HOME/.local/bin"
  cp -f "$DIR/vpn/vpn-switch.sh" "$HOME/.local/bin/vpn-switch.sh"
  chmod +x "$HOME/.local/bin/vpn-switch.sh"
  echo "    完成（快速鍵需手動設定，見 README）"
}

# 不帶參數就全部安裝；先檢查全部參數，避免裝到一半才發現打錯
targets=("$@")
[ ${#targets[@]} -eq 0 ] && targets=("${WIDGETS[@]}")
for t in "${targets[@]}"; do
  if [[ ! " ${WIDGETS[*]} " =~ " $t " ]]; then
    echo "錯誤：沒有名為「$t」的小工具"
    usage
    exit 1
  fi
done

for t in "${targets[@]}"; do
  "restore_$t"
done

echo ""
echo "全部完成：${targets[*]}"
