import os
import sys

if sys.platform.startswith("win"):
    os.environ.setdefault("KIVY_GL_BACKEND", "angle_sdl2")

import shutil
import mimetypes
import threading
import subprocess
import platform as py_platform

from kivy.app import App
from kivy.utils import platform as kivy_platform
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView

from core import ConfigManager, create_api_app, ServerThread, clean_filename, format_size
from discovery import NetworkDiscovery, get_local_ip
from client import PeerClient

API_PORT = 5000

if kivy_platform not in ("android", "ios"):
    Window.size = (980, 680)
    Window.minimum_width = 760
    Window.minimum_height = 520

# Paleta moderna, prietenoasa si aerisita (Dark Slate)
C_BG = (0.07, 0.09, 0.14, 1)
C_PANEL = (0.10, 0.13, 0.20, 1)
C_CARD = (0.14, 0.18, 0.27, 1)
C_CARD_SEL = (0.17, 0.26, 0.40, 1)
C_CARD_LOCK = (0.11, 0.14, 0.20, 1)
C_PRIMARY = (0.15, 0.58, 0.92, 1)
C_PRIMARY_H = (0.22, 0.66, 0.98, 1)
C_OK = (0.14, 0.72, 0.42, 1)
C_WARN = (0.85, 0.56, 0.14, 1)
C_DANGER = (0.82, 0.24, 0.24, 1)
C_MUTED_BTN = (0.20, 0.25, 0.35, 1)
C_TEXT = (0.95, 0.97, 0.99, 1)
C_MUTED = (0.60, 0.67, 0.77, 1)

Window.clearcolor = C_BG

STREAMABLE_EXTS = {
    ".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v",
    ".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac",
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp",
    ".pdf",
}


# ---------------- WIDGETE MODERNE ROTUNJITE ----------------
class RoundedBox(BoxLayout):
    def __init__(self, bg_color=C_CARD, radius=10, **kwargs):
        super().__init__(**kwargs)
        self._bg_color = bg_color
        self._radius = [dp(radius)] * 4
        with self.canvas.before:
            self._color_instr = Color(*bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=self._radius)
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size

    def set_bg(self, color):
        self._bg_color = color
        self._color_instr.rgba = color


class FlatButton(Button):
    def __init__(self, bg_color=C_PRIMARY, radius=8, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("color", C_TEXT)
        super().__init__(**kwargs)
        self._bg_color = bg_color
        self._radius = [dp(radius)] * 4
        with self.canvas.before:
            self._c = Color(*bg_color)
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=self._radius)
        self.bind(pos=self._upd, size=self._upd, state=self._upd_state)

    def _upd(self, *_):
        self._r.pos = self.pos
        self._r.size = self.size

    def _upd_state(self, *_):
        r, g, b, a = self._bg_color
        if self.state == "down":
            self._c.rgba = (max(0, r * 0.8), max(0, g * 0.8), max(0, b * 0.8), a)
        else:
            self._c.rgba = (r, g, b, a)

    def set_bg(self, color):
        self._bg_color = color
        self._upd_state()


class FlatToggle(ToggleButton):
    def __init__(self, on_color=C_OK, off_color=C_MUTED_BTN, radius=8, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("color", C_TEXT)
        super().__init__(**kwargs)
        self._on_c = on_color
        self._off_c = off_color
        self._radius = [dp(radius)] * 4
        with self.canvas.before:
            self._c = Color(*(on_color if self.state == "down" else off_color))
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=self._radius)
        self.bind(pos=self._upd, size=self._upd, state=self._upd_state)

    def _upd(self, *_):
        self._r.pos = self.pos
        self._r.size = self.size

    def _upd_state(self, *_):
        self._c.rgba = self._on_c if self.state == "down" else self._off_c


class SmoothProgressBar(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._ratio = 0.0
        with self.canvas:
            Color(0.08, 0.10, 0.16, 1)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(6)] * 4)
            self._fill_c = Color(*C_PRIMARY)
            self._fill = RoundedRectangle(pos=self.pos, size=(0, self.height), radius=[dp(6)] * 4)
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._fill.pos = self.pos
        self._fill.size = (self.width * self._ratio, self.height)

    def set_value(self, ratio, color=C_PRIMARY):
        self._ratio = max(0.0, min(1.0, float(ratio)))
        self._fill_c.rgba = color
        self._fill.size = (self.width * self._ratio, self.height)


# ---------------- UTILITARE SISTEM ----------------
def detect_os_name():
    if kivy_platform == "android":
        return "Android"
    s = py_platform.system()
    if s == "Windows":
        return "Windows"
    if s == "Darwin":
        return "macOS"
    return s or "Linux"


def request_android_permissions():
    if kivy_platform == "android":
        try:
            from android.permissions import request_permissions, Permission
            perms = [Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE]
            for extra in ("READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO", "READ_MEDIA_AUDIO"):
                if hasattr(Permission, extra):
                    perms.append(getattr(Permission, extra))
            request_permissions(perms)
        except Exception:
            pass


def default_browse_path():
    if kivy_platform == "android":
        for p in ("/storage/emulated/0", "/sdcard"):
            if os.path.isdir(p):
                return p
    return os.path.expanduser("~")


def open_local_file_natively(filepath):
    if kivy_platform == "android":
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            mime = mimetypes.guess_type(filepath)[0] or "*/*"
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(Uri.parse("file://" + filepath), mime)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            PythonActivity.mActivity.startActivity(intent)
        except Exception:
            pass
    elif sys.platform.startswith("win"):
        os.startfile(filepath)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", filepath])
    else:
        subprocess.Popen(["xdg-open", filepath])


def try_stream_natively(url, filename):
    if kivy_platform == "android":
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            mime = mimetypes.guess_type(filename)[0] or "*/*"
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(Uri.parse(url), mime)
            PythonActivity.mActivity.startActivity(intent)
            return True
        except Exception:
            return False

    candidates = [
        shutil.which("vlc"),
        shutil.which("mpv"),
        r"C:\Program Files\VideoLAN\VLC\vlc.exe",
        r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
    ]
    for exe in candidates:
        if exe and os.path.isfile(exe):
            try:
                subprocess.Popen([exe, url])
                return True
            except Exception:
                pass
    return False


