import os
import sys

if sys.platform.startswith("win"):
    os.environ.setdefault("KIVY_GL_BACKEND", "angle_sdl2")

from kivy.config import Config
Config.set("input", "mouse", "mouse,disable_multitouch")

import time
import uuid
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
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.stacklayout import StackLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.behaviors import ButtonBehavior

from core import ConfigManager, create_api_app, ServerThread, clean_filename, format_size
from discovery import NetworkDiscovery, get_local_ip
from client import PeerClient

API_PORT = 5000
APP_TITLE = "Transfer Local LAN"
APP_VERSION = "3.5"
LOCAL_DEV_ID = "__local__"
AUTHOR_LINE = "Aplicație creată și dezvoltată de GOP Ovidiu"
CONTACT_LINE = "Nr. Telefon/WhatsApp: +40 766 517 650"


def resource_path(rel_path):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)


IS_TOUCH = kivy_platform in ("android", "ios")

def fsz(size):
    """Mareste usor scrisul pe telefon si tableta."""
    return dp(size + (2.5 if IS_TOUCH else 0.0))

def hsz(size):
    """Mareste usor inaltimea butoanelor/randurilor pe telefon si tableta."""
    return dp(size + (10.0 if IS_TOUCH else 0.0))

if not IS_TOUCH:
    Window.size = (1060, 700)
    Window.minimum_width = 640
    Window.minimum_height = 480

THEMES = {
    "light": {
        "C_BG": (0.94, 0.95, 0.97, 1),
        "C_PANEL": (1.0, 1.0, 1.0, 1),
        "C_PANEL_ALT": (0.97, 0.98, 0.99, 1),
        "C_BORDER": (0.84, 0.87, 0.91, 1),
        "C_ROW": (1.0, 1.0, 1.0, 1),
        "C_ROW_SEL": (0.86, 0.93, 1.0, 1),
        "C_ROW_LOCK": (0.96, 0.96, 0.97, 1),
        "C_PRIMARY": (0.0, 0.40, 0.75, 1),
        "C_OK": (0.09, 0.56, 0.30, 1),
        "C_WARN": (0.78, 0.45, 0.04, 1),
        "C_DANGER": (0.77, 0.17, 0.17, 1),
        "C_BTN": (0.93, 0.94, 0.96, 1),
        "C_BTN_TEXT": (0.12, 0.14, 0.18, 1),
        "C_TEXT": (0.11, 0.13, 0.17, 1),
        "C_MUTED": (0.38, 0.43, 0.50, 1),
        "C_WHITE": (1.0, 1.0, 1.0, 1),
        "HEX_ACCENT": "#0067C0",
        "HEX_MUTED": "#616E80",
        "HEX_DIR": "#C7730A",
        "HEX_FILE": "#0067C0",
    },
    "dark": {
        "C_BG": (0.07, 0.08, 0.11, 1),
        "C_PANEL": (0.11, 0.13, 0.17, 1),
        "C_PANEL_ALT": (0.14, 0.16, 0.21, 1),
        "C_BORDER": (0.24, 0.27, 0.34, 1),
        "C_ROW": (0.12, 0.14, 0.19, 1),
        "C_ROW_SEL": (0.16, 0.28, 0.44, 1),
        "C_ROW_LOCK": (0.10, 0.11, 0.15, 1),
        "C_PRIMARY": (0.12, 0.53, 0.88, 1),
        "C_OK": (0.12, 0.64, 0.36, 1),
        "C_WARN": (0.85, 0.52, 0.08, 1),
        "C_DANGER": (0.84, 0.24, 0.24, 1),
        "C_BTN": (0.20, 0.23, 0.29, 1),
        "C_BTN_TEXT": (0.94, 0.95, 0.98, 1),
        "C_TEXT": (0.94, 0.95, 0.98, 1),
        "C_MUTED": (0.64, 0.69, 0.77, 1),
        "C_WHITE": (1.0, 1.0, 1.0, 1),
        "HEX_ACCENT": "#4DA3FF",
        "HEX_MUTED": "#A3B0C4",
        "HEX_DIR": "#F5A623",
        "HEX_FILE": "#4DA3FF",
    },
}

CURRENT_THEME = "light"
C_BG = C_PANEL = C_PANEL_ALT = C_BORDER = C_ROW = C_ROW_SEL = C_ROW_LOCK = None
C_PRIMARY = C_OK = C_WARN = C_DANGER = C_BTN = C_BTN_TEXT = C_TEXT = C_MUTED = C_WHITE = None
HEX_ACCENT = HEX_MUTED = HEX_DIR = HEX_FILE = ""

def apply_palette(theme_name="light"):
    global CURRENT_THEME, C_BG, C_PANEL, C_PANEL_ALT, C_BORDER, C_ROW, C_ROW_SEL, C_ROW_LOCK
    global C_PRIMARY, C_OK, C_WARN, C_DANGER, C_BTN, C_BTN_TEXT, C_TEXT, C_MUTED, C_WHITE
    global HEX_ACCENT, HEX_MUTED, HEX_DIR, HEX_FILE
    CURRENT_THEME = "dark" if theme_name == "dark" else "light"
    p = THEMES[CURRENT_THEME]
    C_BG = p["C_BG"]
    C_PANEL = p["C_PANEL"]
    C_PANEL_ALT = p["C_PANEL_ALT"]
    C_BORDER = p["C_BORDER"]
    C_ROW = p["C_ROW"]
    C_ROW_SEL = p["C_ROW_SEL"]
    C_ROW_LOCK = p["C_ROW_LOCK"]
    C_PRIMARY = p["C_PRIMARY"]
    C_OK = p["C_OK"]
    C_WARN = p["C_WARN"]
    C_DANGER = p["C_DANGER"]
    C_BTN = p["C_BTN"]
    C_BTN_TEXT = p["C_BTN_TEXT"]
    C_TEXT = p["C_TEXT"]
    C_MUTED = p["C_MUTED"]
    C_WHITE = p["C_WHITE"]
    HEX_ACCENT = p["HEX_ACCENT"]
    HEX_MUTED = p["HEX_MUTED"]
    HEX_DIR = p["HEX_DIR"]
    HEX_FILE = p["HEX_FILE"]
    Window.clearcolor = C_BG

apply_palette("light")

STREAMABLE_EXTS = {
    ".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v",
    ".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac",
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp",
    ".pdf",
}


# ---------------- WIDGETE STIL WINDOWS ----------------
class RoundedBox(BoxLayout):
    def __init__(self, bg_color=None, border_color=None, radius=8, **kwargs):
        super().__init__(**kwargs)
        if bg_color is None:
            bg_color = C_PANEL
        self._bg_color = bg_color
        self._border_color = border_color
        self._radius = [dp(radius)] * 4
        with self.canvas.before:
            self._color_instr = Color(*bg_color)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=self._radius)
            if border_color:
                self._bc = Color(*border_color)
                self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(radius)), width=1.0)
            else:
                self._bc = None
                self._line = None
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        if self._line:
            self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius[0])

    def set_bg(self, color):
        self._bg_color = color
        self._color_instr.rgba = color

    def set_border(self, color):
        if self._bc and color is not None:
            self._bc.rgba = color


class ClickableRow(ButtonBehavior, RoundedBox):
    pass


class FlatButton(Button):
    def __init__(self, bg_color=None, text_color=None, border_color='__DEFAULT__', radius=6, **kwargs):
        if bg_color is None:
            bg_color = C_BTN
        if border_color == '__DEFAULT__':
            border_color = C_BORDER
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        if text_color is None:
            text_color = C_WHITE if bg_color in (C_PRIMARY, C_OK, C_DANGER, C_WARN) else C_BTN_TEXT
        kwargs["color"] = text_color
        super().__init__(**kwargs)
        self._bg_color = bg_color
        self._radius = [dp(radius)] * 4
        with self.canvas.before:
            self._c = Color(*bg_color)
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=self._radius)
            if border_color:
                self._bc = Color(*border_color)
                self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(radius)), width=1.0)
            else:
                self._bc = None
                self._line = None
        self.bind(pos=self._upd, size=self._upd, state=self._upd_state, disabled=self._upd_state)

    def _upd(self, *_):
        self._r.pos = self.pos
        self._r.size = self.size
        if self._line:
            self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius[0])

    def _upd_state(self, *_):
        r, g, b, a = self._bg_color
        if self.disabled:
            self._c.rgba = C_BTN
            self.opacity = 0.42
        else:
            self.opacity = 1.0
            if self.state == "down":
                self._c.rgba = (max(0, r * 0.86), max(0, g * 0.86), max(0, b * 0.86), a)
            else:
                self._c.rgba = (r, g, b, a)

    def set_bg(self, color, text_color=None):
        self._bg_color = color
        if text_color is not None:
            self.color = text_color
        else:
            self.color = C_WHITE if color in (C_PRIMARY, C_OK, C_DANGER, C_WARN) else C_BTN_TEXT
        self._upd_state()


class FlatToggle(ToggleButton):
    def __init__(self, on_color=None, off_color=None, radius=6, **kwargs):
        if on_color is None:
            on_color = C_OK
        if off_color is None:
            off_color = C_BTN
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("color", C_BTN_TEXT)
        super().__init__(**kwargs)
        self._on_c = on_color
        self._off_c = off_color
        self._radius = [dp(radius)] * 4
        with self.canvas.before:
            self._c = Color(*(on_color if self.state == "down" else off_color))
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=self._radius)
            Color(*C_BORDER)
            self._line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(radius)), width=1.0)
        self.bind(pos=self._upd, size=self._upd, state=self._upd_state)
        self._upd_state()

    def _upd(self, *_):
        self._r.pos = self.pos
        self._r.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius[0])

    def _upd_state(self, *_):
        is_on = self.state == "down"
        self._c.rgba = self._on_c if is_on else self._off_c
        self.color = C_WHITE if is_on else C_BTN_TEXT


class SmoothProgressBar(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._ratio = 0.0
        with self.canvas:
            Color(0.88, 0.90, 0.93, 1)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(5)] * 4)
            self._fill_c = Color(*C_PRIMARY)
            self._fill = RoundedRectangle(pos=self.pos, size=(0, self.height), radius=[dp(5)] * 4)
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


def make_light_popup(title, content, size_hint=(None, None), size=None):
    wrapper = RoundedBox(bg_color=C_PANEL, border_color=C_BORDER, radius=10, orientation="vertical", padding=dp(10))
    wrapper.add_widget(content)
    kw = {
        "title": title,
        "title_color": C_TEXT,
        "title_size": fsz(14),
        "separator_color": C_PRIMARY,
        "background": "",
        "background_color": C_PANEL_ALT,
        "content": wrapper,
        "size_hint": size_hint,
    }
    if size is not None:
        kw["size"] = size
    return Popup(**kw)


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



_keep_alive_refs = {"wake": None, "wifi": None}


def acquire_keep_alive():
    if kivy_platform == "android":
        try:
            from jnius import autoclass
            Context = autoclass("android.content.Context")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            activity = PythonActivity.mActivity
            pm = activity.getSystemService(Context.POWER_SERVICE)
            PowerManager = autoclass("android.os.PowerManager")
            wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "TransferLocalLAN::WakeLock")
            wl.setReferenceCounted(False)
            if not wl.isHeld():
                wl.acquire()
            _keep_alive_refs["wake"] = wl

            wm = activity.getApplicationContext().getSystemService(Context.WIFI_SERVICE)
            WifiManager = autoclass("android.net.wifi.WifiManager")
            wfl = wm.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "TransferLocalLAN::WifiLock")
            wfl.setReferenceCounted(False)
            if not wfl.isHeld():
                wfl.acquire()
            _keep_alive_refs["wifi"] = wfl
        except Exception:
            pass
    elif sys.platform.startswith("win"):
        try:
            import ctypes
            # ES_CONTINUOUS | ES_SYSTEM_REQUIRED (pastreaza PC-ul activ, ecranul se poate opri)
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        except Exception:
            pass


def release_keep_alive():
    if kivy_platform == "android":
        for key in ("wake", "wifi"):
            lock = _keep_alive_refs.get(key)
            if lock is not None:
                try:
                    if lock.isHeld():
                        lock.release()
                except Exception:
                    pass
                _keep_alive_refs[key] = None
    elif sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        except Exception:
            pass


def minimize_android_app():
    if kivy_platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            PythonActivity.mActivity.moveTaskToBack(True)
            return True
        except Exception:
            return False
    return False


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
        # Acces complet la toate fisierele (SD / USB) pe Android 11+ (API 30+)
        try:
            from jnius import autoclass
            BuildVersion = autoclass("android.os.Build$VERSION")
            if BuildVersion.SDK_INT >= 30:
                Environment = autoclass("android.os.Environment")
                if not Environment.isExternalStorageManager():
                    Settings = autoclass("android.provider.Settings")
                    Intent = autoclass("android.content.Intent")
                    Uri = autoclass("android.net.Uri")
                    PythonActivity = autoclass("org.kivy.android.PythonActivity")
                    activity = PythonActivity.mActivity
                    intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION)
                    intent.setData(Uri.parse("package:" + activity.getPackageName()))
                    activity.startActivity(intent)
        except Exception:
            pass


