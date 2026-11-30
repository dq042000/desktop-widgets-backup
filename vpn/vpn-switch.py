#!/usr/bin/env python3
"""VPN quick switcher: list VPN connections with on/off switches, like GNOME Settings."""
import subprocess

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("NM", "1.0")
from gi.repository import Gdk, GLib, Gtk, NM  # noqa: E402

VPN_TYPES = ("vpn", "wireguard")


def notify(body):
    subprocess.Popen(["notify-send", "VPN", body])


class VpnRow(Gtk.ListBoxRow):
    def __init__(self, client, conn):
        super().__init__(activatable=False, selectable=False)
        self.client = client
        self.conn = conn

        box = Gtk.Box(spacing=12, margin_start=14, margin_end=8, margin_top=8, margin_bottom=8)
        label = Gtk.Label(label=conn.get_id(), xalign=0, hexpand=True)
        self.switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.switch.connect("state-set", self.on_state_set)
        gear = Gtk.Button.new_from_icon_name("emblem-system-symbolic", Gtk.IconSize.BUTTON)
        gear.set_valign(Gtk.Align.CENTER)
        gear.set_tooltip_text("設定")
        gear.connect("clicked", self.on_gear)
        box.pack_start(label, True, True, 0)
        box.pack_start(self.switch, False, False, 0)
        box.pack_start(gear, False, False, 0)
        self.add(box)
        self.sync()

    def active_connection(self):
        uuid = self.conn.get_uuid()
        return next((ac for ac in self.client.get_active_connections() if ac.get_uuid() == uuid), None)

    def sync(self):
        """依 NetworkManager 的實際狀態更新開關；連線中時開關會顯示為切換中。"""
        ac = self.active_connection()
        state = ac.get_state() if ac else NM.ActiveConnectionState.DEACTIVATED
        self.switch.handler_block_by_func(self.on_state_set)
        self.switch.set_active(state in (NM.ActiveConnectionState.ACTIVATING,
                                         NM.ActiveConnectionState.ACTIVATED))
        self.switch.set_state(state == NM.ActiveConnectionState.ACTIVATED)
        self.switch.handler_unblock_by_func(self.on_state_set)

    def on_state_set(self, _switch, on):
        name = self.conn.get_id()
        if on:
            def done(client, result):
                try:
                    client.activate_connection_finish(result)
                except GLib.Error as e:
                    notify(f"連線失敗：{name}（{e.message}）")
                    self.sync()
            self.client.activate_connection_async(self.conn, None, None, None, done)
        else:
            ac = self.active_connection()
            if ac:
                def done(client, result):
                    try:
                        client.deactivate_connection_finish(result)
                    except GLib.Error as e:
                        notify(f"中斷失敗：{name}（{e.message}）")
                        self.sync()
                self.client.deactivate_connection_async(ac, None, done)
        # 回傳 True：開關的實際狀態由 sync() 依 NetworkManager 回報決定
        return True

    def on_gear(self, _button):
        subprocess.Popen(["nm-connection-editor", f"--edit={self.conn.get_uuid()}"])


class VpnWindow(Gtk.Window):
    def __init__(self, client):
        super().__init__(title="VPN", default_width=460, window_position=Gtk.WindowPosition.CENTER)
        self.client = client
        self.connect("key-press-event", self.on_key)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=18)
        header = Gtk.Label(xalign=0)
        header.set_markup("<b>VPN</b>")
        outer.pack_start(header, False, False, 0)

        self.listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.listbox.set_header_func(self.add_separator)
        frame = Gtk.Frame()
        frame.add(self.listbox)
        outer.pack_start(frame, True, True, 0)
        self.add(outer)

        self.rows = []
        for conn in client.get_connections():
            if conn.get_connection_type() in VPN_TYPES:
                row = VpnRow(client, conn)
                self.rows.append(row)
                self.listbox.add(row)
        if not self.rows:
            empty = Gtk.Label(label="沒有 VPN 連線，請先到系統設定新增", margin=18)
            self.listbox.add(empty)

        # VPN 連上、中斷時更新開關
        client.connect("active-connection-added", self.on_active_added)
        client.connect("active-connection-removed", lambda *_: self.sync_all())
        for ac in client.get_active_connections():
            ac.connect("notify::state", lambda *_: self.sync_all())

    @staticmethod
    def add_separator(row, before):
        if before and not row.get_header():
            row.set_header(Gtk.Separator())

    def on_active_added(self, _client, ac):
        ac.connect("notify::state", lambda *_: self.sync_all())
        self.sync_all()

    def sync_all(self):
        for row in self.rows:
            row.sync()

    def on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.close()


if __name__ == "__main__":
    win = VpnWindow(NM.Client.new(None))
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
