# desktop-widgets-backup

Ubuntu 桌面小工具的設定備份，可在新機器上一鍵還原。

## 小工具清單

| 小工具 | 說明 | 檔案 |
| --- | --- | --- |
| [時鐘（含農曆）](#時鐘含農曆) | 右上角顯示時間、日期與農曆 | `conky/conky.conf`、`conky/lunar.sh` |
| [系統監控](#系統監控) | 時鐘下方顯示 CPU、記憶體、顯示卡、硬碟 | `conky/sysmon.conf` |
| [Wi-Fi 切換](#wi-fi-切換) | 按快速鍵掃描附近的 Wi-Fi，點選即切換 | `wifi/wifi-switch.py` |
| [VPN 切換](#vpn-切換) | 按快速鍵跳出全部 VPN 清單，切換開關即連線或中斷 | `vpn/vpn-switch.py` |

## 安裝

```bash
git clone https://github.com/dq042000/desktop-widgets-backup.git
cd desktop-widgets-backup
./restore.sh
```

已經 clone 過的話，在本資料夾內執行 `git pull` 再執行 `./restore.sh`。

不帶參數會全部安裝。只想裝其中幾個時，在後面加上名稱：

```bash
./restore.sh conky        # 只裝時鐘與系統監控
./restore.sh wifi         # 只裝 Wi-Fi 切換
./restore.sh vpn          # 只裝 VPN 切換
./restore.sh conky wifi   # 一次指定多個
```

各參數會做的事：

| 參數 | 缺少時以 apt 安裝 | 還原動作 |
| --- | --- | --- |
| `conky` | `conky-all`、`fonts-noto-cjk`（中文字型）、`nodejs`（計算農曆） | 複製 `conky/*.conf`、`conky/*.sh` 到 `~/.config/conky/`；複製 `conky.desktop` 到 `~/.config/autostart/`（開機自動啟動）；重啟 conky |
| `wifi` | `python3-gi`、`gir1.2-gtk-3.0`、`gir1.2-nm-1.0`（Python 的 GTK 3 與 NetworkManager 函式庫）、`network-manager-gnome`（連線編輯器 `nm-connection-editor`）、`libnotify-bin`（失敗通知 `notify-send`） | 複製 `wifi/wifi-switch.py` 到 `~/.local/bin/` |
| `vpn` | 同 `wifi` | 複製 `vpn/vpn-switch.py` 到 `~/.local/bin/` |

> Wi-Fi 切換、VPN 切換的快速鍵要手動設定一次，見 [Wi-Fi 切換](#wi-fi-切換)、[VPN 切換](#vpn-切換)。

## 時鐘（含農曆）

以 conky（桌面上顯示資訊的小工具程式）在右上角顯示時間、日期與農曆，例如 `農曆 丙午年十月初三`。

- 字型：`Noto Sans CJK TC` 56 號
- 農曆：由 `lunar.sh` 以 node 內建的 `Intl` 中國曆法計算，時鐘每 60 秒呼叫一次
- node 以 nvm 安裝時，`lunar.sh` 會自動到 `~/.nvm` 找最新版本

## 系統監控

以 conky 在時鐘下方顯示系統狀態。

- 字型：`Noto Sans CJK TC` 11 號
- 位置：`sysmon.conf` 的 `gap_y = 243`
- 監控項目：
  - CPU 使用率
  - 記憶體用量
  - 顯示卡使用率、溫度、顯示記憶體（透過 `nvidia-smi`，每 2 秒更新）
  - 硬碟 `/` 與 `/home` 用量、讀寫速度

注意事項：

- 顯示卡資訊需要 NVIDIA 顯示卡與 `nvidia-smi`，沒有的話該區塊會是空的
- `/home` 不是獨立分割區時，`/home` 那行會與 `/` 顯示相同數字
- 螢幕解析度不同時，監控區塊可能與時鐘重疊，調整 `sysmon.conf` 的 `gap_y` 即可

## Wi-Fi 切換

按快速鍵後跳出視窗，外觀跟「設定 → Wi-Fi」的「可見的網路」一樣。點一下網路就會連線。

![Wi-Fi 切換視窗](screenshots/wifi-switch.jpeg)

- 視窗打開時會重新掃描，標題旁邊轉圈圈代表掃描中，新找到的網路會陸續出現
- 每列顯示訊號強度圖示、有密碼的鎖頭、名稱；目前連線的顯示「已連線」並排最上面，其餘依訊號由強到弱排序
- 已儲存的網路直接連線；沒連過、有密碼的網路由 GNOME 跳出輸入密碼的視窗，跟系統設定一樣
- 新網路沒連上（例如密碼錯、取消輸入）時，會刪掉這次新增的連線設定，下次可重新輸入
- 沒連過的企業網路（802.1X，要帳號與密碼）會改打開系統設定的 Wi-Fi 頁面，第一次請在那裡連線
- 已儲存的網路有齒輪按鈕，會打開這個網路的設定（`nm-connection-editor`）
- 按 `Esc` 關閉視窗
- 以 Python 的 GTK 3 寫成，透過 libnm（NetworkManager 的函式庫）掃描與連線

### 設定快速鍵

1. 打開「設定 → 鍵盤 → 檢視及自訂快捷鍵 → 自訂快捷鍵」，按「＋」。
2. 「名稱」填 `Wi-Fi 切換`。
3. 「指令」填 `/home/你的帳號/.local/bin/wifi-switch.py`。要寫完整路徑，因為 GNOME 不會展開 `~`。
4. 按「設定快捷鍵」，例如設成 `Super+W`。

## VPN 切換

按快速鍵後跳出視窗，列出電腦裡全部的 VPN，外觀跟「設定 → 網路」的 VPN 區塊一樣。每個 VPN 旁邊有開關，切一下就連線或中斷。

![VPN 切換視窗](screenshots/vpn-switch.jpeg)

- 連線中時開關會顯示為切換中，連好才變成開啟
- 連線或中斷失敗時，右上角會通知，開關會恢復原狀
- 齒輪按鈕會打開這個 VPN 的設定（`nm-connection-editor`）
- 按 `Esc` 關閉視窗
- 只列出在系統設定（NetworkManager）建立的 VPN；用 `forticlient` 等其他 VPN 程式建立的不會出現
- 以 Python 的 GTK 3 寫成，透過 libnm（NetworkManager 的函式庫）連線與中斷

### 設定快速鍵

1. 打開「設定 → 鍵盤 → 檢視及自訂快捷鍵 → 自訂快捷鍵」，按「＋」。
2. 「名稱」填 `VPN 切換`。
3. 「指令」填 `/home/你的帳號/.local/bin/vpn-switch.py`。要寫完整路徑，因為 GNOME 不會展開 `~`。
4. 按「設定快捷鍵」，設成 `Super+V`。

GNOME 預設用 `Super+V`、`Super+M` 打開通知清單，會跟 VPN 切換衝突。用下面的指令停用通知清單的快捷鍵（`Super+V`、`Super+M` 都會停用）：

```bash
gsettings set org.gnome.shell.keybindings toggle-message-tray "[]"
```

要恢復預設時執行 `gsettings reset org.gnome.shell.keybindings toggle-message-tray`。

## 備份方式

在本機改過設定後，在本資料夾內執行：

```bash
./export.sh
git add .
git commit -m "chore: 更新桌面小工具設定備份"
git push
```

`export.sh` 會把下列檔案複製回本資料夾：

| 來源 | 存到 |
| --- | --- |
| `~/.config/conky/*.conf`、`*.sh` | `conky/` |
| `~/.config/autostart/conky.desktop` | `conky.desktop` |
| `~/.local/bin/wifi-switch.py` | `wifi/wifi-switch.py` |
| `~/.local/bin/vpn-switch.py` | `vpn/vpn-switch.py` |

## 新增小工具

1. 把設定檔或腳本放進以小工具命名的資料夾，例如 `wifi/`。
2. 在 `restore.sh` 新增 `restore_<名稱>` 函式（檢查套件、複製檔案），並把名稱加進 `WIDGETS`；在 `export.sh` 加上備份步驟。
3. 截圖放進 `screenshots/`。
4. 在本 README 的「小工具清單」加一列，並新增一節說明用途與設定方式。