def default_browse_path():
    if kivy_platform == "android":
        for p in ("/storage/emulated/0", "/sdcard"):
            if os.path.isdir(p):
                return p
    return os.path.expanduser("~")



def list_storage_roots():
    roots = []
    if sys.platform.startswith("win"):
        import string
        try:
            import ctypes
            bitmask = ctypes.windll.kernel32.GetLogicalDrives()
            for i, letter in enumerate(string.ascii_uppercase):
                if bitmask & (1 << i):
                    drive = letter + ":" + os.sep
                    label_buf = ctypes.create_unicode_buffer(256)
                    try:
                        ctypes.windll.kernel32.GetVolumeInformationW(
                            drive, label_buf, 256, None, None, None, None, 0
                        )
                    except Exception:
                        pass
                    vol = label_buf.value.strip()
                    title = f"{letter}: ({vol})" if vol else f"{letter}:\\"
                    roots.append((title, drive))
        except Exception:
            for letter in string.ascii_uppercase:
                drive = letter + ":" + os.sep
                if os.path.isdir(drive):
                    roots.append((drive, drive))
        home = os.path.expanduser("~")
        for name, sub in [("Desktop", "Desktop"), ("Descărcări", "Downloads"), ("Documente", "Documents"), ("Imagini", "Pictures"), ("Muzică", "Music"), ("Filme", "Videos")]:
            p = os.path.join(home, sub)
            if os.path.isdir(p):
                roots.append((name, p))
    elif kivy_platform == "android":
        seen_paths = set()
        shortcuts = [
            ("Intern", "/storage/emulated/0"),
            ("Descărcări", "/storage/emulated/0/Download"),
            ("Documente", "/storage/emulated/0/Documents"),
            ("Imagini", "/storage/emulated/0/Pictures"),
            ("Muzică", "/storage/emulated/0/Music"),
            ("Filme", "/storage/emulated/0/Movies"),
            ("DCIM", "/storage/emulated/0/DCIM"),
        ]
        for name, p in shortcuts:
            if os.path.isdir(p):
                roots.append((name, p))
                seen_paths.add(os.path.realpath(p))

        # Detectare card SD / stick USB cu numele real prin Android StorageManager
        try:
            from jnius import autoclass
            Context = autoclass("android.content.Context")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            activity = PythonActivity.mActivity
            sm = activity.getSystemService(Context.STORAGE_SERVICE)
            volumes = sm.getStorageVolumes()
            for i in range(volumes.size()):
                vol = volumes.get(i)
                try:
                    if vol.isPrimary():
                        continue
                except Exception:
                    pass
                vol_path = None
                try:
                    f_dir = vol.getDirectory()
                    if f_dir is not None:
                        vol_path = f_dir.getAbsolutePath()
                except Exception:
                    pass
                if not vol_path:
                    try:
                        uuid_str = vol.getUuid()
                        if uuid_str:
                            cand = os.path.join("/storage", str(uuid_str))
                            if os.path.isdir(cand):
                                vol_path = cand
                    except Exception:
                        pass
                if not vol_path or not os.path.isdir(vol_path):
                    continue
                rp = os.path.realpath(vol_path)
                if rp in seen_paths:
                    continue
                desc = ""
                try:
                    d = vol.getDescription(activity)
                    if d:
                        desc = str(d).strip()
                except Exception:
                    pass
                label = desc if desc else f"Card/USB ({os.path.basename(vol_path)})"
                roots.append((label, vol_path))
                seen_paths.add(rp)
        except Exception:
            pass

        # Fallback: scanare directa /storage pentru volume nedetectate mai sus
        try:
            for entry in os.listdir("/storage"):
                if entry not in ("emulated", "self"):
                    p = os.path.join("/storage", entry)
                    if os.path.isdir(p):
                        rp = os.path.realpath(p)
                        if rp not in seen_paths:
                            roots.append((f"Card/USB ({entry})", p))
                            seen_paths.add(rp)
        except Exception:
            pass
    else:
        roots.append(("Acasă", os.path.expanduser("~")))
        roots.append(("/", "/"))
    return roots


def open_local_file_natively(filepath, open_with=False):
    if kivy_platform == "android":
        try:
            from jnius import autoclass
            try:
                StrictMode = autoclass("android.os.StrictMode")
                VmPolicyBuilder = autoclass("android.os.StrictMode$VmPolicy$Builder")
                StrictMode.setVmPolicy(VmPolicyBuilder().build())
            except Exception:
                pass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            mime = mimetypes.guess_type(filepath)[0] or "*/*"
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(Uri.parse("file://" + filepath), mime)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            if open_with:
                chooser = Intent.createChooser(intent, "Deschide cu...")
                PythonActivity.mActivity.startActivity(chooser)
            else:
                PythonActivity.mActivity.startActivity(intent)
        except Exception:
            pass
    elif sys.platform.startswith("win"):
        if open_with:
            subprocess.Popen(["rundll32.exe", "shell32.dll,OpenAs_RunDLL", os.path.abspath(filepath)])
        else:
            os.startfile(filepath)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", filepath])
    else:
        subprocess.Popen(["xdg-open", filepath])


def open_native_windows_dialog(dirselect=False):
    if not sys.platform.startswith("win"):
        return []
    try:
        if dirselect:
            ps = (
                "Add-Type -AssemblyName System.Windows.Forms; "
                "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
                "$d.Description = 'Alege un dosar'; "
                "if ($d.ShowDialog() -eq 'OK') { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Write-Output $d.SelectedPath }"
            )
        else:
            ps = (
                "Add-Type -AssemblyName System.Windows.Forms; "
                "$d = New-Object System.Windows.Forms.OpenFileDialog; "
                "$d.Multiselect = $true; "
                "$d.Title = 'Alege fisiere'; "
                "if ($d.ShowDialog() -eq 'OK') { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8; $d.FileNames | ForEach-Object { Write-Output $_ } }"
            )
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-STA", "-Command", ps],
            creationflags=0x08000000,
        ).decode("utf-8", errors="ignore")
        return [line.strip() for line in out.splitlines() if line.strip() and os.path.exists(line.strip())]
    except Exception:
        return []


