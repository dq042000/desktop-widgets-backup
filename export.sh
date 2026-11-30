#!/usr/bin/env bash
# 重新匯出目前的桌面小工具設定（conky、Wi-Fi 切換、VPN 切換）
# 用法：在本資料夾內執行 ./export.sh
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> 匯出 conky 設定"
mkdir -p "$DIR/conky"
cp -f "$HOME"/.config/conky/*.conf "$DIR/conky/"
cp -f "$HOME"/.config/conky/*.sh "$DIR/conky/" 2>/dev/null || true

echo "==> 匯出 conky 開機自動啟動設定"
if [ -f "$HOME/.config/autostart/conky.desktop" ]; then
  cp -f "$HOME/.config/autostart/conky.desktop" "$DIR/conky.desktop"
  echo "    已備份 conky.desktop"
else
  echo "    略過：找不到 conky.desktop"
fi

echo "==> 匯出 Wi-Fi 切換腳本"
if [ -f "$HOME/.local/bin/wifi-switch.sh" ]; then
  mkdir -p "$DIR/wifi"
  cp -f "$HOME/.local/bin/wifi-switch.sh" "$DIR/wifi/wifi-switch.sh"
  echo "    已備份 wifi-switch.sh"
else
  echo "    略過：找不到 wifi-switch.sh"
fi

echo "==> 匯出 VPN 切換腳本"
if [ -f "$HOME/.local/bin/vpn-switch.sh" ]; then
  mkdir -p "$DIR/vpn"
  cp -f "$HOME/.local/bin/vpn-switch.sh" "$DIR/vpn/vpn-switch.sh"
  echo "    已備份 vpn-switch.sh"
else
  echo "    略過：找不到 vpn-switch.sh"
fi

echo ""
echo "完成：設定已更新到本資料夾，請 git commit 後 push"
