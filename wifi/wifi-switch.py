#!/usr/bin/env python3
"""Wi-Fi quick switcher: scan nearby networks and connect, like GNOME Settings."""
import subprocess

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("NM", "1.0")
from gi.repository import Gdk, GLib, Gtk, NM  # noqa: E402

SEC = getattr(NM, "80211ApSecurityFlags")
AP_FLAGS = getattr(NM, "80211ApFlags")


def notify(body):
    subprocess.Popen(["notify-send", "Wi-Fi", body])


def ssid_of(ap):
    raw = ap.get_ssid()
    return NM.utils_ssid_to_utf8(raw.get_data()) if raw else ""


def signal_icon(strength):
    for limit, name in ((80, "excellent"), (55, "good"), (30, "ok"), (5, "weak")):
        if strength > limit:
            return f"network-wireless-signal-{name}-symbolic"
    return "network-wireless-signal-none-symbolic"


def is_secure(ap):
    return bool(ap.get_flags() & AP_FLAGS.PRIVACY or ap.get_wpa_flags() or ap.get_rsn_flags())


def is_enterprise(ap):
    return bool((ap.get_wpa_flags() | ap.get_rsn_flags()) & SEC.KEY_MGMT_802_1X)


class WifiWindow(Gtk.Window):
    def __init__(self, client, device):
        super().__init__(title="Wi-Fi", default_width=520, default_height=660, window_position=Gtk.WindowPosition.CENTER)
        self.client = client
        self.device = device
        self.refresh_pending = False
        self.connect("key-press-event", self.on_key)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=18)
        header = Gtk.Box(spacing=8)
        title = Gtk.Label(xalign=0)
        title.set_markup("<b>可見的網路</b>")
        self.spinner = Gtk.Spinner()
        header.pack_start(title, False, False, 0)
        header.pack_start(self.spinner, False, False, 0)
        outer.pack_start(header, False, False, 0)

        self.listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.listbox.set_header_func(self.add_separator)
        self.listbox.connect("row-activated", self.on_row_activated)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                    propagate_natural_height=True, max_content_height=560)
        scroll.add(self.listbox)
        # 視窗先開到夠高；掃描後清單變長時不用再調整視窗，超過高度才出現捲軸
        frame = Gtk.Frame(valign=Gtk.Align.START)
        frame.add(scroll)
        outer.pack_start(frame, True, True, 0)
        self.add(outer)

        # 網路清單、連線狀態變動時重畫清單
        for sig in ("access-point-added", "access-point-removed", "notify::active-access-point",
                    "notify::state", "notify::last-scan"):
            device.connect(sig, self.queue_refresh)
        for sig in ("connection-added", "connection-removed"):
            client.connect(sig, self.queue_refresh)

        self.refresh()
        self.spinner.start()
        device.request_scan_async(None, self.on_scan_done)

    def on_scan_done(self, device, result):
        try:
            device.request_scan_finish(result)
        except GLib.Error:
            pass  # 剛掃描過時會被拒絕，沿用現有清單即可
        # 掃描結果會陸續送達，稍等一下再停止轉圈
        GLib.timeout_add_seconds(3, self.spinner.stop)

    @staticmethod
    def add_separator(row, before):
        if before and not row.get_header():
            row.set_header(Gtk.Separator())

    def saved_connections(self):
        saved = {}
        for conn in self.client.get_connections():
            wireless = conn.get_setting_wireless()
            if conn.get_connection_type() == "802-11-wireless" and wireless and wireless.get_ssid():
                saved[NM.utils_ssid_to_utf8(wireless.get_ssid().get_data())] = conn
        return saved

    def queue_refresh(self, *_):
        if not self.refresh_pending:
            self.refresh_pending = True
            GLib.idle_add(self.refresh)

    def refresh(self):
        self.refresh_pending = False
        saved = self.saved_connections()
        active_ap = self.device.get_active_access_point()
        active_ssid = ssid_of(active_ap) if active_ap else None
        connected = self.device.get_state() == NM.DeviceState.ACTIVATED

        # 同名網路（多個基地台）只留訊號最強的；目前連線的排最上面，其餘依訊號排序
        best = {}
        for ap in self.device.get_access_points():
            ssid = ssid_of(ap)
            if ssid and (ssid not in best or ap.get_strength() > best[ssid].get_strength()):
                best[ssid] = ap
        aps = sorted(best.values(), key=lambda ap: (ssid_of(ap) != active_ssid, -ap.get_strength()))

        for row in self.listbox.get_children():
            self.listbox.remove(row)
        for ap in aps:
            ssid = ssid_of(ap)
            status = ""
            if ssid == active_ssid:
                status = "已連線" if connected else "連線中…"
            self.listbox.add(self.make_row(ap, ssid, status, saved.get(ssid)))
        self.listbox.show_all()
        return False

    def make_row(self, ap, ssid, status, conn):
        row = Gtk.ListBoxRow()
        row.ap, row.ssid, row.conn, row.is_active = ap, ssid, conn, bool(status)
        box = Gtk.Box(spacing=6, margin_start=14, margin_end=8, margin_top=6, margin_bottom=6,
                      height_request=34)
        box.pack_start(Gtk.Image.new_from_icon_name(signal_icon(ap.get_strength()), Gtk.IconSize.MENU),
                       False, False, 0)
        lock = Gtk.Image.new_from_icon_name("network-wireless-encrypted-symbolic", Gtk.IconSize.MENU)
        lock.set_opacity(1 if is_secure(ap) else 0)
        box.pack_start(lock, False, False, 0)
        box.pack_start(Gtk.Label(label=ssid, xalign=0, margin_start=6), True, True, 0)
        if status:
            label = Gtk.Label(label=status)
            label.get_style_context().add_class("dim-label")
            box.pack_start(label, False, False, 6)
        if conn:
            gear = Gtk.Button.new_from_icon_name("emblem-system-symbolic", Gtk.IconSize.BUTTON)
            gear.set_valign(Gtk.Align.CENTER)
            gear.set_tooltip_text("設定")
            gear.connect("clicked", lambda _b: subprocess.Popen(
                ["nm-connection-editor", f"--edit={conn.get_uuid()}"]))
            box.pack_start(gear, False, False, 0)
        row.add(box)
        return row

    def on_row_activated(self, _listbox, row):
        if row.is_active:
            return
        ssid, ap = row.ssid, row.ap
        if row.conn:
            def done(client, result):
                try:
                    client.activate_connection_finish(result)
                except GLib.Error as e:
                    notify(f"連線失敗：{ssid}（{e.message}）")
            self.client.activate_connection_async(row.conn, self.device, ap.get_path(), None, done)
        elif is_enterprise(ap):
            notify(f"{ssid} 是企業網路（802.1X），請第一次先用系統設定連線")
            subprocess.Popen(["gnome-control-center", "wifi"])
        else:
            # 密碼由 GNOME 跳出視窗詢問，跟系統設定的行為一樣
            def done(client, result):
                try:
                    ac = client.add_and_activate_connection_finish(result)
                except GLib.Error as e:
                    notify(f"連線失敗：{ssid}（{e.message}）")
                    return
                ac.connect("notify::state", self.on_new_connection_state, ssid, {"ok": False})
            self.client.add_and_activate_connection_async(None, self.device, ap.get_path(), None, done)

    @staticmethod
    def on_new_connection_state(ac, _pspec, ssid, seen):
        state = ac.get_state()
        if state == NM.ActiveConnectionState.ACTIVATED:
            seen["ok"] = True
        if state != NM.ActiveConnectionState.DEACTIVATED or seen["ok"]:
            return
        # 新網路從沒連上就中斷（例如密碼錯、取消輸入）時刪掉剛建立的設定，下次可重新輸入密碼
        notify(f"連線失敗：{ssid}")
        conn = ac.get_connection()
        if conn:
            conn.delete_async(None, None, None)

    def on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.close()


if __name__ == "__main__":
    nm_client = NM.Client.new(None)
    wifi = next((d for d in nm_client.get_devices() if isinstance(d, NM.DeviceWifi)), None)
    if wifi is None:
        notify("找不到無線網路卡")
    else:
        win = WifiWindow(nm_client, wifi)
        win.connect("destroy", Gtk.main_quit)
        win.show_all()
        Gtk.main()