def try_stream_natively(url, filename, open_with=False):
    if kivy_platform == "android":
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            mime = mimetypes.guess_type(filename)[0] or "*/*"
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(Uri.parse(url), mime)
            if open_with:
                chooser = Intent.createChooser(intent, "Deschide cu...")
                PythonActivity.mActivity.startActivity(chooser)
            else:
                PythonActivity.mActivity.startActivity(intent)
            return True
        except Exception:
            return False

    if open_with:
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
        return Window.width < dp(720)

    def build(self):
        self.title = APP_TITLE
        icon_file = resource_path("icon.png")
        if os.path.isfile(icon_file):
            self.icon = icon_file
        self.icon_path = icon_file if os.path.isfile(icon_file) else None

        self.os_name = detect_os_name()
        request_android_permissions()

        data_dir = os.path.join(self.user_data_dir, "TransferLocalLAN_v3")
        self.cfg = ConfigManager(data_dir, os_name=self.os_name)
        apply_palette(getattr(self.cfg, "theme", "light"))

        self.server_thread = None
        self.discovery = NetworkDiscovery(
            device_id=self.cfg.device_id,
            get_name_fn=lambda: self.cfg.device_name,
            os_name=self.os_name,
            api_port=API_PORT,
            on_peer_found=self._on_peer_found,
        )

        self.selected_device_id = None
        self.selected_device = None
        self.is_local_selected = False
        self.local_path = None
        self.remote_client = None
        self.remote_folder = None  # None = lista dosare, altfel (item_id, sub, root_name, perms)
        self.selected_entry = None  # dict al elementului selectat in Explorer
        self.current_entries = []
        self.clipboard = None  # {"mode": "copy"|"move", "dev_id": ..., "item_id": ..., "sub": ..., "name": ...}
        self._last_tap = (None, 0.0)

        self.right_mode = "device"  # device | share | perms
        self.mobile_panel = "devices"  # devices | right
        self.compact = self._is_compact()

        self.root_box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))

        # 1. BARA DE SUS (stil Windows header cu iconita + info + actiuni)
        self.top_bar = RoundedBox(bg_color=C_PANEL, border_color=C_BORDER, radius=8, size_hint_y=None)
        self.brand_row = BoxLayout(spacing=dp(8))
        if self.icon_path:
            self.top_icon = Image(source=self.icon_path, size_hint=(None, None), size=(dp(36), dp(36)), allow_stretch=True, keep_ratio=True, mipmap=True)
            icon_wrap = BoxLayout(size_hint_x=None, width=dp(38), padding=(0, dp(2)))
            icon_wrap.add_widget(self.top_icon)
            self.brand_row.add_widget(icon_wrap)

        self.my_lbl = Label(
            text=self._my_header_text(),
            markup=True, halign="left", valign="middle", color=C_TEXT,
            shorten=True, shorten_from="right",
        )
        self.my_lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.brand_row.add_widget(self.my_lbl)

        self.btn_row = BoxLayout(spacing=dp(5))
        self.btn_scan = FlatButton(text="Scanează", bg_color=C_OK, bold=True)
        self.btn_scan.bind(on_release=self._do_scan)

        self.btn_share = FlatButton(text="Share-ul meu", bg_color=C_BTN, bold=True)
        self.btn_share.bind(on_release=lambda *_: self.set_right_mode("share"))

        self.btn_perms = FlatButton(text="Permisiuni", bg_color=C_BTN, bold=True)
        self.btn_perms.bind(on_release=lambda *_: self.set_right_mode("perms"))

        self.btn_name = FlatButton(text="Nume", bg_color=C_BTN)
        self.btn_name.bind(on_release=self.popup_rename)

        self.btn_theme = FlatButton(text="Mod Negru" if CURRENT_THEME == "light" else "Mod Alb", bg_color=C_BTN)
        self.btn_theme.bind(on_release=self.toggle_theme)

        self.btn_info = FlatButton(text="Info", bg_color=C_BTN)
        self.btn_info.bind(on_release=self.popup_info)

        self.btn_about = FlatButton(text="Despre", bg_color=C_BTN)
        self.btn_about.bind(on_release=self.popup_about)

        for b in (self.btn_scan, self.btn_share, self.btn_perms, self.btn_name, self.btn_theme, self.btn_info, self.btn_about):
            self.btn_row.add_widget(b)

        self.top_bar.add_widget(self.brand_row)
        self.top_bar.add_widget(self.btn_row)
        self.root_box.add_widget(self.top_bar)

        # 2. TAB-URI PENTRU TELEFON
        self.m_tabs = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.m_btn_dev = FlatButton(text="Rețea / Dispozitive", bg_color=C_PRIMARY, bold=True, font_size=dp(12.5))
        self.m_btn_dev.bind(on_release=lambda *_: self.switch_mobile_panel("devices"))
        self.m_btn_right = FlatButton(text="Explorer", bg_color=C_BTN, bold=True, font_size=dp(12.5))
        self.m_btn_right.bind(on_release=lambda *_: self.switch_mobile_panel("right"))
        self.m_tabs.add_widget(self.m_btn_dev)
        self.m_tabs.add_widget(self.m_btn_right)
        self.root_box.add_widget(self.m_tabs)

        # 3. ZONA CENTRALA
        self.body_box = BoxLayout(orientation="horizontal", spacing=dp(8))

        # Panou Stanga: Sidebar Rețea
        self.left_panel = RoundedBox(
            bg_color=C_PANEL_ALT, border_color=C_BORDER, radius=8,
            orientation="vertical", padding=dp(8), spacing=dp(6),
        )
        self.left_hdr = Label(
            text="[b]Rețea locală[/b]", markup=True,
            font_size=dp(13.5), color=C_TEXT, size_hint_y=None, height=dp(24),
            halign="left", valign="middle",
        )
        self.left_hdr.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.left_panel.add_widget(self.left_hdr)

        dev_scroll = ScrollView(scroll_type=['bars', 'content'], bar_width=dp(10 if IS_TOUCH else 6), bar_color=(0.35, 0.45, 0.60, 0.8), bar_inactive_color=(0.35, 0.45, 0.60, 0.35))
        self.dev_grid = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        self.dev_grid.bind(minimum_height=self.dev_grid.setter("height"))
        dev_scroll.add_widget(self.dev_grid)
        self.left_panel.add_widget(dev_scroll)

        # Panou Dreapta: Explorer / Share / Permisiuni
        self.right_panel = RoundedBox(
            bg_color=C_PANEL, border_color=C_BORDER, radius=8,
            orientation="vertical", padding=dp(8), spacing=dp(6),
        )
        self.root_box.add_widget(self.body_box)

        # 4. BARA DE STARE / TRANSFER (Jos)
        self.tx_box = RoundedBox(
            bg_color=C_PANEL, border_color=C_BORDER, radius=8,
            orientation="vertical", size_hint_y=None, height=dp(64),
            padding=(dp(10), dp(6)), spacing=dp(3),
        )
        tx_top = BoxLayout(size_hint_y=None, height=dp(18), spacing=dp(6))
        self.tx_title = Label(
            text="Gata — alege un dispozitiv din Rețea locală.",
            font_size=dp(11.5), color=C_MUTED, halign="left", valign="middle",
            shorten=True, shorten_from="right",
        )
        self.tx_title.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        tx_top.add_widget(self.tx_title)

        self.tx_pct = Label(
            text="", font_size=dp(12), bold=True, color=C_PRIMARY,
            size_hint_x=None, width=dp(60), halign="right", valign="middle",
        )
        self.tx_pct.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        tx_top.add_widget(self.tx_pct)
        self.tx_box.add_widget(tx_top)

        self.tx_bar = SmoothProgressBar(size_hint_y=None, height=dp(10))
        self.tx_box.add_widget(self.tx_bar)

        self.tx_details = Label(
            text=f"{AUTHOR_LINE}  •  {CONTACT_LINE}",
            font_size=dp(10.5), color=C_MUTED,
            size_hint_y=None, height=dp(16), halign="left", valign="middle",
            shorten=True, shorten_from="right",
        )
        self.tx_details.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        self.tx_box.add_widget(self.tx_details)
        self.root_box.add_widget(self.tx_box)

        self._apply_responsive_layout()
        Window.bind(size=self._on_window_resize)
        Window.bind(on_keyboard=self._on_keyboard)

        Clock.schedule_once(lambda *_: self._start_services(), 0.2)
        Clock.schedule_interval(lambda *_: self._periodic_refresh(), 3.0)
        return self.root_box

    def on_pause(self):
        acquire_keep_alive()
        return True

    def on_resume(self):
        acquire_keep_alive()
        Clock.schedule_once(lambda *_: self._periodic_refresh(), 0.3)

    def _on_keyboard(self, window, key, *args):
        if key == 27:  # Buton Back pe Android / Escape
            if self.right_mode == "device" and (self.remote_folder is not None or (self.is_local_selected and self.local_path is not None)):
                self._remote_back()
                return True
            if self.compact and self.mobile_panel == "right":
                self.switch_mobile_panel("devices")
                return True
            if self.right_mode in ("share", "perms"):
                self.set_right_mode("device")
                return True
            if kivy_platform == "android":
                return minimize_android_app()
            return True
        return False

    def _on_window_resize(self, *_):
        new_compact = self._is_compact()
        changed = (new_compact != self.compact)
        self.compact = new_compact
        self._apply_responsive_layout()
        if changed:
            self._render_devices()
            self._render_right()

    def toggle_theme(self, *_):
        nxt = "dark" if CURRENT_THEME == "light" else "light"
        apply_palette(nxt)
        if hasattr(self.cfg, "set_theme"):
            self.cfg.set_theme(nxt)
        else:
            self.cfg.theme = nxt
            try:
                self.cfg.save()
            except Exception:
                pass
        self._refresh_theme_widgets()

    def _refresh_theme_widgets(self):
        self.top_bar.set_bg(C_PANEL)
        self.top_bar.set_border(C_BORDER)
        self.left_panel.set_bg(C_PANEL_ALT)
        self.left_panel.set_border(C_BORDER)
        self.right_panel.set_bg(C_PANEL)
        self.right_panel.set_border(C_BORDER)
        self.tx_box.set_bg(C_PANEL)
        self.tx_box.set_border(C_BORDER)
        self.my_lbl.color = C_TEXT
        self.my_lbl.text = self._my_header_text()
        self.left_hdr.color = C_TEXT
        self.tx_title.color = C_MUTED
        self.tx_details.color = C_MUTED
        self.btn_scan.set_bg(C_OK)
        self.btn_share.set_bg(C_PRIMARY if self.right_mode == "share" else C_BTN)
        self.btn_perms.set_bg(C_PRIMARY if self.right_mode == "perms" else C_BTN)
        self.btn_name.set_bg(C_BTN)
        self.btn_theme.set_bg(C_BTN)
        self.btn_theme.text = ("Negru" if self.compact else "Mod Negru") if CURRENT_THEME == "light" else ("Alb" if self.compact else "Mod Alb")
        self.btn_info.set_bg(C_BTN)
        self.btn_about.set_bg(C_BTN)
        for b in (self.btn_scan, self.btn_share, self.btn_perms, self.btn_name, self.btn_theme, self.btn_info, self.btn_about, self.m_btn_dev, self.m_btn_right):
            if hasattr(b, "_bc") and b._bc:
                b._bc.rgba = C_BORDER
        self.m_btn_dev.set_bg(C_PRIMARY if self.mobile_panel == "devices" else C_BTN)
        self.m_btn_right.set_bg(C_PRIMARY if self.mobile_panel == "right" else C_BTN)
        self._render_devices()
        self._render_right()

    def _apply_responsive_layout(self):
        c = self.compact
        narrow_desktop = (not c) and (Window.width < dp(980))
        theme_txt_short = "Negru" if CURRENT_THEME == "light" else "Alb"
        theme_txt_long = "Mod Negru" if CURRENT_THEME == "light" else "Mod Alb"

        if c or narrow_desktop:
            self.top_bar.orientation = "vertical"
            btn_h = hsz(36) if c else dp(34)
            brand_h = hsz(36) if c else dp(36)
            self.top_bar.padding = (dp(8), dp(6))
            self.top_bar.spacing = dp(6)

            self.brand_row.size_hint = (1, None)
            self.brand_row.height = brand_h

            # Pe telefon/fereastra ingusta impartim butoanele curat pe 2 randuri
            if c:
                self.top_bar.remove_widget(self.btn_row)
                if not hasattr(self, "btn_grid_compact"):
                    self.btn_grid_compact = GridLayout(cols=4, spacing=dp(5), size_hint=(1, None))
                self.btn_grid_compact.clear_widgets()
                self.btn_grid_compact.height = btn_h * 2 + dp(5)
                for b in (self.btn_scan, self.btn_share, self.btn_perms, self.btn_name, self.btn_theme, self.btn_info, self.btn_about):
                    if b.parent is not None:
                        b.parent.remove_widget(b)
                    b.size_hint = (1, 1)
                    b.font_size = fsz(11.5)
                    self.btn_grid_compact.add_widget(b)
                self.btn_scan.text = "Scan"
                self.btn_share.text = "Share"
                self.btn_perms.text = "Acces"
                self.btn_name.text = "Nume"
                self.btn_theme.text = theme_txt_short
                self.btn_info.text = "Info"
                self.btn_about.text = "Despre"
                if self.btn_grid_compact.parent is None:
                    self.top_bar.add_widget(self.btn_grid_compact)
                self.top_bar.height = brand_h + self.btn_grid_compact.height + dp(18)
            else:
                if hasattr(self, "btn_grid_compact") and self.btn_grid_compact.parent is not None:
                    self.top_bar.remove_widget(self.btn_grid_compact)
                self.btn_row.clear_widgets()
                for b in (self.btn_scan, self.btn_share, self.btn_perms, self.btn_name, self.btn_theme, self.btn_info, self.btn_about):
                    if b.parent is not None:
                        b.parent.remove_widget(b)
                    b.size_hint = (1, 1)
                    self.btn_row.add_widget(b)
                if self.btn_row.parent is None:
                    self.top_bar.add_widget(self.btn_row)
                self.btn_row.size_hint = (1, None)
                self.btn_row.height = btn_h
                specs = [
                    (self.btn_scan, "Scanează", 1.0),
                    (self.btn_share, "Share-ul meu", 1.15),
                    (self.btn_perms, "Permisiuni", 1.05),
                    (self.btn_name, "Nume", 0.78),
                    (self.btn_theme, theme_txt_long, 1.02),
                    (self.btn_info, "Info", 0.65),
                    (self.btn_about, "Despre", 0.82),
                ]
                for btn, txt, w in specs:
                    btn.text = txt
                    btn.size_hint_x = w
                    btn.font_size = dp(12)
                self.top_bar.height = brand_h + btn_h + dp(18)
        else:
            if hasattr(self, "btn_grid_compact") and self.btn_grid_compact.parent is not None:
                self.top_bar.remove_widget(self.btn_grid_compact)
            self.btn_row.clear_widgets()
            for b in (self.btn_scan, self.btn_share, self.btn_perms, self.btn_name, self.btn_theme, self.btn_info, self.btn_about):
                if b.parent is not None:
                    b.parent.remove_widget(b)
                b.size_hint = (None, 1)
                self.btn_row.add_widget(b)
            if self.btn_row.parent is None:
                self.top_bar.add_widget(self.btn_row)

            self.top_bar.orientation = "horizontal"
            self.top_bar.height = dp(56)
            self.top_bar.padding = (dp(12), dp(8))
            self.top_bar.spacing = dp(10)

            self.brand_row.size_hint = (1, 1)
            self.btn_row.size_hint = (None, 1)
            self.btn_row.width = dp(615)
            specs = [
                (self.btn_scan, "Scanează", 88),
                (self.btn_share, "Share-ul meu", 106),
                (self.btn_perms, "Permisiuni", 90),
                (self.btn_name, "Nume", 66),
                (self.btn_theme, theme_txt_long, 90),
                (self.btn_info, "Info", 58),
                (self.btn_about, "Despre", 72),
            ]
            for btn, txt, w in specs:
                btn.text = txt
                btn.size_hint_x = None
                btn.width = dp(w)
                btn.font_size = dp(12.5)

        if c:
            self.m_tabs.height = hsz(38)
            self.m_btn_dev.font_size = fsz(12.5)
            self.m_btn_right.font_size = fsz(12.5)
            if self.m_tabs.parent is None:
                self.root_box.add_widget(self.m_tabs, index=2)
            self._update_mobile_tab_label()
            self.left_panel.size_hint = (1, 1)
            self.right_panel.size_hint = (1, 1)
        else:
            if self.m_tabs.parent is not None:
                self.root_box.remove_widget(self.m_tabs)
            self.left_panel.size_hint = (0.28, 1)
            self.right_panel.size_hint = (0.72, 1)
        self._sync_body_widgets()

    def _sync_body_widgets(self):
        self.body_box.clear_widgets()
        if self.compact:
            self.body_box.add_widget(self.left_panel if self.mobile_panel == "devices" else self.right_panel)
        else:
            self.body_box.add_widget(self.left_panel)
            self.body_box.add_widget(self.right_panel)

    def _update_mobile_tab_label(self):
        if self.right_mode == "share":
            self.m_btn_right.text = "Share-ul meu"
        elif self.right_mode == "perms":
            self.m_btn_right.text = "Permisiuni"
        else:
            self.m_btn_right.text = "Explorer"

    def switch_mobile_panel(self, panel):
        self.mobile_panel = panel
        self.m_btn_dev.set_bg(C_PRIMARY if panel == "devices" else C_BTN)
        self.m_btn_right.set_bg(C_PRIMARY if panel == "right" else C_BTN)
        if self.compact:
            self._sync_body_widgets()

    def _my_header_text(self):
        return (
            f"[b][size=14sp]{self.cfg.device_name}[/size][/b]\n"
            f"[size=11sp][color={HEX_ACCENT}]{self.os_name}  •  {get_local_ip()}:{API_PORT}[/color][/size]"
        )

    def _start_services(self):
        try:
            api = create_api_app(self.cfg)
            self.server_thread = ServerThread(api, port=API_PORT)
            self.server_thread.start()
            self.discovery.start()
            self.discovery.send_scan()
            acquire_keep_alive()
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

    # ---------------- BARA DE TRANSFER ----------------
    def set_idle_status(self, msg):
        def _upd(*_):
            self.tx_title.text = str(msg)
            self.tx_title.color = C_MUTED
            self.tx_pct.text = ""
            self.tx_details.text = f"{AUTHOR_LINE}  •  {CONTACT_LINE}"
            self.tx_bar.set_value(0.0, C_PRIMARY)
        Clock.schedule_once(_upd)

    def update_transfer(self, label, done, total, speed_bps, color=C_PRIMARY):
        def _upd(*_):
            self.tx_title.text = label
            self.tx_title.color = C_TEXT
            if total and total > 0:
                ratio = min(1.0, done / total)
                rem = max(0, total - done)
                self.tx_pct.text = f"{ratio * 100.0:.1f}%"
                self.tx_pct.color = color
                self.tx_bar.set_value(ratio, color)
                eta = ""
                if speed_bps > 0 and rem > 0:
                    sec = int(rem / speed_bps)
                    eta = f" • ~{sec // 60}m {sec % 60}s" if sec >= 60 else f" • ~{sec}s"
                self.tx_details.text = f"{format_size(done)} / {format_size(total)} • {format_size(speed_bps)}/s{eta}"
            else:
                self.tx_pct.text = "..."
                self.tx_bar.set_value(0.25, color)
                self.tx_details.text = f"Transferat: {format_size(done)} • {format_size(speed_bps)}/s"
        Clock.schedule_once(_upd)

    # ---------------- SIDEBAR: DISPOZITIVE ----------------
    def _get_all_devices_sorted(self):
        online_map = self.discovery.get_online_map()
        known = {d["id"]: d for d in self.cfg.list_devices()}
        by_endpoint = {}
        for pid, p in online_map.items():
            if pid == self.cfg.device_id:
                continue
            info = dict(known.get(pid, {}))
            info.update(p)
            info["id"] = pid
            info["online"] = True
            ep = (info.get("ip", ""), int(info.get("port") or API_PORT))
            prev = by_endpoint.get(ep)
            if prev is None or info.get("last_seen", 0) >= prev.get("last_seen", 0):
                by_endpoint[ep] = info
        merged = list(by_endpoint.values())
        merged.sort(key=lambda x: x.get("name", "").lower())
        return merged

    def _render_devices(self):
        self.dev_grid.clear_widgets()

        # 1. Intotdeauna afisam ACEST DISPOZITIV primul in lista
        local_dev = {
            "id": LOCAL_DEV_ID,
            "name": f"{self.cfg.device_name} (Acest dispozitiv)",
            "os": self.os_name,
            "ip": "Local",
            "online": True,
        }
        is_local_sel = (self.selected_device_id == LOCAL_DEV_ID and self.right_mode == "device")
        l_row = ClickableRow(
            bg_color=C_ROW_SEL if is_local_sel else C_PANEL,
            border_color=C_PRIMARY if is_local_sel else C_BORDER,
            radius=6, size_hint_y=None, height=dp(54),
            padding=(dp(8), dp(4)), spacing=dp(6),
        )
        l_row.bind(on_release=lambda _, dev=local_dev: self.select_device(dev))
        l_lbl = Label(
            text=f"[color=#0067C0]■[/color] [b]{self.cfg.device_name}[/b]\n"
                 f"[size=10.5sp][color=#0067C0]Acest dispozitiv • {self.os_name}[/color][/size]",
            markup=True, halign="left", valign="middle", color=C_TEXT,
            shorten=True, shorten_from="right",
        )
        l_lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        l_row.add_widget(l_lbl)
        self.dev_grid.add_widget(l_row)

        # 2. Celelalte dispozitive din retea
        devices = self._get_all_devices_sorted()
        if not devices:
            empty = Label(
                text="Niciun alt dispozitiv găsit.\nDeschide aplicația și pe celălalt aparat din Wi-Fi.",
                color=C_MUTED, font_size=dp(11.5), halign="center", valign="middle",
                size_hint_y=None, height=dp(68),
            )
            empty.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(12), None)))
            self.dev_grid.add_widget(empty)
            return

        for d in devices:
            is_sel = (d["id"] == self.selected_device_id and self.right_mode == "device")
            row = ClickableRow(
                bg_color=C_ROW_SEL if is_sel else C_PANEL,
                border_color=C_PRIMARY if is_sel else C_BORDER,
                radius=6, size_hint_y=None, height=hsz(52),
                padding=(dp(8), dp(4)), spacing=dp(6),
            )
            row.bind(on_release=lambda _, dev=d: self.select_device(dev))
            dot_col = "#178F4D" if d["online"] else "#94A3B8"
            status_txt = "Online" if d["online"] else "Offline"
            lbl = Label(
                text=f"[color={dot_col}]●[/color] [b]{d['name']}[/b]\n"
                     f"[size=10.5sp][color={HEX_MUTED}]{d.get('os','')} • {d.get('ip','')} • {status_txt}[/color][/size]",
                markup=True, halign="left", valign="middle", color=C_TEXT,
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(lbl)
            self.dev_grid.add_widget(row)

    def select_device(self, dev):
        self.selected_device_id = dev["id"]
        self.selected_device = dev
        self.remote_folder = None
        self.selected_entry = None
        self.right_mode = "device"
        self.is_local_selected = (dev["id"] == LOCAL_DEV_ID)
        self.local_path = None
        self._update_top_btns()
        self._update_mobile_tab_label()
        self._render_devices()
        if self.compact:
            self.switch_mobile_panel("right")
        if self.is_local_selected:
            self.remote_client = None
            self._load_remote_view()
            return
        if not dev.get("online"):
            self._render_right_offline(dev)
            return
        self.remote_client = PeerClient(
            dev["ip"], dev.get("port", API_PORT),
            self.cfg.device_id, self.cfg.device_name, self.os_name, API_PORT
        )
        self._load_remote_view()

    def _update_top_btns(self):
        self.btn_share.set_bg(C_PRIMARY if self.right_mode == "share" else C_BTN)
        self.btn_perms.set_bg(C_PRIMARY if self.right_mode == "perms" else C_BTN)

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
        elif self.selected_device_id and self.selected_device:
            self._load_remote_view()
        else:
            box = BoxLayout(orientation="vertical", padding=dp(24), spacing=dp(12))
            box.add_widget(Widget())
            if self.icon_path:
                img = Image(source=self.icon_path, size_hint=(None, None), size=(dp(96), dp(96)), pos_hint={"center_x": 0.5}, allow_stretch=True, keep_ratio=True, mipmap=True)
                box.add_widget(img)
            welcome = Label(
                text=f"[b][size=18sp]{APP_TITLE}[/size][/b]\n\n"
                     f"[color={HEX_MUTED}]• Alege un dispozitiv din stânga pentru a-i explora dosarele.\n"
                     f"• Apasă [b]Share-ul meu[/b] ca să alegi dosarele partajate.\n"
                     f"• Apasă [b]Permisiuni[/b] ca să controlezi accesul pe fiecare dosar.\n\n"
                     f"[size=11sp]{AUTHOR_LINE}\n{CONTACT_LINE}[/size][/color]",
                markup=True, halign="center", valign="middle", color=C_TEXT, size_hint_y=None, height=dp(170),
            )
            welcome.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(16), None)))
            box.add_widget(welcome)
            box.add_widget(Widget())
            self.right_panel.add_widget(box)

    def _render_right_offline(self, dev):
        self.right_panel.clear_widgets()
        lbl = Label(
            text=f"[b]{dev['name']}[/b] este momentan offline.\n\n"
                 f"[color={HEX_MUTED}]Poți să-i configurezi permisiunile oricând din [b]Permisiuni[/b].[/color]",
            markup=True, halign="center", valign="middle", color=C_TEXT,
        )
        lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(20), None)))
        self.right_panel.add_widget(lbl)

    # ---------------- EXPLORER STIL WINDOWS ----------------
    def _unique_local_path(self, folder, filename):
        safe = clean_filename(filename)
        base, ext = os.path.splitext(safe)
        candidate = safe
        n = 1
        while os.path.exists(os.path.join(folder, candidate)):
            candidate = f"{base}_{n}{ext}"
            n += 1
        return os.path.join(folder, candidate)

    def _load_remote_view(self):
        dev = self.selected_device
        self.right_panel.clear_widgets()
        self.selected_entry = None

        # Bara de navigare + adresa
        nav = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(5))
        btn_back = FlatButton(text="<- Înapoi", bg_color=C_BTN, size_hint_x=None, width=dp(78), font_size=dp(12))
        at_root = (self.local_path is None) if self.is_local_selected else (self.remote_folder is None)
        btn_back.disabled = (at_root and not self.compact)
        btn_back.bind(on_release=self._remote_back)
        nav.add_widget(btn_back)

        btn_ref = FlatButton(text="Reîncarcă", bg_color=C_BTN, size_hint_x=None, width=dp(80), font_size=dp(12))
        btn_ref.bind(on_release=lambda *_: self._load_remote_view())
        nav.add_widget(btn_ref)

        addr_box = RoundedBox(bg_color=C_PANEL_ALT, border_color=C_BORDER, radius=6, padding=(dp(10), 0))
        root_label = f"Acest dispozitiv  >  {self.cfg.device_name}" if self.is_local_selected else f"Rețea  >  {dev['name']}"
        self.addr_lbl = Label(
            text=root_label,
            font_size=dp(12), color=C_TEXT, halign="left", valign="middle",
            shorten=True, shorten_from="left",
        )
        self.addr_lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        addr_box.add_widget(self.addr_lbl)
        nav.add_widget(addr_box)
        self.right_panel.add_widget(nav)

        # Bara de unelte (trece automat pe randul urmator ca sa se vada TOATE comenzile)
        self.toolbar = StackLayout(
            orientation="lr-tb", spacing=dp(5), padding=(0, dp(2)), size_hint_y=None
        )
        self.toolbar.bind(minimum_height=self.toolbar.setter("height"))
        self.right_panel.add_widget(self.toolbar)
        self._build_toolbar()

        # Antet coloane
        col_hdr = RoundedBox(bg_color=C_PANEL_ALT, border_color=C_BORDER, radius=4, size_hint_y=None, height=dp(26), padding=(dp(10), 0))
        c1 = Label(text="[b]Nume[/b]", markup=True, font_size=dp(11.5), color=C_MUTED, halign="left", valign="middle")
        c1.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        c2 = Label(text="[b]Dimensiune / Tip[/b]", markup=True, font_size=dp(11.5), color=C_MUTED, size_hint_x=None, width=dp(130), halign="right", valign="middle")
        c2.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        col_hdr.add_widget(c1)
        col_hdr.add_widget(c2)
        self.right_panel.add_widget(col_hdr)

        scroll = ScrollView(scroll_type=['bars', 'content'], bar_width=dp(10 if IS_TOUCH else 6), bar_color=(0.35, 0.45, 0.60, 0.8), bar_inactive_color=(0.35, 0.45, 0.60, 0.35))
        self.remote_grid = GridLayout(cols=1, spacing=dp(3), size_hint_y=None)
        self.remote_grid.bind(minimum_height=self.remote_grid.setter("height"))
        scroll.add_widget(self.remote_grid)
        self.right_panel.add_widget(scroll)

        if self.is_local_selected:
            if self.local_path is None:
                self._render_local_roots()
            else:
                self._render_local_entries(self.local_path)
            return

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

    def _build_toolbar(self):
        self.toolbar.clear_widgets()
        if self.is_local_selected:
            in_folder = self.local_path is not None
            can_write = in_folder
            can_read = True
            can_transfer = False
        else:
            in_folder = self.remote_folder is not None
            perms = self.remote_folder[3] if in_folder else {}
            can_write = bool(perms.get("write"))
            can_read = bool(perms.get("read"))
            can_transfer = bool(perms.get("transfer"))

        has_sel = self.selected_entry is not None
        sel_is_file = has_sel and not self.selected_entry.get("is_dir")

        tb_h = hsz(34)
        tb_fs = fsz(11.5)
        w_pad = 16 if IS_TOUCH else 0
        def add_tb(text, cb, width=88, enabled=True, bg=None):
            if bg is None:
                bg = C_BTN
            b = FlatButton(
                text=text, bg_color=bg, size_hint=(None, None),
                size=(dp(width + w_pad), tb_h), font_size=tb_fs, bold=(bg != C_BTN),
            )
            b.disabled = not enabled
            b.bind(on_release=lambda *_: cb())
            self.toolbar.add_widget(b)

        add_tb("+ Dosar nou", self.popup_mkdir, 94, in_folder and can_write, C_PRIMARY)
        if not self.is_local_selected:
            add_tb("↑ Fișiere", lambda: self._open_file_chooser(False, self._do_upload), 82, in_folder and can_write, C_OK)
            add_tb("↑ Dosar", lambda: self._open_file_chooser(True, self._do_upload_folders), 76, in_folder and can_write, C_OK)
        add_tb("Deschide", self._act_open_selected, 80, has_sel and can_read)
        add_tb("Deschide cu...", self._act_open_with_selected, 106, sel_is_file and can_read)
        if not self.is_local_selected:
            add_tb("Descarcă", self._act_download_selected, 82, has_sel and can_transfer)
        add_tb("Copiază", lambda: self._act_clipboard("copy"), 74, in_folder and has_sel and can_read)
        add_tb("Mută", lambda: self._act_clipboard("move"), 62, in_folder and has_sel and can_write)

        paste_lbl = "Lipește"
        if self.clipboard:
            paste_lbl = "Lipește (1)"
        add_tb(paste_lbl, self._act_paste, 88, in_folder and can_write and self.clipboard is not None, C_WARN if self.clipboard else C_BTN)
        add_tb("Redenumește", self.popup_rename_entry, 98, in_folder and has_sel and can_write)
        add_tb("Șterge", self.popup_delete_entry, 70, in_folder and has_sel and can_write, C_DANGER if (in_folder and has_sel and can_write) else C_BTN)

    def _render_local_roots(self):
        self.remote_grid.clear_widgets()
        self.addr_lbl.text = f"Acest dispozitiv  >  {self.cfg.device_name}"
        self._build_toolbar()
        roots = list_storage_roots()
        for title, rpath in roots:
            row = ClickableRow(
                bg_color=C_ROW, border_color=C_BORDER, radius=6,
                size_hint_y=None, height=dp(50),
                padding=(dp(10), dp(4)), spacing=dp(8),
            )
            lbl = Label(
                text=f"[color={HEX_ACCENT}][b][UNITATE][/b][/color]  [b]{title}[/b]\n"
                     f"[size=10.5sp][color={HEX_MUTED}]{rpath}[/color][/size]",
                markup=True, halign="left", valign="middle", color=C_TEXT,
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(lbl)
            row.bind(on_release=lambda _, p=rpath: self._enter_local_folder(p))
            self.remote_grid.add_widget(row)

    def _enter_local_folder(self, path):
        self.local_path = path
        self._load_remote_view()

    def _render_local_entries(self, path):
        self.remote_grid.clear_widgets()
        self.addr_lbl.text = path
        self._build_toolbar()
        try:
            names = os.listdir(path)
        except Exception as e:
            self._show_remote_error(f"Nu se poate citi dosarul: {e}")
            return

        entries = []
        for name in names:
            full = os.path.join(path, name)
            try:
                is_dir = os.path.isdir(full)
                if is_dir:
                    entries.append({"name": name, "rel": full, "is_dir": True, "size": "Dosar", "bytes": 0})
                elif os.path.isfile(full):
                    sz = os.path.getsize(full)
                    entries.append({"name": name, "rel": full, "is_dir": False, "size": format_size(sz), "bytes": sz})
            except Exception:
                continue
        entries.sort(key=lambda e: (not e["is_dir"], e["name"].lower()))
        self.current_entries = entries

        if not entries:
            self.remote_grid.add_widget(Label(text="Acest dosar este gol.", color=C_MUTED, size_hint_y=None, height=dp(56)))
            return

        self._row_widgets = {}
        for e in entries:
            is_sel = self.selected_entry is not None and self.selected_entry["rel"] == e["rel"]
            row = ClickableRow(
                bg_color=C_ROW_SEL if is_sel else C_ROW,
                border_color=C_PRIMARY if is_sel else C_BORDER,
                radius=5, size_hint_y=None, height=hsz(44),
                padding=(dp(10), dp(2)), spacing=dp(8),
            )
            tag = f"[color={HEX_DIR}][b][DOSAR][/b][/color]" if e["is_dir"] else f"[color={HEX_FILE}][FIȘIER][/color]"
            lbl = Label(
                text=f"{tag}  {e['name']}",
                markup=True, font_size=fsz(12.5), halign="left", valign="middle", color=C_TEXT,
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(lbl)

            sz = Label(text=e["size"], font_size=fsz(11.5), color=C_MUTED, size_hint_x=None, width=dp(106), halign="right", valign="middle")
            sz.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(sz)

            row.bind(on_release=lambda _, ent=e: self._on_entry_tap(ent))
            self._row_widgets[e["rel"]] = row
            self.remote_grid.add_widget(row)

    def _show_remote_error(self, msg):
        self.remote_grid.clear_widgets()
        lbl = Label(text=msg, color=C_DANGER, halign="center", valign="middle", size_hint_y=None, height=dp(70))
        lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(16), None)))
        self.remote_grid.add_widget(lbl)

    def _perm_badges_text(self, perms):
        parts = []
        if perms.get("read"):
            parts.append("[color=#178F4D]Citire[/color]")
        if perms.get("transfer"):
            parts.append("[color=#0067C0]Transfer[/color]")
        if perms.get("write"):
            parts.append("[color=#C7730A]Scriere[/color]")
        return " • ".join(parts) if parts else "[color=#C42B2B]Blocat[/color]"

    def _render_remote_folders(self, items):
        self.remote_grid.clear_widgets()
        self.addr_lbl.text = f"Rețea  >  {self.selected_device['name']}"
        self._build_toolbar()
        if not items:
            self.remote_grid.add_widget(Label(text="Acest dispozitiv nu are dosare partajate.", color=C_MUTED, size_hint_y=None, height=dp(60)))
            return

        for it in items:
            perms = it["perms"]
            has_acc = it["has_access"]
            row = ClickableRow(
                bg_color=C_ROW if has_acc else C_ROW_LOCK,
                border_color=C_BORDER, radius=6,
                size_hint_y=None, height=dp(50),
                padding=(dp(10), dp(4)), spacing=dp(8),
            )
            tag = f"[color={HEX_DIR}][b][DOSAR][/b][/color]" if it["is_dir"] else f"[color={HEX_FILE}][b][FIȘIER][/b][/color]"
            lbl = Label(
                text=f"{tag}  [b]{it['name']}[/b]\n[size=10.5sp]{self._perm_badges_text(perms)}[/size]",
                markup=True, halign="left", valign="middle", color=C_TEXT if has_acc else C_MUTED,
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(lbl)

            sz = Label(text=it["size"], font_size=dp(11), color=C_MUTED, size_hint_x=None, width=dp(110), halign="right", valign="middle")
            sz.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(sz)

            if it["is_dir"] and perms.get("read"):
                row.bind(on_release=lambda _, i=it: self._enter_folder(i["id"], "", i["name"], i["perms"]))
            elif it["is_dir"] and perms.get("write"):
                row.bind(on_release=lambda _, i=it: self._upload_to_root(i["id"], i["name"]))
            elif not it["is_dir"] and perms.get("read"):
                row.bind(on_release=lambda _, i=it: self._do_run(i["id"], "", i["name"]))

            self.remote_grid.add_widget(row)

    def _enter_folder(self, iid, sub, root_name, perms):
        self.remote_folder = (iid, sub, root_name, perms)
        self._load_remote_view()

    def _remote_back(self, *_):
        if self.is_local_selected:
            if self.local_path is None:
                if self.compact:
                    self.switch_mobile_panel("devices")
                return
            parent = os.path.dirname(self.local_path.rstrip(os.sep + "/"))
            if sys.platform.startswith("win") and len(parent) == 2 and parent[1] == ":":
                parent = parent + os.sep
            if not parent or os.path.abspath(parent) == os.path.abspath(self.local_path):
                self.local_path = None
            else:
                self.local_path = parent
            self._load_remote_view()
            return

        if self.remote_folder is None:
            if self.compact:
                self.switch_mobile_panel("devices")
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
        self.current_entries = data["entries"]
        path_txt = f"Rețea  >  {self.selected_device['name']}  >  {rn}"
        if sub:
            path_txt += "  >  " + sub.replace("/", "  >  ")
        self.addr_lbl.text = path_txt
        self._build_toolbar()

        if not perms.get("write"):
            self.set_idle_status("Doar citire — bifează 'Scriere' în Permisiuni pe celălalt dispozitiv pentru a lipi/șterge/muta.")

        if not self.current_entries:
            self.remote_grid.add_widget(Label(text="Acest dosar este gol.", color=C_MUTED, size_hint_y=None, height=dp(56)))
            return

        self._row_widgets = {}
        for e in self.current_entries:
            is_sel = self.selected_entry is not None and self.selected_entry["rel"] == e["rel"]
            row = ClickableRow(
                bg_color=C_ROW_SEL if is_sel else C_ROW,
                border_color=C_PRIMARY if is_sel else C_BORDER,
                radius=5, size_hint_y=None, height=hsz(44),
                padding=(dp(10), dp(2)), spacing=dp(8),
            )
            tag = f"[color={HEX_DIR}][b][DOSAR][/b][/color]" if e["is_dir"] else f"[color={HEX_FILE}][FIȘIER][/color]"
            lbl = Label(
                text=f"{tag}  {e['name']}",
                markup=True, font_size=fsz(12.5), halign="left", valign="middle", color=C_TEXT,
                shorten=True, shorten_from="right",
            )
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(lbl)

            sz = Label(text=e["size"], font_size=fsz(11.5), color=C_MUTED, size_hint_x=None, width=dp(106), halign="right", valign="middle")
            sz.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            row.add_widget(sz)

            row.bind(on_release=lambda _, ent=e: self._on_entry_tap(ent))
            self._row_widgets[e["rel"]] = row
            self.remote_grid.add_widget(row)

    def _on_entry_tap(self, ent):
        now = time.time()
        last_rel, last_t = self._last_tap
        self._last_tap = (ent["rel"], now)

        self.selected_entry = ent
        for rel, rw in getattr(self, "_row_widgets", {}).items():
            rw.set_bg(C_ROW_SEL if rel == ent["rel"] else C_ROW)
        self._build_toolbar()

        if last_rel == ent["rel"] and (now - last_t) < 0.45:
            self._act_open_selected()

    # ---------------- ACTIUNI TOOLBAR ----------------
    def _act_open_selected(self):
        if not self.selected_entry:
            return
        e = self.selected_entry
        if self.is_local_selected:
            if e["is_dir"]:
                self._enter_local_folder(e["rel"])
            else:
                open_local_file_natively(e["rel"], open_with=False)
            return
        if not self.remote_folder:
            return
        iid, _sub, rn, perms = self.remote_folder
        if e["is_dir"]:
            self._enter_folder(iid, e["rel"], rn, perms)
        else:
            self._do_run(iid, e["rel"], e["name"], open_with=False)

    def _act_open_with_selected(self):
        if not self.selected_entry or self.selected_entry["is_dir"]:
            return
        e = self.selected_entry
        if self.is_local_selected:
            open_local_file_natively(e["rel"], open_with=True)
            return
        if not self.remote_folder:
            return
        iid = self.remote_folder[0]
        self._do_run(iid, e["rel"], e["name"], open_with=True)

    def _act_download_selected(self):
        if self.is_local_selected or not self.selected_entry or not self.remote_folder:
            return
        iid = self.remote_folder[0]
        e = self.selected_entry
        fn = f"{e['name']}.zip" if e["is_dir"] else e["name"]
        self._do_download(iid, e["rel"], fn)

    def _act_clipboard(self, mode):
        if not self.selected_entry:
            return
        e = self.selected_entry
        if self.is_local_selected:
            if not self.local_path:
                return
            self.clipboard = {
                "mode": mode,
                "is_local": True,
                "dev_id": LOCAL_DEV_ID,
                "local_path": e["rel"],
                "name": e["name"],
                "is_dir": e["is_dir"],
            }
        else:
            if not self.remote_folder:
                return
            self.clipboard = {
                "mode": mode,
                "is_local": False,
                "dev_id": self.selected_device_id,
                "dev_ip": self.selected_device["ip"],
                "dev_port": self.selected_device.get("port", API_PORT),
                "item_id": self.remote_folder[0],
                "sub": e["rel"],
                "name": e["name"],
                "is_dir": e["is_dir"],
            }
        verb = "copiat" if mode == "copy" else "pregătit pentru mutare"
        self.set_idle_status(f"Element {verb}: {e['name']} — mergi la destinație și apasă Lipește.")
        self._build_toolbar()

    def _upload_local_path_to_remote(self, client, local_path, dst_id, dst_sub):
        if os.path.isfile(local_path):
            fn = os.path.basename(local_path)
            client.upload_file(
                local_path, dst_id, sub=dst_sub,
                on_progress=lambda d, t, s, f=fn: self.update_transfer(f"Trimitere: {f}", d, t, s, C_OK),
            )
            return
        folder_name = clean_filename(os.path.basename(local_path.rstrip(os.sep + "/")))
        target_root_sub = f"{dst_sub}/{folder_name}".strip("/")
        try:
            client.create_folder(dst_id, dst_sub, folder_name)
        except Exception:
            pass
        for cur_dir, subdirs, files in os.walk(local_path):
            rel = os.path.relpath(cur_dir, local_path).replace("\\", "/")
            cur_sub = target_root_sub if rel == "." else f"{target_root_sub}/{rel}".strip("/")
            for sd in subdirs:
                try:
                    client.create_folder(dst_id, cur_sub, sd)
                except Exception:
                    pass
            for fn in files:
                fp = os.path.join(cur_dir, fn)
                client.upload_file(
                    fp, dst_id, sub=cur_sub,
                    on_progress=lambda d, t, s, f=fn: self.update_transfer(f"Trimitere: {f}", d, t, s, C_OK),
                )

    def _download_remote_to_local(self, client, item_id, sub, name, is_dir, dest_dir):
        if not is_dir:
            dest_file = self._unique_local_path(dest_dir, name)
            client.download_file(
                item_id, dest_file, sub=sub, endpoint="stream",
                on_progress=lambda d, t, s, f=name: self.update_transfer(f"Copiere: {f}", d, t, s, C_PRIMARY),
            )
            return
        target_dir = self._unique_local_path(dest_dir, name)
        os.makedirs(target_dir, exist_ok=True)
        stack = [(sub, target_dir)]
        while stack:
            cur_sub, cur_local = stack.pop()
            data = client.browse(item_id, cur_sub)
            for ent in data.get("entries", []):
                if ent["is_dir"]:
                    new_local = os.path.join(cur_local, clean_filename(ent["name"]))
                    os.makedirs(new_local, exist_ok=True)
                    stack.append((ent["rel"], new_local))
                else:
                    dest_file = os.path.join(cur_local, clean_filename(ent["name"]))
                    client.download_file(
                        item_id, dest_file, sub=ent["rel"], endpoint="stream",
                        on_progress=lambda d, t, s, f=ent["name"]: self.update_transfer(f"Copiere: {f}", d, t, s, C_PRIMARY),
                    )

    def _act_paste(self):
        if not self.clipboard:
            return
        cb = dict(self.clipboard)
        is_move = (cb["mode"] == "move")

        if self.is_local_selected:
            if not self.local_path:
                return
            dst_local = self.local_path
            dst_remote = None
        else:
            if not self.remote_folder:
                return
            dst_local = None
            dst_remote = (self.remote_client, self.remote_folder[0], self.remote_folder[1], self.selected_device_id)

        def worker():
            try:
                # 1. Local -> Local
                if cb["is_local"] and dst_local is not None:
                    src_p = cb["local_path"]
                    dest_p = self._unique_local_path(dst_local, cb["name"])
                    if is_move:
                        shutil.move(src_p, dest_p)
                    elif os.path.isdir(src_p):
                        shutil.copytree(src_p, dest_p)
                    else:
                        shutil.copy2(src_p, dest_p)

                # 2. Local -> Remote
                elif cb["is_local"] and dst_remote is not None:
                    dst_client, dst_id, dst_sub, _ = dst_remote
                    src_p = cb["local_path"]
                    self._upload_local_path_to_remote(dst_client, src_p, dst_id, dst_sub)
                    if is_move:
                        if os.path.isdir(src_p):
                            shutil.rmtree(src_p)
                        else:
                            os.remove(src_p)

                # 3. Remote -> Local
                elif (not cb["is_local"]) and dst_local is not None:
                    src_client = PeerClient(
                        cb["dev_ip"], cb["dev_port"],
                        self.cfg.device_id, self.cfg.device_name, self.os_name, API_PORT,
                    )
                    self._download_remote_to_local(
                        src_client, cb["item_id"], cb["sub"], cb["name"], cb["is_dir"], dst_local
                    )
                    if is_move:
                        src_client.delete_file(cb["item_id"], cb["sub"])

                # 4. Remote -> Remote (acelasi dispozitiv)
                elif (not cb["is_local"]) and dst_remote is not None and cb["dev_id"] == dst_remote[3]:
                    dst_client, dst_id, dst_sub, _ = dst_remote
                    if is_move:
                        dst_client.move_item(cb["item_id"], cb["sub"], dst_id, dst_sub)
                    else:
                        dst_client.copy_item(cb["item_id"], cb["sub"], dst_id, dst_sub)

                # 5. Remote A -> Remote B (prin cache temporar)
                else:
                    dst_client, dst_id, dst_sub, _ = dst_remote
                    src_client = PeerClient(
                        cb["dev_ip"], cb["dev_port"],
                        self.cfg.device_id, self.cfg.device_name, self.os_name, API_PORT,
                    )
                    tmp_dir = os.path.join(self.cfg.cache_dir, f"xfer_{uuid.uuid4().hex[:8]}")
                    os.makedirs(tmp_dir, exist_ok=True)
                    try:
                        self._download_remote_to_local(
                            src_client, cb["item_id"], cb["sub"], cb["name"], cb["is_dir"], tmp_dir
                        )
                        for entry_name in os.listdir(tmp_dir):
                            self._upload_local_path_to_remote(
                                dst_client, os.path.join(tmp_dir, entry_name), dst_id, dst_sub
                            )
                    finally:
                        shutil.rmtree(tmp_dir, ignore_errors=True)
                    if is_move:
                        src_client.delete_file(cb["item_id"], cb["sub"])

                if is_move:
                    self.clipboard = None
                msg = f"{'Mutat' if is_move else 'Copiat'} cu succes: {cb['name']}"
                self.set_idle_status(msg)
                Clock.schedule_once(lambda *_: self._load_remote_view())
            except Exception as e:
                self.set_idle_status(f"Eroare: {e}")

        self.set_idle_status(f"Se procesează {cb['name']}...")
        threading.Thread(target=worker, daemon=True).start()

    # ---------------- ACTIUNI TRANSFER / RULARE ----------------
    def _do_run(self, iid, sub, filename, open_with=False):
        ext = os.path.splitext(filename)[1].lower()
        url = self.remote_client.stream_url(iid, sub)
        if ext in STREAMABLE_EXTS and try_stream_natively(url, filename, open_with=open_with):
            self.set_idle_status(f"Rulare directă: {filename}")
            return

        dest = os.path.join(self.cfg.cache_dir, clean_filename(filename))

        def worker():
            try:
                self.remote_client.download_file(
                    iid, dest, sub=sub, endpoint="stream",
                    on_progress=lambda d, t, s: self.update_transfer(f"Pregătire: {filename}", d, t, s, C_OK),
                )
                Clock.schedule_once(lambda *_: open_local_file_natively(dest, open_with=open_with))
                Clock.schedule_once(lambda *_: self.set_idle_status(f"Deschis: {filename}"), 1.0)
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
                Clock.schedule_once(lambda *_: self.set_idle_status(f"Salvat în Descărcări: {filename}"), 1.2)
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
            Clock.schedule_once(lambda *_: self.set_idle_status("Transfer finalizat cu succes!"), 1.0)
            if self.remote_folder:
                Clock.schedule_once(lambda *_: self._load_remote_view())

        threading.Thread(target=worker, daemon=True).start()

    def _do_upload_folders(self, paths):
        if self.remote_folder:
            iid, base_sub, _rn, _p = self.remote_folder
        else:
            iid, base_sub = self.cfg.RECEIVED_ID, ""

        def worker():
            for root_path in paths:
                if not os.path.isdir(root_path):
                    continue
                folder_name = clean_filename(os.path.basename(root_path.rstrip(os.sep + "/")))
                target_root_sub = f"{base_sub}/{folder_name}".strip("/")
                try:
                    self.remote_client.create_folder(iid, base_sub, folder_name)
                except Exception:
                    pass
                for cur_dir, subdirs, files in os.walk(root_path):
                    rel = os.path.relpath(cur_dir, root_path).replace("\\", "/")
                    cur_sub = target_root_sub if rel == "." else f"{target_root_sub}/{rel}".strip("/")
                    for sd in subdirs:
                        try:
                            self.remote_client.create_folder(iid, cur_sub, sd)
                        except Exception:
                            pass
                    for fn in files:
                        fp = os.path.join(cur_dir, fn)
                        try:
                            self.remote_client.upload_file(
                                fp, iid, sub=cur_sub,
                                on_progress=lambda d, t, s, f=fn: self.update_transfer(f"Trimitere dosar: {f}", d, t, s, C_OK),
                            )
                        except Exception as e:
                            self.set_idle_status(str(e))
                            return
            Clock.schedule_once(lambda *_: self.set_idle_status("Dosar trimis cu succes!"), 1.0)
            if self.remote_folder:
                Clock.schedule_once(lambda *_: self._load_remote_view())

        threading.Thread(target=worker, daemon=True).start()

    # ---------------- SHARE-UL MEU ----------------
    def _build_share_view(self):
        hdr = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        lbl = Label(text="[b]Dosarele și fișierele mele la share[/b]", markup=True, font_size=dp(14), halign="left", valign="middle", color=C_TEXT, shorten=True)
        lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        hdr.add_widget(lbl)

        bd = FlatButton(text="+ Dosar", bg_color=C_PRIMARY, size_hint_x=None, width=dp(88), bold=True, font_size=dp(12))
        bd.bind(on_release=lambda *_: self._open_file_chooser(True, self._add_shares))
        hdr.add_widget(bd)

        bf = FlatButton(text="+ Fișier", bg_color=C_BTN, size_hint_x=None, width=dp(82), bold=True, font_size=dp(12))
        bf.bind(on_release=lambda *_: self._open_file_chooser(False, self._add_shares))
        hdr.add_widget(bf)
        self.right_panel.add_widget(hdr)

        scroll = ScrollView(scroll_type=['bars', 'content'], bar_width=dp(10 if IS_TOUCH else 6), bar_color=(0.35, 0.45, 0.60, 0.8), bar_inactive_color=(0.35, 0.45, 0.60, 0.35))
        grid = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        scroll.add_widget(grid)
        self.right_panel.add_widget(scroll)

        for it in self.cfg.list_shares(include_received=True):
            card = RoundedBox(bg_color=C_PANEL_ALT, border_color=C_BORDER, radius=6, size_hint_y=None, height=hsz(52), padding=(dp(10), dp(4)), spacing=dp(8))
            tag = f"[color={HEX_DIR}][b][DOSAR][/b][/color]" if it["is_dir"] else f"[color={HEX_FILE}][FIȘIER][/color]"
            extra = " (implicit)" if it["system"] else ""
            t = Label(
                text=f"{tag}  [b]{it['name']}{extra}[/b]\n[size=10.5sp][color={HEX_MUTED}]{it['size']}[/color][/size]",
                markup=True, halign="left", valign="middle", color=C_TEXT, shorten=True,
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

    # ---------------- PERMISIUNI ----------------
    def _build_perms_view(self):
        devices = self._get_all_devices_sorted()
        hdr = Label(
            text="[b]Permisiuni pe dispozitiv și pe dosar[/b]\n"
                 f"[size=11sp][color={HEX_MUTED}]Alege un dispozitiv, apoi bifează la ce dosare are acces (Citire / Transfer / Scriere).[/color][/size]",
            markup=True, halign="left", valign="top", size_hint_y=None, color=C_TEXT,
        )
        hdr.bind(
            width=lambda i, v: setattr(i, "text_size", (v, None)),
            texture_size=lambda i, v: setattr(i, "height", v[1] + dp(6)),
        )
        perms_top = BoxLayout(size_hint_y=None, height=hsz(42), spacing=dp(8))
        perms_top.add_widget(hdr)
        b_clean = FlatButton(text="Șterge offline", bg_color=C_DANGER, size_hint_x=None, width=dp(116 if not IS_TOUCH else 132), font_size=fsz(11.5), bold=True)
        b_clean.bind(on_release=self._clean_offline_devices)
        perms_top.add_widget(b_clean)
        self.right_panel.add_widget(perms_top)

        if not devices:
            self.right_panel.add_widget(Label(text="Nu există dispozitive detectate încă.", color=C_MUTED))
            return

        if not hasattr(self, "perm_dev_id") or not any(d["id"] == self.perm_dev_id for d in devices):
            self.perm_dev_id = devices[0]["id"]

        dev_scroll = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(38), bar_width=0)
        dev_bar = GridLayout(rows=1, spacing=dp(5), size_hint=(None, 1))
        dev_bar.bind(minimum_width=dev_bar.setter("width"))
        for d in devices:
            sel = (d["id"] == self.perm_dev_id)
            b = FlatButton(
                text=d["name"], bg_color=C_PRIMARY if sel else C_BTN, bold=sel,
                size_hint_x=None, width=max(dp(92), dp(len(d["name"]) * 8 + 22)), font_size=dp(12),
            )
            b.bind(on_release=lambda _, did=d["id"]: self._select_perm_dev(did))
            dev_bar.add_widget(b)
        dev_scroll.add_widget(dev_bar)
        self.right_panel.add_widget(dev_scroll)

        scroll = ScrollView(scroll_type=['bars', 'content'], bar_width=dp(10 if IS_TOUCH else 6), bar_color=(0.35, 0.45, 0.60, 0.8), bar_inactive_color=(0.35, 0.45, 0.60, 0.35))
        grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        scroll.add_widget(grid)
        self.right_panel.add_widget(scroll)

        for s in self.cfg.list_shares(include_received=True):
            p = self.cfg.get_folder_permissions(self.perm_dev_id, s["id"])
            tag = "[DOSAR]" if s["is_dir"] else "[FIȘIER]"
            lbl = Label(text=f"[b]{tag} {s['name']}[/b]", markup=True, halign="left", valign="middle", color=C_TEXT, shorten=True)
            lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
            all_on = p["read"] and p["transfer"] and p["write"]

            if self.compact:
                card = RoundedBox(bg_color=C_PANEL_ALT, border_color=C_BORDER, radius=6, orientation="vertical", size_hint_y=None, height=dp(78), padding=dp(8), spacing=dp(5))
                lbl.size_hint_y = None
                lbl.height = dp(22)
                card.add_widget(lbl)
                trow = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(4))
                for key, title in [("read", "Citire"), ("transfer", "Transfer"), ("write", "Scriere")]:
                    tb = FlatToggle(text=title, state="down" if p[key] else "normal", bold=True, font_size=dp(11.5))
                    tb.bind(on_release=lambda inst, sid=s["id"], pk=key: self.cfg.set_folder_permission(self.perm_dev_id, sid, pk, inst.state == "down"))
                    trow.add_widget(tb)
                ab = FlatButton(text="Nimic" if all_on else "Tot", bg_color=C_DANGER if all_on else C_PRIMARY, size_hint_x=0.75, font_size=dp(11.5))
                ab.bind(on_release=lambda _, sid=s["id"], nxt=not all_on: self._toggle_all_folder_perms(sid, nxt))
                trow.add_widget(ab)
                card.add_widget(trow)
            else:
                card = RoundedBox(bg_color=C_PANEL_ALT, border_color=C_BORDER, radius=6, size_hint_y=None, height=hsz(52), padding=(dp(10), dp(6)), spacing=dp(6))
                card.add_widget(lbl)
                for key, title in [("read", "Citire"), ("transfer", "Transfer"), ("write", "Scriere")]:
                    tb = FlatToggle(text=title, state="down" if p[key] else "normal", size_hint_x=None, width=dp(74), bold=True, font_size=dp(12))
                    tb.bind(on_release=lambda inst, sid=s["id"], pk=key: self.cfg.set_folder_permission(self.perm_dev_id, sid, pk, inst.state == "down"))
                    card.add_widget(tb)
                ab = FlatButton(text="Nimic" if all_on else "Tot", bg_color=C_DANGER if all_on else C_PRIMARY, size_hint_x=None, width=dp(58), font_size=dp(12))
                ab.bind(on_release=lambda _, sid=s["id"], nxt=not all_on: self._toggle_all_folder_perms(sid, nxt))
                card.add_widget(ab)
            grid.add_widget(card)

    def _select_perm_dev(self, did):
        self.perm_dev_id = did
        self._render_right()

    def _clean_offline_devices(self, *_):
        online_ids = list(self.discovery.get_online_map().keys())
        if hasattr(self.cfg, "remove_offline_devices"):
            n = self.cfg.remove_offline_devices(online_ids)
        else:
            online_set = set(online_ids)
            stale = [d["id"] for d in self.cfg.list_devices() if d["id"] not in online_set]
            for sid in stale:
                self.cfg.remove_device(sid)
            n = len(stale)
        self.set_idle_status(f"Au fost șterse {n} dispozitive offline salvate.")
        self._render_right()

    def _toggle_all_folder_perms(self, sid, allow):
        self.cfg.set_folder_all_permissions(self.perm_dev_id, sid, allow)
        self._render_right()

    # ---------------- POPUPS ----------------
    def popup_info(self, *_):
        outer = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(4))
        scroll = ScrollView(scroll_type=['bars', 'content'], bar_width=dp(10 if IS_TOUCH else 6))
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=(dp(10), dp(8)), size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))

        info_text = (
            f"[b][size=16sp]Ce face {APP_TITLE}?[/size][/b]\n"
            f"[color={HEX_MUTED}]Aplicație nativă de transfer și gestionare fișiere în rețeaua locală (Wi-Fi / LAN), "
            f"fără internet, fără cabluri și fără browser.[/color]\n\n"
            f"[b][color={HEX_ACCENT}]Funcții pe Windows (PC):[/color][/b]\n"
            f"• Interfață stil Windows Explorer cu temă Albă sau Neagră.\n"
            f"• Acces complet la toate partițiile (C:, D:, stick-uri USB) și scurtături rapide.\n"
            f"• Buton dedicat [b]Windows Explorer[/b] pentru selectare nativă de fișiere/dosare.\n"
            f"• Transfer de pe un singur dispozitiv: [b]Copiază / Mută / Lipește[/b] între PC, telefon și tabletă (fișiere și dosare întregi).\n"
            f"• Redenumire, creare dosar nou, ștergere cu confirmare, descărcare (dosarele ca ZIP).\n"
            f"• [b]Deschide[/b] (stream direct) și [b]Deschide cu...[/b] (meniul nativ Windows).\n"
            f"• Rămâne activă în bară și împiedică PC-ul să intre în Sleep cât timp este deschisă.\n\n"
            f"[b][color={HEX_ACCENT}]Funcții pe Android (telefon / tabletă):[/color][/b]\n"
            f"• Interfață adaptivă (2 coloane pe tabletă, tab-uri pe telefon) cu butoane și scris mărite.\n"
            f"• Scurtături rapide: Intern, Descărcări, Documente, Imagini, Muzică, Filme, DCIM + detectare automată Card SD și USB cu numele real.\n"
            f"• Acces complet la toate fișierele (Android 11+) și permisiune de instalare APK.\n"
            f"• Butonul [b]Back[/b] minimizează aplicația în fundal fără să o închidă (păstrează Wi-Fi și procesorul active cu ecranul stins).\n"
            f"• [i]Recomandare Android:[/i] Setări → Aplicații → Transfer Local LAN → Baterie → Fără restricții.\n\n"
            f"[b][color={HEX_ACCENT}]Cum faci un transfer rapid:[/color][/b]\n"
            f"1. Alege [b]Acest dispozitiv[/b] (sau alt dispozitiv online) din stânga.\n"
            f"2. Apasă o dată pe fișier/dosar și alege [b]Copiază[/b] sau [b]Mută[/b].\n"
            f"3. Intră în dosarul dorit de pe celălalt dispozitiv și apasă [b]Lipește (1)[/b]."
        )
        lbl = Label(
            text=info_text, markup=True, halign="left", valign="top",
            color=C_TEXT, font_size=fsz(12), size_hint_y=None,
        )
        lbl.bind(
            width=lambda i, v: setattr(i, "text_size", (v - dp(10), None)),
            texture_size=lambda i, v: setattr(i, "height", v[1] + dp(10)),
        )
        content.add_widget(lbl)
        scroll.add_widget(content)
        outer.add_widget(scroll)

        btn = FlatButton(text="Înapoi", bg_color=C_PRIMARY, size_hint_y=None, height=hsz(38), bold=True, font_size=fsz(12))
        outer.add_widget(btn)

        pop = make_light_popup("Informații și ghid aplicație", outer, size=(min(Window.width * 0.94, dp(560)), min(Window.height * 0.90, dp(520))))
        btn.bind(on_release=pop.dismiss)
        pop.open()

    def _open_folder_path(self, path, pop_to_dismiss=None):
        os.makedirs(path, exist_ok=True)
        if not IS_TOUCH and sys.platform.startswith("win"):
            os.startfile(path)
        else:
            if pop_to_dismiss is not None:
                pop_to_dismiss.dismiss()
            self.selected_device_id = LOCAL_DEV_ID
            self.selected_device = {
                "id": LOCAL_DEV_ID,
                "name": f"{self.cfg.device_name} (Acest dispozitiv)",
                "os": self.os_name,
                "ip": "Local",
                "online": True,
            }
            self.is_local_selected = True
            self.local_path = path
            self.right_mode = "device"
            self._update_top_btns()
            self._update_mobile_tab_label()
            self._render_devices()
            self._load_remote_view()
            if self.compact:
                self.switch_mobile_panel("right")

    def popup_about(self, *_):
        outer = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(4))
        scroll = ScrollView(scroll_type=['bars', 'content'], bar_width=dp(10 if IS_TOUCH else 6), size_hint=(1, 1))
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=(dp(8), dp(6)), size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))

        if self.icon_path:
            img_box = BoxLayout(size_hint=(1, None), height=dp(96))
            img_box.add_widget(Widget())
            img = Image(source=self.icon_path, size_hint=(None, None), size=(dp(92), dp(92)), allow_stretch=True, keep_ratio=True, mipmap=True)
            img_box.add_widget(img)
            img_box.add_widget(Widget())
            content.add_widget(img_box)

        lbl = Label(
            text=(
                f"[b][size=16sp]{APP_TITLE} v{APP_VERSION}[/size][/b]\n"
                f"{AUTHOR_LINE}\n"
                f"[color={HEX_ACCENT}][b]{CONTACT_LINE}[/b][/color]\n\n"
                f"[size=11.5sp][color={HEX_MUTED}]Transfer local rapid între Windows și Android, fără browser.[/color][/size]\n\n"
                f"[b]Locație setări (config_v3.json):[/b]\n"
                f"[size=11sp][color={HEX_MUTED}]{self.cfg.data_dir}[/color][/size]\n\n"
                f"[b]Dosar fișiere primite:[/b]\n"
                f"[size=11sp][color={HEX_ACCENT}][ref=received]{self.cfg.received_dir}[/ref][/color][/size]\n\n"
                f"[b]Fișiere temporare (cache):[/b]\n"
                f"[size=11sp][color={HEX_MUTED}]{self.cfg.cache_dir}[/color][/size]"
            ),
            markup=True, halign="center", valign="top", color=C_TEXT, size_hint_y=None,
        )
        lbl.bind(
            width=lambda i, v: setattr(i, "text_size", (v - dp(8), None)),
            texture_size=lambda i, v: setattr(i, "height", v[1] + dp(8)),
        )
        content.add_widget(lbl)

        # Butoane utile pe 2 coloane ca sa se vada mereu curat
        tools = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=hsz(38) * 2 + dp(6))
        b_recv = FlatButton(text="Fișiere primite", bg_color=C_OK, font_size=fsz(11.5), bold=True)
        b_open = FlatButton(text="Folder setări", bg_color=C_BTN, font_size=fsz(11.5))
        b_cache = FlatButton(text="Golește cache", bg_color=C_WARN, font_size=fsz(11.5), bold=True)
        b_reset = FlatButton(text="Resetează setările", bg_color=C_DANGER, font_size=fsz(11.5), bold=True)
        for tb in (b_recv, b_open, b_cache, b_reset):
            tools.add_widget(tb)
        content.add_widget(tools)

        scroll.add_widget(content)
        outer.add_widget(scroll)

        btns = BoxLayout(size_hint_y=None, height=hsz(38), spacing=dp(8))
        btn_exit = FlatButton(text="Închide aplicația", bg_color=C_DANGER, bold=True, font_size=fsz(12))
        btn = FlatButton(text="Înapoi", bg_color=C_PRIMARY, bold=True, font_size=fsz(12))
        btns.add_widget(btn_exit)
        btns.add_widget(btn)
        outer.add_widget(btns)

        pop_w = min(Window.width * 0.94, dp(500))
        pop_h = min(Window.height * 0.92, dp(560))
        pop = make_light_popup("Despre aplicație", outer, size=(pop_w, pop_h))

        lbl.bind(on_ref_press=lambda _i, ref: self._open_folder_path(self.cfg.received_dir, pop) if ref == "received" else None)
        b_recv.bind(on_release=lambda *_: self._open_folder_path(self.cfg.received_dir, pop))
        b_open.bind(on_release=lambda *_: self._open_folder_path(self.cfg.data_dir, pop))

        def do_clear_cache(*_):
            if hasattr(self.cfg, "clear_cache"):
                n = self.cfg.clear_cache()
            else:
                n = 0
                if os.path.isdir(self.cfg.cache_dir):
                    for nm in os.listdir(self.cfg.cache_dir):
                        p = os.path.join(self.cfg.cache_dir, nm)
                        shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
                        n += 1
            self.set_idle_status(f"Cache golit ({n} elemente temporare șterse).")

        def do_reset(*_):
            if hasattr(self.cfg, "reset_settings"):
                self.cfg.reset_settings()
            else:
                self.cfg.shared_items = []
                self.cfg.devices = {}
                self.cfg.save()
            self.selected_device_id = None
            self.selected_device = None
            self.remote_folder = None
            self.clipboard = None
            apply_palette("light")
            self._refresh_theme_widgets()
            pop.dismiss()
            self.set_idle_status("Setările au fost resetate. Aplicația este ca nouă.")

        b_cache.bind(on_release=do_clear_cache)
        b_reset.bind(on_release=do_reset)
        btn.bind(on_release=pop.dismiss)
        btn_exit.bind(on_release=lambda *_: (pop.dismiss(), self.stop()))
        pop.open()

    def popup_rename(self, *_):
        box = BoxLayout(orientation="vertical", spacing=dp(10))
        ti = TextInput(text=self.cfg.device_name, multiline=False, font_size=dp(14), size_hint_y=None, height=dp(38))
        box.add_widget(ti)
        btn = FlatButton(text="Salvează", bg_color=C_PRIMARY, size_hint_y=None, height=dp(38), bold=True)
        box.add_widget(btn)
        pop = make_light_popup("Numele acestui dispozitiv", box, size=(min(Window.width * 0.92, dp(350)), dp(165)))

        def save(*_):
            self.cfg.set_device_name(ti.text)
            self.discovery.send_scan()
            self.my_lbl.text = self._my_header_text()
            pop.dismiss()

        btn.bind(on_release=save)
        pop.open()

    def popup_mkdir(self, *_):
        if self.is_local_selected:
            if not self.local_path:
                return
            target_local = self.local_path
            target_remote = None
        else:
            if not self.remote_folder:
                return
            target_local = None
            target_remote = (self.remote_folder[0], self.remote_folder[1])

        box = BoxLayout(orientation="vertical", spacing=dp(10))
        ti = TextInput(text="Dosar nou", multiline=False, font_size=dp(14), size_hint_y=None, height=dp(38))
        box.add_widget(ti)
        btn = FlatButton(text="Creează", bg_color=C_PRIMARY, size_hint_y=None, height=dp(38), bold=True)
        box.add_widget(btn)
        pop = make_light_popup("Dosar nou", box, size=(min(Window.width * 0.92, dp(340)), dp(165)))

        def create(*_):
            name = ti.text.strip()
            pop.dismiss()
            if not name:
                return

            def worker():
                try:
                    if target_local is not None:
                        os.makedirs(self._unique_local_path(target_local, name), exist_ok=False)
                    else:
                        iid, sub = target_remote
                        self.remote_client.create_folder(iid, sub, name)
                    self.set_idle_status(f"Dosar creat: {name}")
                    Clock.schedule_once(lambda *_: self._load_remote_view())
                except Exception as e:
                    self.set_idle_status(str(e))

            threading.Thread(target=worker, daemon=True).start()

        btn.bind(on_release=create)
        pop.open()

    def popup_rename_entry(self, *_):
        if not self.selected_entry:
            return
        ent = self.selected_entry
        is_loc = self.is_local_selected
        if is_loc and not self.local_path:
            return
        if (not is_loc) and not self.remote_folder:
            return
        iid = None if is_loc else self.remote_folder[0]

        box = BoxLayout(orientation="vertical", spacing=dp(10))
        ti = TextInput(text=ent["name"], multiline=False, font_size=dp(14), size_hint_y=None, height=dp(38))
        box.add_widget(ti)
        btn = FlatButton(text="Redenumește", bg_color=C_PRIMARY, size_hint_y=None, height=dp(38), bold=True)
        box.add_widget(btn)
        pop = make_light_popup("Redenumire", box, size=(min(Window.width * 0.92, dp(350)), dp(165)))

        def save(*_):
            new_name = clean_filename(ti.text.strip())
            pop.dismiss()
            if not new_name or new_name == ent["name"]:
                return

            def worker():
                try:
                    if is_loc:
                        parent = os.path.dirname(ent["rel"])
                        os.rename(ent["rel"], os.path.join(parent, new_name))
                    else:
                        self.remote_client.rename_item(iid, ent["rel"], new_name)
                    self.set_idle_status(f"Redenumit în: {new_name}")
                    Clock.schedule_once(lambda *_: self._load_remote_view())
                except Exception as e:
                    self.set_idle_status(str(e))

            threading.Thread(target=worker, daemon=True).start()

        btn.bind(on_release=save)
        pop.open()

    def popup_delete_entry(self, *_):
        if not self.selected_entry:
            return
        ent = self.selected_entry
        is_loc = self.is_local_selected
        if is_loc and not self.local_path:
            return
        if (not is_loc) and not self.remote_folder:
            return
        iid = None if is_loc else self.remote_folder[0]

        box = BoxLayout(orientation="vertical", spacing=dp(10))
        kind = "dosarul" if ent["is_dir"] else "fișierul"
        lbl = Label(text=f"Sigur vrei să ștergi definitiv {kind}:\n[b]{ent['name']}[/b]?", markup=True, halign="center", color=C_TEXT)
        lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(10), None)))
        box.add_widget(lbl)
        btns = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        bc = FlatButton(text="Anulează", bg_color=C_BTN)
        bd = FlatButton(text="Șterge", bg_color=C_DANGER, bold=True)
        btns.add_widget(bc)
        btns.add_widget(bd)
        box.add_widget(btns)
        pop = make_light_popup("Confirmare ștergere", box, size=(min(Window.width * 0.92, dp(360)), dp(180)))
        bc.bind(on_release=pop.dismiss)

        def confirm(*_):
            pop.dismiss()

            def worker():
                try:
                    if is_loc:
                        if ent["is_dir"]:
                            shutil.rmtree(ent["rel"])
                        else:
                            os.remove(ent["rel"])
                    else:
                        self.remote_client.delete_file(iid, ent["rel"])
                    self.set_idle_status(f"Șters: {ent['name']}")
                    Clock.schedule_once(lambda *_: self._load_remote_view())
                except Exception as e:
                    self.set_idle_status(str(e))

            threading.Thread(target=worker, daemon=True).start()

        bd.bind(on_release=confirm)
        pop.open()

    def _set_chooser_path(self, chooser, path_ti, new_path):
        try:
            chooser.selection = []
            chooser.path = new_path
            path_ti.text = chooser.path
        except Exception:
            pass

    def _open_file_chooser(self, dirselect, on_done):
        box = BoxLayout(orientation="vertical", spacing=dp(6))
        state = {"path": default_browse_path(), "selected": set(), "last_tap": (None, 0.0)}

        # Bara cu unitati de stocare si scurtaturi (cu scroll orizontal usor)
        roots = list_storage_roots()
        if roots:
            r_scroll = ScrollView(
                do_scroll_y=False, do_scroll_x=True,
                scroll_type=['bars', 'content'], size_hint_y=None, height=hsz(36), bar_width=dp(4)
            )
            r_bar = GridLayout(rows=1, spacing=dp(5), size_hint=(None, 1))
            r_bar.bind(minimum_width=r_bar.setter("width"))
            for title, rpath in roots:
                w = max(dp(76), dp(len(title) * 8.0 + (34 if IS_TOUCH else 22)))
                rb = FlatButton(text=title, bg_color=C_BTN, size_hint_x=None, width=w, font_size=fsz(11.5), bold=True)
                rb.bind(on_release=lambda _, p=rpath: load_dir(p))
                r_bar.add_widget(rb)
            r_scroll.add_widget(r_bar)
            box.add_widget(r_scroll)

        # Bara de adresa editabila + buton Sus
        p_row = BoxLayout(size_hint_y=None, height=hsz(34), spacing=dp(5))
        btn_up = FlatButton(text="↑ Sus", bg_color=C_BTN, size_hint_x=None, width=dp(72), font_size=fsz(11.5))
        path_ti = TextInput(text=state["path"], multiline=False, font_size=fsz(12.5))
        btn_go = FlatButton(text="Mergi", bg_color=C_PRIMARY, size_hint_x=None, width=dp(68), font_size=fsz(11.5), bold=True)
        p_row.add_widget(btn_up)
        p_row.add_widget(path_ti)
        p_row.add_widget(btn_go)
        box.add_widget(p_row)

        # Lista custom cu scroll fluid pe Android si PC
        list_wrap = RoundedBox(bg_color=C_PANEL_ALT, border_color=C_BORDER, radius=6, padding=dp(4))
        l_scroll = ScrollView(
            scroll_type=['bars', 'content'],
            bar_width=dp(12 if IS_TOUCH else 8),
            bar_color=(0.25, 0.45, 0.70, 0.85),
            bar_inactive_color=(0.35, 0.45, 0.60, 0.4),
        )
        l_grid = GridLayout(cols=1, spacing=dp(3), size_hint_y=None)
        l_grid.bind(minimum_height=l_grid.setter("height"))
        l_scroll.add_widget(l_grid)
        list_wrap.add_widget(l_scroll)
        box.add_widget(list_wrap)

        sel_lbl = Label(
            text="Atinge un dosar pentru a-l selecta sau deschide." if dirselect else "Atinge fișierele dorite (sau dublu-click pe un dosar).",
            font_size=fsz(11), color=C_MUTED, size_hint_y=None, height=dp(20), halign="left", valign="middle",
            shorten=True, shorten_from="right",
        )
        sel_lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
        box.add_widget(sel_lbl)

        row_map = {}

        def update_sel_label():
            cnt = len(state["selected"])
            if cnt == 0:
                sel_lbl.text = f"Dosar curent: {state['path']}" if dirselect else "Niciun fișier selectat."
            elif cnt == 1:
                sel_lbl.text = f"Selectat: {os.path.basename(next(iter(state['selected'])))}"
            else:
                sel_lbl.text = f"Selectate: {cnt} elemente"

        def on_item_tap(full, is_dir):
            now = time.time()
            last_p, last_t = state["last_tap"]
            state["last_tap"] = (full, now)
            is_double = (last_p == full and (now - last_t) < 0.45)

            if is_dir and is_double:
                load_dir(full)
                return

            if dirselect:
                state["selected"] = {full} if is_dir else set()
            else:
                if is_dir:
                    load_dir(full)
                    return
                if full in state["selected"]:
                    state["selected"].remove(full)
                else:
                    state["selected"].add(full)

            for p, rw in row_map.items():
                is_s = p in state["selected"]
                rw.set_bg(C_ROW_SEL if is_s else C_ROW)
                rw.set_border(C_PRIMARY if is_s else C_BORDER)
            update_sel_label()

        def load_dir(new_path):
            if not os.path.isdir(new_path):
                path_ti.text = state["path"]
                return
            state["path"] = new_path
            state["selected"] = set()
            path_ti.text = new_path
            l_grid.clear_widgets()
            row_map.clear()
            l_scroll.scroll_y = 1.0

            try:
                names = os.listdir(new_path)
            except Exception as e:
                l_grid.add_widget(Label(text=f"Nu se poate citi: {e}", color=C_DANGER, size_hint_y=None, height=hsz(48)))
                update_sel_label()
                return

            entries = []
            for nm in names:
                full = os.path.join(new_path, nm)
                try:
                    is_d = os.path.isdir(full)
                    if is_d:
                        entries.append((nm, full, True, "Dosar"))
                    elif not dirselect and os.path.isfile(full):
                        entries.append((nm, full, False, format_size(os.path.getsize(full))))
                except Exception:
                    continue
            entries.sort(key=lambda x: (not x[2], x[0].lower()))

            if not entries:
                l_grid.add_widget(Label(text="Dosar gol.", color=C_MUTED, size_hint_y=None, height=hsz(48)))
            else:
                for nm, full, is_d, sz_txt in entries:
                    row = ClickableRow(
                        bg_color=C_ROW, border_color=C_BORDER, radius=5,
                        size_hint_y=None, height=hsz(44), padding=(dp(10), dp(2)), spacing=dp(6),
                    )
                    tag = f"[color={HEX_DIR}][b][DOSAR][/b][/color]" if is_d else f"[color={HEX_FILE}][FIȘIER][/color]"
                    lbl = Label(
                        text=f"{tag}  {nm}", markup=True, font_size=fsz(12.5),
                        color=C_TEXT, halign="left", valign="middle", shorten=True, shorten_from="right",
                    )
                    lbl.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
                    row.add_widget(lbl)

                    if is_d and dirselect:
                        b_in = FlatButton(text="Intră >", bg_color=C_BTN, size_hint_x=None, width=dp(68 if not IS_TOUCH else 78), font_size=fsz(11))
                        b_in.bind(on_release=lambda _, p=full: load_dir(p))
                        row.add_widget(b_in)
                    else:
                        sz = Label(text=sz_txt, font_size=fsz(11), color=C_MUTED, size_hint_x=None, width=dp(84), halign="right", valign="middle")
                        sz.bind(size=lambda i, v: setattr(i, "text_size", (v[0], None)))
                        row.add_widget(sz)

                    row.bind(on_release=lambda _, p=full, d=is_d: on_item_tap(p, d))
                    row_map[full] = row
                    l_grid.add_widget(row)
            update_sel_label()

        def go_up(*_):
            parent = os.path.dirname(state["path"].rstrip(os.sep + "/"))
            if sys.platform.startswith("win") and len(parent) == 2 and parent[1] == ":":
                parent = parent + os.sep
            if parent and os.path.isdir(parent):
                load_dir(parent)

        def go_typed(*_):
            target = path_ti.text.strip()
            if sys.platform.startswith("win") and len(target) == 2 and target[1] == ":":
                target = target + os.sep
            load_dir(target)

        btn_up.bind(on_release=go_up)
        btn_go.bind(on_release=go_typed)
        path_ti.bind(on_text_validate=go_typed)

        btns = BoxLayout(size_hint_y=None, height=hsz(40), spacing=dp(8))
        cb = FlatButton(text="Anulează", bg_color=C_BTN, font_size=fsz(12))
        btns.add_widget(cb)
        if sys.platform.startswith("win"):
            wb = FlatButton(text="Windows Explorer", bg_color=C_OK, bold=True, font_size=fsz(12))
            def open_win_native(*_):
                def w_worker():
                    res = open_native_windows_dialog(dirselect=dirselect)
                    if res:
                        Clock.schedule_once(lambda *_: (pop.dismiss(), on_done(res)))
                threading.Thread(target=w_worker, daemon=True).start()
            wb.bind(on_release=open_win_native)
            btns.add_widget(wb)
        ob = FlatButton(text="Selectează", bg_color=C_PRIMARY, bold=True, font_size=fsz(12))
        btns.add_widget(ob)
        box.add_widget(btns)

        sh = (0.96, 0.92) if self.compact else (0.86, 0.86)
        pop = make_light_popup("Alege un dosar" if dirselect else "Alege fișiere", box, size_hint=sh)
        cb.bind(on_release=pop.dismiss)

        def ok(*_):
            sel = list(state["selected"])
            if dirselect and not sel:
                sel = [state["path"]]
            pop.dismiss()
            if sel:
                on_done(sel)

        ob.bind(on_release=ok)
        load_dir(state["path"])
        pop.open()

    def on_stop(self):
        release_keep_alive()
        self.discovery.stop()
        if self.server_thread:
            try:
                self.server_thread.shutdown()
            except Exception:
                pass


if __name__ == "__main__":
    TransferLocalApp().run()
