# desktop-widgets-backup

Ubuntu 桌面小工具的設定備份，可在新機器上一鍵還原。

## 小工具清單

| 小工具 | 說明 | 檔案 |
| --- | --- | --- |
| [時鐘（含農曆）](#時鐘含農曆) | 右上角顯示時間、日期與農曆 | `conky/conky.conf`、`conky/lunar.sh` |
| [系統監控](#系統監控) | 時鐘下方顯示 CPU、記憶體、顯示卡、硬碟 | `conky/sysmon.conf` |
| [Wi-Fi 切換](#wi-fi-切換) | 按快速鍵跳出已儲存的 Wi-Fi 清單，點選即切換 | `wifi/wifi-switch.sh` |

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
./restore.sh conky wifi   # 一次指定多個
```

各參數會做的事：

| 參數 | 缺少時以 apt 安裝 | 還原動作 |
| --- | --- | --- |
| `conky` | `conky-all`、`fonts-noto-cjk`（中文字型）、`nodejs`（計算農曆） | 複製 `conky/*.conf`、`conky/*.sh` 到 `~/.config/conky/`；複製 `conky.desktop` 到 `~/.config/autostart/`（開機自動啟動）；重啟 conky |
| `wifi` | `zenity`（清單視窗）、`libnotify-bin`（連線結果通知 `notify-send`） | 複製 `wifi/wifi-switch.sh` 到 `~/.local/bin/` |

> Wi-Fi 切換的快速鍵要手動設定一次，見 [Wi-Fi 切換](#wi-fi-切換)。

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

按快速鍵後會先掃描附近的 Wi-Fi，右上角會出現通知：

![Wi-Fi 掃描中通知](screenshots/wifi-switch-scanning.jpeg)

幾秒後跳出清單。點選一個再按「確定」就會切換，右上角會通知連線成功或失敗。

![Wi-Fi 切換視窗](screenshots/wifi-switch.jpeg)

- 清單欄位：目前連線、訊號強度、加密方式、名稱、是否已儲存
- 目前連線的網路排最上面，其餘依訊號由強到弱排序
- 已儲存的網路直接連線；沒連過、有加密的網路會跳出視窗輸入密碼
- 密碼錯誤導致連線失敗時，會刪掉這次新增的連線設定，下次可重新輸入
- 沒連過的企業網路（802.1X，要帳號與密碼）不支援，第一次請用系統設定連線
- 透過 `nmcli`（NetworkManager 的指令列工具，Ubuntu 內建）掃描與切換

### 設定快速鍵

1. 打開「設定 → 鍵盤 → 檢視及自訂快捷鍵 → 自訂快捷鍵」，按「＋」。
2. 「名稱」填 `Wi-Fi 切換`。
3. 「指令」填 `/home/你的帳號/.local/bin/wifi-switch.sh`。要寫完整路徑，因為 GNOME 不會展開 `~`。
4. 按「設定快捷鍵」，例如設成 `Super+W`。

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
| `~/.local/bin/wifi-switch.sh` | `wifi/wifi-switch.sh` |

## 新增小工具

1. 把設定檔或腳本放進以小工具命名的資料夾，例如 `wifi/`。
2. 在 `restore.sh` 新增 `restore_<名稱>` 函式（檢查套件、複製檔案），並把名稱加進 `WIDGETS`；在 `export.sh` 加上備份步驟。
3. 截圖放進 `screenshots/`。
4. 在本 README 的「小工具清單」加一列，並新增一節說明用途與設定方式。