# ---------------- APLICATIA PRINCIPALA ----------------
class TransferLocalApp(App):
    def _is_compact(self):
        return Window.width < dp(680)

    def build(self):
        self.title = "Transfer Local LAN"
        self.os_name = detect_os_name()
        request_android_permissions()

        data_dir = os.path.join(self.user_data_dir, "TransferLocalLAN_v3")
        self.cfg = ConfigManager(data_dir, os_name=self.os_name)

        self.server_thread = None
        self.discovery = NetworkDiscovery(
            device_id=self.cfg.device_id,
            get_name_fn=lambda: self.cfg.device_name,
            os_name=self.os_name,
            api_port=API_PORT,
            on_peer_found=self._on_peer_found,
        )

        self.selected_device_id = None
        self.remote_client = None
        self.remote_folder = None  # None = lista de dosare, altfel (item_id, sub, root_name, perms)
        self.right_mode = "device"  # device | share | perms
        self.mobile_panel = "devices"  # devices | right
        self.compact = self._is_compact()

        self.root_box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))

        # 1. BARA DE SUS (adaptiva: 2 randuri pe telefon, 1 rand pe tableta/PC)
        self.top_bar = RoundedBox(bg_color=C_PANEL, radius=12, size_hint_y=None)
        self.my_lbl = Label(
            text=self._my_header_text(),
            markup=True, halign="left", valign="middle", color=C_TEXT,
            shorten=True, shorten_from="right",
        )
        self.my_lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))

        self.btn_row = BoxLayout(spacing=dp(6))
        self.btn_scan = FlatButton(text="Scanează", bg_color=C_OK, bold=True)
        self.btn_scan.bind(on_release=self._do_scan)

        self.btn_share = FlatButton(text="Share-ul meu", bg_color=C_MUTED_BTN, bold=True)
        self.btn_share.bind(on_release=lambda *_: self.set_right_mode("share"))

        self.btn_perms = FlatButton(text="Permisiuni", bg_color=C_MUTED_BTN, bold=True)
        self.btn_perms.bind(on_release=lambda *_: self.set_right_mode("perms"))

        self.btn_name = FlatButton(text="Nume", bg_color=C_MUTED_BTN)
        self.btn_name.bind(on_release=self.popup_rename)

        self.btn_row.add_widget(self.btn_scan)
        self.btn_row.add_widget(self.btn_share)
        self.btn_row.add_widget(self.btn_perms)
        self.btn_row.add_widget(self.btn_name)

        self.top_bar.add_widget(self.my_lbl)
        self.top_bar.add_widget(self.btn_row)
        self.root_box.add_widget(self.top_bar)

        # 2. TAB-URI PENTRU TELEFON (vizibile doar pe ecrane inguste)
        self.m_tabs = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        self.m_btn_dev = FlatButton(text="Dispozitive", bg_color=C_PRIMARY, bold=True, font_size=dp(13))
        self.m_btn_dev.bind(on_release=lambda *_: self.switch_mobile_panel("devices"))
        self.m_btn_right = FlatButton(text="Dosare", bg_color=C_MUTED_BTN, bold=True, font_size=dp(13))
        self.m_btn_right.bind(on_release=lambda *_: self.switch_mobile_panel("right"))
        self.m_tabs.add_widget(self.m_btn_dev)
        self.m_tabs.add_widget(self.m_btn_right)
        self.root_box.add_widget(self.m_tabs)

        # 3. ZONA CENTRALA
        self.body_box = BoxLayout(orientation="horizontal", spacing=dp(10))

        # Panou Stanga: Toate dispozitivele
        self.left_panel = RoundedBox(
            bg_color=C_PANEL, radius=12, orientation="vertical",
            padding=dp(10), spacing=dp(8),
        )
        left_hdr = Label(
            text="[b]Dispozitive în rețea[/b]", markup=True,
            font_size=dp(14), color=C_TEXT, size_hint_y=None, height=dp(24),
            halign="left", valign="middle",
        )
        left_hdr.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.left_panel.add_widget(left_hdr)

        dev_scroll = ScrollView()
        self.dev_grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        self.dev_grid.bind(minimum_height=self.dev_grid.setter("height"))
        dev_scroll.add_widget(self.dev_grid)
        self.left_panel.add_widget(dev_scroll)

        # Panou Dreapta: Continut dinamic
        self.right_panel = RoundedBox(
            bg_color=C_PANEL, radius=12, orientation="vertical",
            padding=dp(10), spacing=dp(8),
        )
        self.root_box.add_widget(self.body_box)

        # 4. BARA DE TRANSFER (Jos)
        self.tx_box = RoundedBox(
            bg_color=C_PANEL, radius=12, orientation="vertical",
            size_hint_y=None, height=dp(72), padding=(dp(12), dp(8)), spacing=dp(4),
        )
        tx_top = BoxLayout(size_hint_y=None, height=dp(20), spacing=dp(6))
        self.tx_title = Label(
            text="Gata de transfer — alege un dispozitiv.",
            font_size=dp(12), color=C_MUTED, halign="left", valign="middle",
            shorten=True, shorten_from="right",
        )
        self.tx_title.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        tx_top.add_widget(self.tx_title)

        self.tx_pct = Label(
            text="", font_size=dp(12.5), bold=True, color=C_PRIMARY_H,
            size_hint_x=None, width=dp(62), halign="right", valign="middle",
        )
        self.tx_pct.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        tx_top.add_widget(self.tx_pct)
        self.tx_box.add_widget(tx_top)

        self.tx_bar = SmoothProgressBar(size_hint_y=None, height=dp(12))
        self.tx_box.add_widget(self.tx_bar)

        self.tx_details = Label(
            text="", font_size=dp(11), color=C_MUTED,
            size_hint_y=None, height=dp(18), halign="left", valign="middle",
            shorten=True, shorten_from="right",
        )
        self.tx_details.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.tx_box.add_widget(self.tx_details)
        self.root_box.add_widget(self.tx_box)

        self._apply_responsive_layout()
        Window.bind(size=self._on_window_resize)

        Clock.schedule_once(lambda *_: self._start_services(), 0.2)
        Clock.schedule_interval(lambda *_: self._periodic_refresh(), 2.5)
        return self.root_box

    def _on_window_resize(self, *_):
        new_compact = self._is_compact()
        if new_compact != self.compact:
            self.compact = new_compact
            self._apply_responsive_layout()
            self._render_devices()
            self._render_right()

    def _apply_responsive_layout(self):
        c = self.compact
        if c:
            self.root_box.padding = dp(8)
            self.root_box.spacing = dp(6)
            self.top_bar.orientation = "vertical"
            self.top_bar.height = dp(92)
            self.top_bar.padding = (dp(10), dp(8))
            self.top_bar.spacing = dp(6)

            self.my_lbl.size_hint = (1, None)
            self.my_lbl.height = dp(34)

            self.btn_row.size_hint = (1, None)
            self.btn_row.height = dp(38)
            self.btn_scan.text = "Scanează"
            self.btn_scan.size_hint_x = 1.05
            self.btn_scan.font_size = dp(12)
            self.btn_share.text = "Share"
            self.btn_share.size_hint_x = 0.85
            self.btn_share.font_size = dp(12)
            self.btn_perms.text = "Permisiuni"
            self.btn_perms.size_hint_x = 1.15
            self.btn_perms.font_size = dp(12)
            self.btn_name.text = "Nume"
            self.btn_name.size_hint_x = 0.75
            self.btn_name.font_size = dp(12)

            if self.m_tabs.parent is None:
                self.root_box.add_widget(self.m_tabs, index=2)
            self._update_mobile_tab_label()
            self.left_panel.size_hint = (1, 1)
            self.right_panel.size_hint = (1, 1)
            self._sync_body_widgets()
        else:
            self.root_box.padding = dp(12)
            self.root_box.spacing = dp(10)
            self.top_bar.orientation = "horizontal"
            self.top_bar.height = dp(58)
            self.top_bar.padding = (dp(14), dp(8))
            self.top_bar.spacing = dp(10)

            self.my_lbl.size_hint = (1, 1)

            self.btn_row.size_hint = (None, 1)
            self.btn_row.width = dp(410)
            self.btn_scan.text = "Scanează"
            self.btn_scan.size_hint_x = None
            self.btn_scan.width = dp(96)
            self.btn_scan.font_size = dp(13.5)
            self.btn_share.text = "Share-ul meu"
            self.btn_share.size_hint_x = None
            self.btn_share.width = dp(118)
            self.btn_share.font_size = dp(13.5)
            self.btn_perms.text = "Permisiuni"
            self.btn_perms.size_hint_x = None
            self.btn_perms.width = dp(104)
            self.btn_perms.font_size = dp(13.5)
            self.btn_name.text = "Nume"
            self.btn_name.size_hint_x = None
            self.btn_name.width = dp(70)
            self.btn_name.font_size = dp(13.5)

            if self.m_tabs.parent is not None:
                self.root_box.remove_widget(self.m_tabs)
            self.left_panel.size_hint = (0.33, 1)
            self.right_panel.size_hint = (0.67, 1)
            self._sync_body_widgets()

    def _sync_body_widgets(self):
        self.body_box.clear_widgets()
        if self.compact:
            if self.mobile_panel == "devices":
                self.body_box.add_widget(self.left_panel)
            else:
                self.body_box.add_widget(self.right_panel)
        else:
            self.body_box.add_widget(self.left_panel)
            self.body_box.add_widget(self.right_panel)

    def _update_mobile_tab_label(self):
        if self.right_mode == "share":
            self.m_btn_right.text = "Share-ul meu"
        elif self.right_mode == "perms":
            self.m_btn_right.text = "Permisiuni"
        else:
            self.m_btn_right.text = "Dosare"

    def switch_mobile_panel(self, panel):
        self.mobile_panel = panel
        self.m_btn_dev.set_bg(C_PRIMARY if panel == "devices" else C_MUTED_BTN)
        self.m_btn_right.set_bg(C_PRIMARY if panel == "right" else C_MUTED_BTN)
        if self.compact:
            self._sync_body_widgets()

    def _my_header_text(self):
        return (
            f"[b][size=15sp]{self.cfg.device_name}[/size][/b]\n"
            f"[size=11sp][color=#60a5fa]{self.os_name}  •  {get_local_ip()}:{API_PORT}[/color][/size]"
        )

    def _start_services(self):
        try:
            api = create_api_app(self.cfg)
            self.server_thread = ServerThread(api, port=API_PORT)
            self.server_thread.start()
            self.discovery.start()
            self.discovery.send_scan()
            self.set_idle_status("Online — scanare automată activă.")
        except Exception as e:
            self.set_idle_status(f"Eroare server: {e}")
        self._render_devices()
        self._render_right()

    def _on_peer_found(self, peer):
        self.cfg.register_device(peer["id"], peer["name"], peer["os"], peer["ip"], peer["port"])

    def _periodic_refresh(self):
        self.my_lbl.text = self._my_header_text()
        self._render_devices()

    def _do_scan(self, *_):
        self.discovery.send_scan()
        self.set_idle_status("Se scanează rețeaua locală...")
        if self.compact:
            self.switch_mobile_panel("devices")
        Clock.schedule_once(lambda *_: self._render_devices(), 0.6)

    # ---------------- TRANSFER BAR ----------------
    def set_idle_status(self, msg):
        def _upd(*_):
            self.tx_title.text = str(msg)
            self.tx_title.color = C_MUTED
            self.tx_pct.text = ""
            self.tx_details.text = ""
            self.tx_bar.set_value(0.0, C_PRIMARY)
        Clock.schedule_once(_upd)

    def update_transfer(self, label, done, total, speed_bps, color=C_PRIMARY):
        def _upd(*_):
            self.tx_title.text = label
            self.tx_title.color = C_TEXT
            if total and total > 0:
                ratio = min(1.0, done / total)
                rem = max(0, total - done)
                pct = ratio * 100.0
                self.tx_pct.text = f"{pct:.1f}%"
                self.tx_pct.color = color
                self.tx_bar.set_value(ratio, color)
                eta_str = ""
                if speed_bps > 0 and rem > 0:
                    sec = int(rem / speed_bps)
                    eta_str = f" • ~{sec // 60}m {sec % 60}s" if sec >= 60 else f" • ~{sec}s"
                if self.compact:
                    self.tx_details.text = f"{format_size(done)} / {format_size(total)} • {format_size(speed_bps)}/s{eta_str}"
                else:
                    self.tx_details.text = (
                        f"Transferat: {format_size(done)}   |   "
                        f"Rămas: {format_size(rem)}   |   "
                        f"Total: {format_size(total)}   |   "
                        f"{format_size(speed_bps)}/s{eta_str}"
                    )
            else:
                self.tx_pct.text = "..."
                self.tx_bar.set_value(0.25, color)
                self.tx_details.text = f"Transferat: {format_size(done)} • {format_size(speed_bps)}/s"
        Clock.schedule_once(_upd)

    # ---------------- PANOU STANGA: DISPOZITIVE ----------------
    def _get_all_devices_sorted(self):
        online_map = self.discovery.get_online_map()
        known = {d["id"]: d for d in self.cfg.list_devices()}
        merged = []
        for pid, d in known.items():
            is_on = pid in online_map
            info = dict(d)
            if is_on:
                info.update(online_map[pid])
            info["online"] = is_on
            merged.append(info)
        for pid, p in online_map.items():
            if pid not in known:
                info = dict(p)
                info["online"] = True
                merged.append(info)
        merged.sort(key=lambda x: (not x["online"], x.get("name", "").lower()))
        return merged

    def _render_devices(self):
        self.dev_grid.clear_widgets()
        devices = self._get_all_devices_sorted()
        if not devices:
            empty = Label(
                text="Niciun alt dispozitiv găsit.\nDeschide aplicația și pe celălalt aparat din Wi-Fi.",
                color=C_MUTED, font_size=dp(12.5), halign="center", valign="middle",
                size_hint_y=None, height=dp(90),
            )
            empty.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(12), None)))
            self.dev_grid.add_widget(empty)
            return

        for d in devices:
            is_sel = (d["id"] == self.selected_device_id and self.right_mode == "device")
            bg = C_CARD_SEL if is_sel else C_CARD
            card = RoundedBox(bg_color=bg, radius=10, size_hint_y=None, height=dp(60), padding=(dp(10), dp(6)), spacing=dp(6))

            dot_col = "#22c55e" if d["online"] else "#64748b"
            status_txt = "Online" if d["online"] else "Offline"
            lbl = Label(
                text=f"[color={dot_col}]●[/color] [b]{d['name']}[/b]\n"
                     f"[size=11sp][color=#94a3b8]{d.get('os','')} • {d.get('ip','')} • {status_txt}[/color][/size]",
                markup=True, halign="left", valign="middle", color=C_TEXT,
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            card.add_widget(lbl)

            btn = FlatButton(
                text=">" if not is_sel else "•",
                bg_color=C_PRIMARY if d["online"] else C_MUTED_BTN,
                size_hint_x=None, width=dp(40), bold=True,
            )
            btn.bind(on_release=lambda _, dev=d: self.select_device(dev))
            card.add_widget(btn)
            self.dev_grid.add_widget(card)

    def select_device(self, dev):
        self.selected_device_id = dev["id"]
        self.selected_device = dev
        self.remote_folder = None
        self.right_mode = "device"
        self._update_top_btns()
        self._update_mobile_tab_label()
        self._render_devices()
        if self.compact:
            self.switch_mobile_panel("right")
        if not dev.get("online"):
            self._render_right_offline(dev)
            return
        self.remote_client = PeerClient(
            dev["ip"], dev.get("port", API_PORT),
            self.cfg.device_id, self.cfg.device_name, self.os_name, API_PORT
        )
        self._load_remote_view()

    def _update_top_btns(self):
        self.btn_share.set_bg(C_PRIMARY if self.right_mode == "share" else C_MUTED_BTN)
        self.btn_perms.set_bg(C_PRIMARY if self.right_mode == "perms" else C_MUTED_BTN)

    def set_right_mode(self, mode):
        self.right_mode = mode
        self._update_top_btns()
        self._update_mobile_tab_label()
        self._render_devices()
        self._render_right()
        if self.compact:
            self.switch_mobile_panel("right")

    def _render_right(self):
        self.right_panel.clear_widgets()
        if self.right_mode == "share":
            self._build_share_view()
        elif self.right_mode == "perms":
            self._build_perms_view()
        elif self.selected_device_id and hasattr(self, "selected_device"):
            self._load_remote_view()
        else:
            welcome = Label(
                text="[b][size=16sp]Bine ai venit![/size][/b]\n\n"
                     "[color=#94a3b8]• Alege un dispozitiv pentru a-i vedea dosarele.\n"
                     "• Apasă [b]Share[/b] ca să adaugi dosarele pe care le împarți.\n"
                     "• Apasă [b]Permisiuni[/b] ca să alegi exact cine la ce dosar are acces.[/color]",
                markup=True, halign="center", valign="middle", color=C_TEXT,
            )
            welcome.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(20), None)))
            self.right_panel.add_widget(welcome)

    def _render_right_offline(self, dev):
        self.right_panel.clear_widgets()
        lbl = Label(
            text=f"[b]{dev['name']}[/b] este momentan offline.\n\n"
                 f"[color=#94a3b8]Poți să-i configurezi permisiunile oricând din tab-ul [b]Permisiuni[/b].[/color]",
            markup=True, halign="center", valign="middle", color=C_TEXT,
        )
        lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(20), None)))
        self.right_panel.add_widget(lbl)

    # ---------------- PANOU DREAPTA: DOSARE DISPOZITIV ----------------
    def _load_remote_view(self):
        dev = self.selected_device
        self.right_panel.clear_widgets()

        title_lbl = Label(
            text=f"[b]{dev['name']}[/b]", markup=True, font_size=dp(15),
            halign="left", valign="middle", color=C_TEXT,
            shorten=True, shorten_from="right",
        )
        title_lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.remote_title_lbl = title_lbl

        if self.compact:
            hdr = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(68), spacing=dp(6))
            title_lbl.size_hint_y = None
            title_lbl.height = dp(24)
            hdr.add_widget(title_lbl)

            act = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
            if self.remote_folder is not None:
                back = FlatButton(text="< Înapoi", bg_color=C_MUTED_BTN, font_size=dp(12))
                back.bind(on_release=self._remote_back)
                act.add_widget(back)
                _iid, _sub, _rn, perms = self.remote_folder
                if perms.get("write"):
                    up = FlatButton(text="+ Trimite", bg_color=C_OK, bold=True, font_size=dp(12))
                    up.bind(on_release=lambda *_: self._open_file_chooser(False, self._do_upload))
                    act.add_widget(up)
            ref = FlatButton(text="Reîncarcă", bg_color=C_MUTED_BTN, font_size=dp(12))
            ref.bind(on_release=lambda *_: self._load_remote_view())
            act.add_widget(ref)
            hdr.add_widget(act)
            self.right_panel.add_widget(hdr)
        else:
            hdr = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
            if self.remote_folder is not None:
                back = FlatButton(text="< Înapoi", bg_color=C_MUTED_BTN, size_hint_x=None, width=dp(86))
                back.bind(on_release=self._remote_back)
                hdr.add_widget(back)
            hdr.add_widget(title_lbl)
            if self.remote_folder is not None:
                _iid, _sub, _rn, perms = self.remote_folder
                if perms.get("write"):
                    up = FlatButton(text="+ Trimite fișier", bg_color=C_OK, size_hint_x=None, width=dp(122), bold=True)
                    up.bind(on_release=lambda *_: self._open_file_chooser(False, self._do_upload))
                    hdr.add_widget(up)
            ref = FlatButton(text="Reîncarcă", bg_color=C_MUTED_BTN, size_hint_x=None, width=dp(88))
            ref.bind(on_release=lambda *_: self._load_remote_view())
            hdr.add_widget(ref)
            self.right_panel.add_widget(hdr)

        scroll = ScrollView()
        self.remote_grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        self.remote_grid.bind(minimum_height=self.remote_grid.setter("height"))
        scroll.add_widget(self.remote_grid)
        self.right_panel.add_widget(scroll)

        self.remote_grid.add_widget(Label(text="Se încarcă...", color=C_MUTED, size_hint_y=None, height=dp(48)))

        def worker():
            try:
                if self.remote_folder is None:
                    items = self.remote_client.list_folders()
                    Clock.schedule_once(lambda *_: self._render_remote_folders(items))
                else:
                    iid, sub, _rn, _p = self.remote_folder
                    data = self.remote_client.browse(iid, sub)
                    Clock.schedule_once(lambda *_: self._render_remote_entries(iid, data))
            except Exception as e:
                err = str(e)
                Clock.schedule_once(lambda *_: self._show_remote_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def _show_remote_error(self, msg):
        self.remote_grid.clear_widgets()
        lbl = Label(text=msg, color=C_WARN, halign="center", valign="middle", size_hint_y=None, height=dp(70))
        lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(16), None)))
        self.remote_grid.add_widget(lbl)

    def _perm_badges_text(self, perms):
        parts = []
        if perms.get("read"):
            parts.append("[color=#4ade80]Citire[/color]")
        if perms.get("transfer"):
            parts.append("[color=#38bdf8]Transfer[/color]")
        if perms.get("write"):
            parts.append("[color=#facc15]Scriere[/color]")
        if not parts:
            return "[color=#f87171]Fără acces (Blocat)[/color]"
        return "Acces: " + " • ".join(parts)

    def _render_remote_folders(self, items):
        self.remote_grid.clear_widgets()
        self.remote_title_lbl.text = f"[b]{self.selected_device['name']}[/b]  [size=11sp][color=#94a3b8]({len(items)} dosare)[/color][/size]"
        if not items:
            self.remote_grid.add_widget(Label(text="Acest dispozitiv nu are dosare partajate.", color=C_MUTED, size_hint_y=None, height=dp(60)))
            return

        for it in items:
            perms = it["perms"]
            has_acc = it["has_access"]
            icon = "[DIR]" if it["is_dir"] else "[FILE]"
            name_col = "#f1f5f9" if has_acc else "#64748b"
            lbl = Label(
                text=f"[color={name_col}][b]{icon} {it['name']}[/b][/color]  [size=11sp][color=#94a3b8]{it['size']}[/color][/size]\n"
                     f"[size=11sp]{self._perm_badges_text(perms)}[/size]",
                markup=True, halign="left", valign="middle",
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))

            if self.compact:
                card = RoundedBox(
                    bg_color=C_CARD if has_acc else C_CARD_LOCK, radius=10,
                    orientation="vertical", size_hint_y=None, height=dp(90),
                    padding=(dp(10), dp(8)), spacing=dp(6),
                )
                lbl.size_hint_y = None
                lbl.height = dp(34)
                card.add_widget(lbl)
                row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
                if it["is_dir"]:
                    if perms.get("read"):
                        ob = FlatButton(text="Deschide", bg_color=C_PRIMARY, bold=True, font_size=dp(12))
                        ob.bind(on_release=lambda _, i=it: self._enter_folder(i["id"], "", i["name"], i["perms"]))
                        row.add_widget(ob)
                    elif perms.get("write"):
                        up = FlatButton(text="Trimite", bg_color=C_OK, bold=True, font_size=dp(12))
                        up.bind(on_release=lambda _, i=it: self._upload_to_root(i["id"], i["name"]))
                        row.add_widget(up)
                    if perms.get("transfer"):
                        zb = FlatButton(text="ZIP", bg_color=C_MUTED_BTN, size_hint_x=0.5, font_size=dp(12))
                        zb.bind(on_release=lambda _, i=it: self._do_download(i["id"], "", f"{i['name']}.zip"))
                        row.add_widget(zb)
                else:
                    if perms.get("read"):
                        rb = FlatButton(text="Rulează", bg_color=C_OK, bold=True, font_size=dp(12))
                        rb.bind(on_release=lambda _, i=it: self._do_run(i["id"], "", i["name"]))
                        row.add_widget(rb)
                    if perms.get("transfer"):
                        db = FlatButton(text="Descarcă", bg_color=C_PRIMARY, font_size=dp(12))
                        db.bind(on_release=lambda _, i=it: self._do_download(i["id"], "", i["name"]))
                        row.add_widget(db)
                if not has_acc:
                    lk = FlatButton(text="Blocat", bg_color=(0.25, 0.16, 0.18, 1), font_size=dp(12))
                    row.add_widget(lk)
                card.add_widget(row)
            else:
                card = RoundedBox(
                    bg_color=C_CARD if has_acc else C_CARD_LOCK, radius=10,
                    size_hint_y=None, height=dp(64), padding=(dp(12), dp(8)), spacing=dp(8),
                )
                card.add_widget(lbl)
                if it["is_dir"]:
                    if perms.get("read"):
                        ob = FlatButton(text="Deschide", bg_color=C_PRIMARY, size_hint_x=None, width=dp(88), bold=True)
                        ob.bind(on_release=lambda _, i=it: self._enter_folder(i["id"], "", i["name"], i["perms"]))
                        card.add_widget(ob)
                    elif perms.get("write"):
                        up = FlatButton(text="Trimite", bg_color=C_OK, size_hint_x=None, width=dp(80), bold=True)
                        up.bind(on_release=lambda _, i=it: self._upload_to_root(i["id"], i["name"]))
                        card.add_widget(up)
                    if perms.get("transfer"):
                        zb = FlatButton(text="ZIP", bg_color=C_MUTED_BTN, size_hint_x=None, width=dp(52))
                        zb.bind(on_release=lambda _, i=it: self._do_download(i["id"], "", f"{i['name']}.zip"))
                        card.add_widget(zb)
                else:
                    if perms.get("read"):
                        rb = FlatButton(text="Rulează", bg_color=C_OK, size_hint_x=None, width=dp(78), bold=True)
                        rb.bind(on_release=lambda _, i=it: self._do_run(i["id"], "", i["name"]))
                        card.add_widget(rb)
                    if perms.get("transfer"):
                        db = FlatButton(text="Descarcă", bg_color=C_PRIMARY, size_hint_x=None, width=dp(82))
                        db.bind(on_release=lambda _, i=it: self._do_download(i["id"], "", i["name"]))
                        card.add_widget(db)
                if not has_acc:
                    lk = FlatButton(text="Blocat", bg_color=(0.25, 0.16, 0.18, 1), size_hint_x=None, width=dp(74))
                    card.add_widget(lk)

            self.remote_grid.add_widget(card)

    def _enter_folder(self, iid, sub, root_name, perms):
        self.remote_folder = (iid, sub, root_name, perms)
        self._load_remote_view()

    def _remote_back(self, *_):
        if self.remote_folder is None:
            return
        iid, sub, rn, perms = self.remote_folder
        if not sub:
            self.remote_folder = None
        else:
            parts = sub.split("/")
            parts.pop()
            self.remote_folder = (iid, "/".join(parts), rn, perms)
        self._load_remote_view()

    def _render_remote_entries(self, iid, data):
        self.remote_grid.clear_widgets()
        rn = data["root_name"]
        sub = data["sub"]
        perms = data["perms"]
        self.remote_folder = (iid, sub, rn, perms)
        self.remote_title_lbl.text = f"[b]{rn}[/b]" + (f" / {sub}" if sub else "")

        entries = data["entries"]
        if not entries:
            self.remote_grid.add_widget(Label(text="Dosar gol.", color=C_MUTED, size_hint_y=None, height=dp(56)))
            return

        for e in entries:
            icon = "[DIR]" if e["is_dir"] else "[FILE]"
            lbl = Label(
                text=f"[b]{icon} {e['name']}[/b]\n[size=11sp][color=#94a3b8]{e['size']}[/color][/size]",
                markup=True, halign="left", valign="middle", color=C_TEXT,
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))

            if self.compact:
                card = RoundedBox(
                    bg_color=C_CARD, radius=9, orientation="vertical",
                    size_hint_y=None, height=dp(84), padding=(dp(10), dp(6)), spacing=dp(6),
                )
                lbl.size_hint_y = None
                lbl.height = dp(34)
                card.add_widget(lbl)
                row = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6))
                if e["is_dir"]:
                    ob = FlatButton(text="Deschide", bg_color=C_PRIMARY, bold=True, font_size=dp(12))
                    ob.bind(on_release=lambda _, ent=e: self._enter_folder(iid, ent["rel"], rn, perms))
                    row.add_widget(ob)
                else:
                    rb = FlatButton(text="Rulează", bg_color=C_OK, bold=True, font_size=dp(12))
                    rb.bind(on_release=lambda _, ent=e: self._do_run(iid, ent["rel"], ent["name"]))
                    row.add_widget(rb)
                    if perms.get("transfer"):
                        db = FlatButton(text="Descarcă", bg_color=C_PRIMARY, font_size=dp(12))
                        db.bind(on_release=lambda _, ent=e: self._do_download(iid, ent["rel"], ent["name"]))
                        row.add_widget(db)
                    if perms.get("write"):
                        xb = FlatButton(text="X", bg_color=C_DANGER, size_hint_x=None, width=dp(40), font_size=dp(12))
                        xb.bind(on_release=lambda _, ent=e: self._do_delete(iid, ent["rel"], ent["name"]))
                        row.add_widget(xb)
                card.add_widget(row)
            else:
                card = RoundedBox(bg_color=C_CARD, radius=9, size_hint_y=None, height=dp(54), padding=(dp(12), dp(6)), spacing=dp(6))
                card.add_widget(lbl)
                if e["is_dir"]:
                    ob = FlatButton(text="Deschide", bg_color=C_PRIMARY, size_hint_x=None, width=dp(86), bold=True)
                    ob.bind(on_release=lambda _, ent=e: self._enter_folder(iid, ent["rel"], rn, perms))
                    card.add_widget(ob)
                else:
                    rb = FlatButton(text="Rulează", bg_color=C_OK, size_hint_x=None, width=dp(76), bold=True)
                    rb.bind(on_release=lambda _, ent=e: self._do_run(iid, ent["rel"], ent["name"]))
                    card.add_widget(rb)
                    if perms.get("transfer"):
                        db = FlatButton(text="Desc.", bg_color=C_PRIMARY, size_hint_x=None, width=dp(62))
                        db.bind(on_release=lambda _, ent=e: self._do_download(iid, ent["rel"], ent["name"]))
                        card.add_widget(db)
                    if perms.get("write"):
                        xb = FlatButton(text="X", bg_color=C_DANGER, size_hint_x=None, width=dp(36))
                        xb.bind(on_release=lambda _, ent=e: self._do_delete(iid, ent["rel"], ent["name"]))
                        card.add_widget(xb)

            self.remote_grid.add_widget(card)

    # ---------------- ACTIUNI TRANSFER / RULARE ----------------
    def _do_run(self, iid, sub, filename):
        ext = os.path.splitext(filename)[1].lower()
        url = self.remote_client.stream_url(iid, sub)
        if ext in STREAMABLE_EXTS and try_stream_natively(url, filename):
            self.set_idle_status(f"Rulare directă (stream): {filename}")
            return

        dest = os.path.join(self.cfg.cache_dir, clean_filename(filename))

        def worker():
            try:
                self.remote_client.download_file(
                    iid, dest, sub=sub, endpoint="stream",
                    on_progress=lambda d, t, s: self.update_transfer(f"Deschidere: {filename}", d, t, s, C_OK),
                )
                Clock.schedule_once(lambda *_: open_local_file_natively(dest))
                Clock.schedule_once(lambda *_: self.set_idle_status(f"Deschis: {filename}"), 1.2)
            except Exception as e:
                self.set_idle_status(str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _do_download(self, iid, sub, filename):
        dest = os.path.join(self.cfg.downloads_dir, clean_filename(filename))

        def worker():
            try:
                self.remote_client.download_file(
                    iid, dest, sub=sub, endpoint="download",
                    on_progress=lambda d, t, s: self.update_transfer(f"Descărcare: {filename}", d, t, s, C_PRIMARY),
                )
                Clock.schedule_once(lambda *_: self.set_idle_status(f"Salvat în Descărcări: {filename}"), 1.5)
            except Exception as e:
                self.set_idle_status(str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _upload_to_root(self, iid, name):
        self._open_file_chooser(False, lambda paths: self._do_upload(paths, target_override=(iid, "")))

    def _do_upload(self, paths, target_override=None):
        if target_override:
            iid, sub = target_override
        elif self.remote_folder:
            iid, sub, _rn, _p = self.remote_folder
        else:
            iid, sub = self.cfg.RECEIVED_ID, ""

        def worker():
            for p in paths:
                if not os.path.isfile(p):
                    continue
                fn = os.path.basename(p)
                try:
                    self.remote_client.upload_file(
                        p, iid, sub=sub,
                        on_progress=lambda d, t, s, f=fn: self.update_transfer(f"Trimitere: {f}", d, t, s, C_OK),
                    )
                except Exception as e:
                    self.set_idle_status(str(e))
                    return
            Clock.schedule_once(lambda *_: self.set_idle_status("Transfer finalizat cu succes!"), 1.2)
            if self.remote_folder:
                Clock.schedule_once(lambda *_: self._load_remote_view())

        threading.Thread(target=worker, daemon=True).start()

    def _do_delete(self, iid, sub, filename):
        def worker():
            try:
                self.remote_client.delete_file(iid, sub)
                self.set_idle_status(f"Șters: {filename}")
                Clock.schedule_once(lambda *_: self._load_remote_view())
            except Exception as e:
                self.set_idle_status(str(e))

        threading.Thread(target=worker, daemon=True).start()

    # ---------------- PANOU DREAPTA: SHARE-UL MEU ----------------
    def _build_share_view(self):
        lbl = Label(
            text="[b]Dosarele și fișierele mele la share[/b]",
            markup=True, font_size=dp(15), halign="left", valign="middle", color=C_TEXT,
        )
        lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))

        if self.compact:
            hdr = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(68), spacing=dp(6))
            lbl.size_hint_y = None
            lbl.height = dp(24)
            lbl.shorten = True
            hdr.add_widget(lbl)
            row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
            bd = FlatButton(text="+ Adaugă dosar", bg_color=C_PRIMARY, bold=True, font_size=dp(12))
            bd.bind(on_release=lambda *_: self._open_file_chooser(True, self._add_shares))
            bf = FlatButton(text="+ Adaugă fișier", bg_color=C_MUTED_BTN, bold=True, font_size=dp(12))
            bf.bind(on_release=lambda *_: self._open_file_chooser(False, self._add_shares))
            row.add_widget(bd)
            row.add_widget(bf)
            hdr.add_widget(row)
        else:
            hdr = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
            hdr.add_widget(lbl)
            bd = FlatButton(text="+ Adaugă dosar", bg_color=C_PRIMARY, size_hint_x=None, width=dp(120), bold=True)
            bd.bind(on_release=lambda *_: self._open_file_chooser(True, self._add_shares))
            hdr.add_widget(bd)
            bf = FlatButton(text="+ Adaugă fișier", bg_color=C_MUTED_BTN, size_hint_x=None, width=dp(116), bold=True)
            bf.bind(on_release=lambda *_: self._open_file_chooser(False, self._add_shares))
            hdr.add_widget(bf)
        self.right_panel.add_widget(hdr)

        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        scroll.add_widget(grid)
        self.right_panel.add_widget(scroll)

        items = self.cfg.list_shares(include_received=True)
        for it in items:
            card = RoundedBox(bg_color=C_CARD, radius=9, size_hint_y=None, height=dp(58), padding=(dp(12), dp(6)), spacing=dp(8))
            tag = "[DIR]" if it["is_dir"] else "[FILE]"
            extra = " (implicit)" if it["system"] else ""
            t = Label(
                text=f"[b]{tag} {it['name']}{extra}[/b]\n[size=11sp][color=#94a3b8]{it['size']}[/color][/size]",
                markup=True, halign="left", valign="middle", color=C_TEXT,
                shorten=True, shorten_from="right",
            )
            t.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            card.add_widget(t)
            if not it["system"]:
                rm = FlatButton(text="Scoate", bg_color=C_DANGER, size_hint_x=None, width=dp(72), font_size=dp(12))
                rm.bind(on_release=lambda _, iid=it["id"]: self._remove_share(iid))
                card.add_widget(rm)
            grid.add_widget(card)

    def _add_shares(self, paths):
        for p in paths:
            self.cfg.add_share(p)
        self.set_idle_status("Lista de share a fost actualizată.")
        self._render_right()

    def _remove_share(self, iid):
        self.cfg.remove_share(iid)
        self.set_idle_status("Scos din share (fișierul original NU a fost șters).")
        self._render_right()

    # ---------------- PANOU DREAPTA: PERMISIUNI PE DISPOZITIV + PE DOSAR ----------------
    def _build_perms_view(self):
        devices = self._get_all_devices_sorted()
        hdr = Label(
            text="[b]Permisiuni pe dispozitiv și pe dosar[/b]\n"
                 "[size=11sp][color=#94a3b8]Alege un dispozitiv, apoi bifează la ce dosare are acces (Citire / Transfer / Scriere).[/color][/size]",
            markup=True, halign="left", valign="top", size_hint_y=None, color=C_TEXT,
        )
        hdr.bind(
            width=lambda i, v: setattr(i, "text_size", (v, None)),
            texture_size=lambda i, v: setattr(i, "height", v[1] + dp(6)),
        )
        self.right_panel.add_widget(hdr)

        if not devices:
            empty = Label(text="Nu există dispozitive detectate încă.", color=C_MUTED, halign="center", valign="middle")
            empty.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(16), None)))
            self.right_panel.add_widget(empty)
            return

        if not hasattr(self, "perm_dev_id") or not any(d["id"] == self.perm_dev_id for d in devices):
            self.perm_dev_id = devices[0]["id"]

        # Selector rapid dispozitiv (cu scroll orizontal ca sa nu se inghesuie)
        dev_scroll = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(40), bar_width=0)
        dev_bar = GridLayout(rows=1, spacing=dp(6), size_hint=(None, 1))
        dev_bar.bind(minimum_width=dev_bar.setter("width"))
        for d in devices:
            sel = (d["id"] == self.perm_dev_id)
            b = FlatButton(
                text=d["name"], bg_color=C_PRIMARY if sel else C_MUTED_BTN, bold=sel,
                size_hint_x=None, width=max(dp(96), dp(len(d["name"]) * 8 + 24)),
                font_size=dp(12.5),
            )
            b.bind(on_release=lambda _, did=d["id"]: self._select_perm_dev(did))
            dev_bar.add_widget(b)
        dev_scroll.add_widget(dev_bar)
        self.right_panel.add_widget(dev_scroll)

        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        scroll.add_widget(grid)
        self.right_panel.add_widget(scroll)

        shares = self.cfg.list_shares(include_received=True)
        for s in shares:
            p = self.cfg.get_folder_permissions(self.perm_dev_id, s["id"])
            tag = "[DIR]" if s["is_dir"] else "[FILE]"
            lbl = Label(
                text=f"[b]{tag} {s['name']}[/b]", markup=True,
                halign="left", valign="middle", color=C_TEXT,
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            all_on = p["read"] and p["transfer"] and p["write"]

            if self.compact:
                card = RoundedBox(
                    bg_color=C_CARD, radius=10, orientation="vertical",
                    size_hint_y=None, height=dp(84), padding=(dp(10), dp(8)), spacing=dp(6),
                )
                lbl.size_hint_y = None
                lbl.height = dp(24)
                card.add_widget(lbl)

                trow = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
                for key, title in [("read", "Citire"), ("transfer", "Transfer"), ("write", "Scriere")]:
                    tb = FlatToggle(
                        text=title, state="down" if p[key] else "normal",
                        on_color=C_OK, off_color=C_MUTED_BTN,
                        bold=True, font_size=dp(11.5),
                    )
                    tb.bind(on_release=lambda inst, sid=s["id"], pk=key: self.cfg.set_folder_permission(self.perm_dev_id, sid, pk, inst.state == "down"))
                    trow.add_widget(tb)
                ab = FlatButton(
                    text="Nimic" if all_on else "Tot",
                    bg_color=C_DANGER if all_on else C_PRIMARY,
                    size_hint_x=0.75, font_size=dp(11.5),
                )
                ab.bind(on_release=lambda _, sid=s["id"], nxt=not all_on: self._toggle_all_folder_perms(sid, nxt))
                trow.add_widget(ab)
                card.add_widget(trow)
            else:
                card = RoundedBox(bg_color=C_CARD, radius=10, size_hint_y=None, height=dp(58), padding=(dp(12), dp(8)), spacing=dp(6))
                card.add_widget(lbl)
                for key, title in [("read", "Citire"), ("transfer", "Transfer"), ("write", "Scriere")]:
                    tb = FlatToggle(
                        text=title, state="down" if p[key] else "normal",
                        on_color=C_OK, off_color=C_MUTED_BTN,
                        size_hint_x=None, width=dp(74), bold=True,
                    )
                    tb.bind(on_release=lambda inst, sid=s["id"], pk=key: self.cfg.set_folder_permission(self.perm_dev_id, sid, pk, inst.state == "down"))
                    card.add_widget(tb)
                ab = FlatButton(
                    text="Nimic" if all_on else "Tot",
                    bg_color=C_DANGER if all_on else C_PRIMARY,
                    size_hint_x=None, width=dp(56),
                )
                ab.bind(on_release=lambda _, sid=s["id"], nxt=not all_on: self._toggle_all_folder_perms(sid, nxt))
                card.add_widget(ab)

            grid.add_widget(card)

    def _select_perm_dev(self, did):
        self.perm_dev_id = did
        self._render_right()

    def _toggle_all_folder_perms(self, sid, allow):
        self.cfg.set_folder_all_permissions(self.perm_dev_id, sid, allow)
        self._render_right()

    # ---------------- POPUPS ----------------
    def popup_rename(self, *_):
        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
        ti = TextInput(text=self.cfg.device_name, multiline=False, font_size=dp(15))
        box.add_widget(ti)
        btn = FlatButton(text="Salvează", bg_color=C_PRIMARY, size_hint_y=None, height=dp(42), bold=True)
        box.add_widget(btn)
        pop_w = min(Window.width * 0.92, dp(360))
        pop = Popup(title="Numele acestui dispozitiv", content=box, size_hint=(None, None), size=(pop_w, dp(170)))

        def save(*_):
            self.cfg.set_device_name(ti.text)
            self.discovery.send_scan()
            self.my_lbl.text = self._my_header_text()
            pop.dismiss()

        btn.bind(on_release=save)
        pop.open()

    def _open_file_chooser(self, dirselect, on_done):
        box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))
        chooser = FileChooserListView(
            path=default_browse_path(), dirselect=dirselect, multiselect=not dirselect
        )
        box.add_widget(chooser)
        btns = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        cb = FlatButton(text="Anulează", bg_color=C_MUTED_BTN)
        ob = FlatButton(text="Selectează", bg_color=C_PRIMARY, bold=True)
        btns.add_widget(cb)
        btns.add_widget(ob)
        box.add_widget(btns)
        sh = (0.95, 0.88) if self.compact else (0.88, 0.85)
        pop = Popup(title="Alege un dosar" if dirselect else "Alege fișiere", content=box, size_hint=sh)
        cb.bind(on_release=pop.dismiss)

        def ok(*_):
            sel = list(chooser.selection)
            if dirselect and not sel:
                sel = [chooser.path]
            pop.dismiss()
            if sel:
                on_done(sel)

        ob.bind(on_release=ok)
        pop.open()

    def on_stop(self):
        self.discovery.stop()
        if self.server_thread:
            try:
                self.server_thread.shutdown()
            except Exception:
                pass


if __name__ == "__main__":
    TransferLocalApp().run()
