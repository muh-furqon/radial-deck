import copy
import ctypes
import json
import math
import os
import platform
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
import pygame
from PIL import Image, ImageDraw
import pystray
from pynput.keyboard import Controller as KeyboardController, Key
from pynput.mouse import Controller as MouseController

HYSTERESIS_DEG = 4.0
WEDGES = ["E", "NE", "N", "NW", "W", "SW", "S", "SE"]
WEDGE_CENTERS = {name: idx * 45.0 for idx, name in enumerate(WEDGES)}
TRANS_KEY = "#010203"


def get_app_dir() -> str:
    """Returns the real folder of the .exe (when frozen) or script directory."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


PROFILES_PATH = os.path.join(get_app_dir(), "profiles.json")
THEME_PATH = os.path.join(get_app_dir(), "hud_theme.json")

FACE_BUTTON_INDEX = {
    0: "A",
    1: "B",
    2: "Y",
    3: "X",
}

DEFAULT_PROFILES = {
    "profiles": [
        {
            "name": "Browser",
            "match_keywords": ["chrome", "firefox", "edge", "brave", "zen"],
            "accent": "#38bdf8",
            "buttons": {
                "A": {"label": "Enter", "type": "hotkey", "keys": ["enter"]},
                "B": {"label": "Esc", "type": "hotkey", "keys": ["esc"]},
                "X": {"label": "Sidebar", "type": "hotkey", "keys": ["ctrl", "alt", "s"]},
                "Y": {"label": "URL Bar", "type": "hotkey", "keys": ["ctrl", "l"]},
            },
            "LAYER_1": {
                "N": {"label": "New Tab", "type": "hotkey", "keys": ["ctrl", "t"]},
                "NE": {"label": "Reopen Tab", "type": "hotkey", "keys": ["ctrl", "shift", "t"]},
                "E": {"label": "Next Tab", "type": "hotkey", "keys": ["ctrl", "tab"]},
                "W": {"label": "Prev Tab", "type": "hotkey", "keys": ["ctrl", "shift", "tab"]},
                "S": {"label": "Close Tab", "type": "hotkey", "keys": ["ctrl", "w"]},
                "SW": {"label": "Back", "type": "hotkey", "keys": ["alt", "left"]},
                "SE": {"label": "Forward", "type": "hotkey", "keys": ["alt", "right"]},
                "NW": {"label": "Find", "type": "hotkey", "keys": ["ctrl", "f"]},
            },
        },
        {
            "name": "Code Editor",
            "match_keywords": ["visual studio code", "code", "cursor", "antigravity", "vim", "neovim"],
            "accent": "#34d399",
            "buttons": {
                "A": {"label": "Accept", "type": "hotkey", "keys": ["enter"]},
                "B": {"label": "Dismiss", "type": "hotkey", "keys": ["esc"]},
                "X": {"label": "Save", "type": "hotkey", "keys": ["ctrl", "s"]},
                "Y": {"label": "Search", "type": "hotkey", "keys": ["ctrl", "p"]},
            },
            "LAYER_1": {
                "N": {"label": "Cmd Palette", "type": "hotkey", "keys": ["ctrl", "shift", "p"]},
                "NE": {"label": "Quick Open", "type": "hotkey", "keys": ["ctrl", "p"]},
                "E": {"label": "Next Editor", "type": "hotkey", "keys": ["ctrl", "pagedown"]},
                "W": {"label": "Prev Editor", "type": "hotkey", "keys": ["ctrl", "pageup"]},
                "S": {"label": "Terminal", "type": "hotkey", "keys": ["ctrl", "`"]},
                "SW": {"label": "Comment", "type": "hotkey", "keys": ["ctrl", "/"]},
                "SE": {"label": "Format Doc", "type": "hotkey", "keys": ["shift", "alt", "f"]},
                "NW": {"label": "Sidebar", "type": "hotkey", "keys": ["ctrl", "b"]},
            },
        },
        {
            "name": "Default",
            "match_keywords": [],
            "accent": "#f59e0b",
            "buttons": {
                "A": {"label": "Enter", "type": "hotkey", "keys": ["enter"]},
                "B": {"label": "Esc", "type": "hotkey", "keys": ["esc"]},
                "X": {"label": "Copy", "type": "hotkey", "keys": ["ctrl", "c"]},
                "Y": {"label": "Paste", "type": "hotkey", "keys": ["ctrl", "v"]},
            },
            "LAYER_1": {
                "N": {"label": "Task View", "type": "hotkey", "keys": ["cmd", "tab"]},
                "NE": {"label": "Snap Right", "type": "hotkey", "keys": ["cmd", "right"]},
                "NW": {"label": "Snap Left", "type": "hotkey", "keys": ["cmd", "left"]},
                "E": {"label": "Switch App", "type": "hotkey", "keys": ["alt", "tab"]},
                "W": {"label": "Explorer", "type": "hotkey", "keys": ["cmd", "e"]},
                "S": {"label": "Minimize", "type": "hotkey", "keys": ["cmd", "down"]},
                "SW": {"label": "Undo", "type": "hotkey", "keys": ["ctrl", "z"]},
                "SE": {"label": "Redo", "type": "hotkey", "keys": ["ctrl", "y"]},
            },
        },
    ],
    "shared_layers": {
        "LAYER_2": {
            "N": {"label": "Vol Up", "type": "hotkey", "keys": ["media_volume_up"]},
            "S": {"label": "Vol Down", "type": "hotkey", "keys": ["media_volume_down"]},
            "E": {"label": "Next Track", "type": "hotkey", "keys": ["media_next"]},
            "W": {"label": "Prev Track", "type": "hotkey", "keys": ["media_previous"]},
            "NE": {"label": "Play/Pause", "type": "hotkey", "keys": ["media_play_pause"]},
            "NW": {"label": "Mute", "type": "hotkey", "keys": ["media_volume_mute"]},
            "SE": {"label": "Screenshot", "type": "hotkey", "keys": ["print_screen"]},
        }
    },
}

DEFAULT_THEME = {
    "controls": {
        "deadzone": 0.20,
        "right_stick_scroll_speed": 1.4,
    },
    "geometry": {
        "outer_radius": 176,
        "inner_radius": 54,
        "halo_padding": 4,
        "wedge_border_width": 2,
        "pill_width": 100,
        "pill_height": 26,
        "pill_gap": 8,
        "pill_top_margin": 18,
    },
    "colors": {
        "wedge_bg": "#18181b",
        "wedge_border": "#27272a",
        "outer_halo": "#52525b",
        "hub_bg": "#09090b",
        "text_default": "#f4f4f5",
        "text_active": "#09090b",
        "text_muted": "#71717a",
        "layer_2_accent": "#a78bfa",
        "pill_bg": "#18181b",
        "pill_border": "#3f3f46",
        "pill_text": "#e4e4e7",
        "face_badges": {
            "A": "#22c55e",
            "B": "#ef4444",
            "X": "#3b82f6",
            "Y": "#eab308",
        },
    },
    "typography": {
        "font_family": "Segoe UI",
        "wedge_font_size": 9,
        "hub_title_size": 7,
        "hub_direction_size": 9,
        "pill_font_size": 8,
    },
    "cursor": {
        "show_stick_cursor": True,
        "cursor_radius": 4,
    },
    "notifications": {
        "show_mode_toast": True,
        "show_profile_toast": True,
        "toast_duration_ms": 1500,
    },
}

keyboard = KeyboardController()
mouse = MouseController()

SPECIAL_KEYS = {
    "ctrl": Key.ctrl,
    "shift": Key.shift,
    "alt": Key.alt,
    "cmd": Key.cmd,
    "win": Key.cmd,
    "tab": Key.tab,
    "enter": Key.enter,
    "return": Key.enter,
    "esc": Key.esc,
    "escape": Key.esc,
    "space": Key.space,
    "backspace": Key.backspace,
    "delete": Key.delete,
    "left": Key.left,
    "right": Key.right,
    "up": Key.up,
    "down": Key.down,
    "home": Key.home,
    "end": Key.end,
    "pageup": Key.page_up,
    "prior": Key.page_up,
    "pagedown": Key.page_down,
    "next": Key.page_down,
    "print_screen": Key.print_screen,
    "f1": Key.f1,
    "f2": Key.f2,
    "f3": Key.f3,
    "f4": Key.f4,
    "f5": Key.f5,
    "f6": Key.f6,
    "f7": Key.f7,
    "f8": Key.f8,
    "f9": Key.f9,
    "f10": Key.f10,
    "f11": Key.f11,
    "f12": Key.f12,
    "media_volume_up": Key.media_volume_up,
    "media_volume_down": Key.media_volume_down,
    "media_volume_mute": Key.media_volume_mute,
    "media_next": Key.media_next,
    "media_previous": Key.media_previous,
    "media_play_pause": Key.media_play_pause,
}

TK_KEYSYM_MAP = {
    "Control_L": "ctrl",
    "Control_R": "ctrl",
    "Shift_L": "shift",
    "Shift_R": "shift",
    "Alt_L": "alt",
    "Alt_R": "alt",
    "Super_L": "cmd",
    "Super_R": "cmd",
    "Win_L": "cmd",
    "Win_R": "cmd",
    "Return": "enter",
    "Escape": "esc",
    "Tab": "tab",
    "ISO_Left_Tab": "tab",
    "space": "space",
    "BackSpace": "backspace",
    "Delete": "delete",
    "Left": "left",
    "Right": "right",
    "Up": "up",
    "Down": "down",
    "Home": "home",
    "End": "end",
    "Prior": "pageup",
    "Next": "pagedown",
    "Print": "print_screen",
    "grave": "`",
    "slash": "/",
    "backslash": "\\",
    "minus": "-",
    "equal": "=",
    "bracketleft": "[",
    "bracketright": "]",
    "semicolon": ";",
    "apostrophe": "'",
    "comma": ",",
    "period": ".",
}


def deep_merge(base: dict, override: dict) -> dict:
    result = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = deep_merge(result[k], v)
        else:
            result[k] = v
    return result


def make_window_no_activate(win: tk.Toplevel | tk.Tk):
    if platform.system() == "Windows":
        win.attributes("-transparentcolor", TRANS_KEY)
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        ctypes.windll.user32.SetWindowLongW(hwnd, -20, style | 0x08000080)
    else:
        win.attributes("-alpha", 0.94)


def resolve_key(name: str):
    return SPECIAL_KEYS.get(name.lower(), name)


def execute_action(action_spec: dict):
    action_type = action_spec.get("type", "hotkey")
    if action_type == "hotkey":
        keys = [resolve_key(k) for k in action_spec.get("keys", [])]
        try:
            for k in keys:
                keyboard.press(k)
            time.sleep(0.03)
        finally:
            for k in reversed(keys):
                keyboard.release(k)
    elif action_type == "command":
        subprocess.Popen(
            action_spec.get("cmd", []),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    elif action_type == "text":
        keyboard.type(action_spec.get("value", ""))


def get_active_window_title() -> str:
    system = platform.system()
    try:
        if system == "Windows":
            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            length = user32.GetWindowTextLengthW(hwnd)
            if length == 0:
                return ""
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            return buf.value.lower()
        elif system == "Linux":
            out = subprocess.check_output(
                ["xdotool", "getactivewindow", "getwindowname"],
                stderr=subprocess.DEVNULL,
                text=True,
            )
            return out.strip().lower()
    except Exception:
        pass
    return ""


class ThemeManager:
    def __init__(self, path: str = THEME_PATH):
        self.path = path
        self.last_mtime = 0.0
        self.theme = copy.deepcopy(DEFAULT_THEME)
        self.version = 0
        self.ensure_exists()
        self.reload_if_changed()

    def ensure_exists(self):
        if not os.path.exists(self.path):
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_THEME, f, indent=2)

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.theme, f, indent=2)
        self.reload_if_changed()

    def reload_if_changed(self) -> bool:
        try:
            mtime = os.path.getmtime(self.path)
            if mtime != self.last_mtime:
                with open(self.path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self.theme = deep_merge(DEFAULT_THEME, loaded)
                self.last_mtime = mtime
                self.version += 1
                print(f"[THEME] Reloaded {self.path} (v{self.version})")
                return True
        except Exception as e:
            print(f"[THEME ERROR] {e}")
        return False


class ProfileManager:
    def __init__(self, path: str = PROFILES_PATH):
        self.path = path
        self.last_mtime = 0.0
        self.data = copy.deepcopy(DEFAULT_PROFILES)
        self.version = 0
        self.ensure_exists()
        self.reload_if_changed()

    def ensure_exists(self):
        if not os.path.exists(self.path):
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_PROFILES, f, indent=2)

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        self.reload_if_changed()

    def reload_if_changed(self):
        try:
            mtime = os.path.getmtime(self.path)
            if mtime != self.last_mtime:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                self.last_mtime = mtime
                self.version += 1
                print(f"[CONFIG] Reloaded {self.path} (v{self.version})")
        except Exception as e:
            print(f"[CONFIG ERROR] {e}")

    def match_profile(self, window_title: str) -> dict:
        self.reload_if_changed()
        profiles = self.data.get("profiles", [])
        default_profile = profiles[-1] if profiles else {"name": "Default", "accent": "#f59e0b"}

        for prof in profiles:
            keywords = prof.get("match_keywords", [])
            if any(kw.lower() in window_title for kw in keywords):
                return prof
            if not keywords:
                default_profile = prof
        return default_profile

    def get_layer_actions(self, profile: dict, layer: str) -> dict:
        if layer in profile:
            return profile[layer]
        return self.data.get("shared_layers", {}).get(layer, {})

    def get_button_actions(self, profile: dict) -> dict:
        return profile.get("buttons", {})


def apply_radial_deadzone(x: float, y: float, deadzone: float) -> tuple[float, float]:
    magnitude = math.hypot(x, y)
    if magnitude < deadzone:
        return 0.0, 0.0
    normalized_mag = min((magnitude - deadzone) / (1.0 - deadzone), 1.0)
    scale = normalized_mag / magnitude
    return x * scale, y * scale


def angular_distance(a: float, b: float) -> float:
    diff = abs(a - b) % 360.0
    return 360.0 - diff if diff > 180.0 else diff


def get_compass_wedge_hysteresis(x: float, y: float, current_wedge: str | None) -> str | None:
    if x == 0.0 and y == 0.0:
        return None
    angle_deg = math.degrees(math.atan2(-y, x)) % 360.0
    if current_wedge is not None:
        center = WEDGE_CENTERS[current_wedge]
        if angular_distance(angle_deg, center) <= (22.5 + HYSTERESIS_DEG):
            return current_wedge
    sector = int(((angle_deg + 22.5) % 360.0) // 45.0)
    return WEDGES[sector]


class ModeToastHUD:
    def __init__(self, root: tk.Tk, theme_mgr: ThemeManager):
        self.root = root
        self.theme_mgr = theme_mgr
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=TRANS_KEY)
        self.hide_after_id = None

        self.w = 340
        self.h = 46
        sw = self.win.winfo_screenwidth()
        self.win.geometry(f"{self.w}x{self.h}+{(sw - self.w)//2}+36")

        self.canvas = tk.Canvas(self.win, width=self.w, height=self.h, bg=TRANS_KEY, highlightthickness=0)
        self.canvas.pack()

        make_window_no_activate(self.win)
        self.win.withdraw()

    def show_toast(self, title: str, subtitle: str, accent: str):
        notif = self.theme_mgr.theme.get("notifications", {})
        duration = notif.get("toast_duration_ms", 1500)
        font_family = self.theme_mgr.theme["typography"]["font_family"]

        if self.hide_after_id is not None:
            self.win.after_cancel(self.hide_after_id)

        self.canvas.delete("all")
        r = self.h // 2
        bg = "#18181b"
        self.canvas.create_arc(2, 2, self.h - 2, self.h - 2, start=90, extent=180, fill=bg, outline=accent, width=2)
        self.canvas.create_arc(
            self.w - self.h + 2, 2, self.w - 2, self.h - 2, start=270, extent=180, fill=bg, outline=accent, width=2
        )
        self.canvas.create_rectangle(r, 2, self.w - r, self.h - 2, fill=bg, outline="")
        self.canvas.create_line(r, 2, self.w - r, 2, fill=accent, width=2)
        self.canvas.create_line(r, self.h - 2, self.w - r, self.h - 2, fill=accent, width=2)

        self.canvas.create_oval(18, self.h // 2 - 6, 30, self.h // 2 + 6, fill=accent, outline="")

        self.canvas.create_text(
            42, self.h // 2 - 7, text=title, anchor="w", fill="#f4f4f5", font=(font_family, 9, "bold")
        )
        self.canvas.create_text(
            42, self.h // 2 + 8, text=subtitle, anchor="w", fill="#a1a1aa", font=(font_family, 8)
        )

        self.win.deiconify()
        self.hide_after_id = self.win.after(duration, self.win.withdraw)


class ProfileEditorWindow:
    """GUI Profile, Key-Combo Recorder, and Scroll Sensitivity Editor."""

    def __init__(self, root: tk.Tk, profile_mgr: ProfileManager, theme_mgr: ThemeManager, on_saved_callback):
        self.root = root
        self.profile_mgr = profile_mgr
        self.theme_mgr = theme_mgr
        self.on_saved = on_saved_callback
        self.win: tk.Toplevel | None = None
        self.recording = False
        self.recorded_keys: list[str] = []
        self.active_held: set[str] = set()

    def open(self):
        if self.win is not None and self.win.winfo_exists():
            self.win.lift()
            self.win.focus_force()
            return

        self.profile_mgr.reload_if_changed()
        self.theme_mgr.reload_if_changed()

        self.win = tk.Toplevel(self.root)
        self.win.title("Radial Deck — Profile & Controls Editor")
        self.win.geometry("630x535")
        self.win.configure(bg="#121215")
        self.win.resizable(False, False)

        style = ttk.Style(self.win)
        style.theme_use("clam")
        style.configure("TFrame", background="#121215")
        style.configure("TLabel", background="#121215", foreground="#f4f4f5", font=("Segoe UI", 9))
        style.configure("Header.TLabel", background="#121215", foreground="#38bdf8", font=("Segoe UI", 11, "bold"))
        style.configure("TCombobox", fieldbackground="#1f1f23", background="#27272a", foreground="#f4f4f5")

        container = ttk.Frame(self.win, padding=16)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Radial Deck Shortcut & Controls Editor", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            container,
            text="Tip: Press START on your controller anytime to open or close this editor.",
            foreground="#a1a1aa",
        ).pack(anchor="w", pady=(2, 10))

        # Row 1: Profile selector + New Profile button
        row1 = ttk.Frame(container)
        row1.pack(fill="x", pady=5)
        ttk.Label(row1, text="Profile:", width=17).pack(side="left")

        self.profile_var = tk.StringVar()
        self.profile_combo = ttk.Combobox(row1, textvariable=self.profile_var, state="readonly", width=26)
        self.profile_combo.pack(side="left", padx=(0, 8))
        self.profile_combo.bind("<<ComboboxSelected>>", lambda e: self.on_profile_selected())

        tk.Button(
            row1,
            text="+ New Profile",
            bg="#27272a",
            fg="#f4f4f5",
            relief="flat",
            padx=10,
            command=self.create_new_profile_dialog,
        ).pack(side="left")

        # Row 2: Window Match Keywords
        row2 = ttk.Frame(container)
        row2.pack(fill="x", pady=5)
        ttk.Label(row2, text="App Keywords:", width=17).pack(side="left")
        self.keywords_var = tk.StringVar()
        tk.Entry(
            row2,
            textvariable=self.keywords_var,
            bg="#1f1f23",
            fg="#f4f4f5",
            insertbackground="#f4f4f5",
            relief="flat",
            width=44,
        ).pack(side="left", ipady=4)

        # Row 3: Slot selector
        row3 = ttk.Frame(container)
        row3.pack(fill="x", pady=5)
        ttk.Label(row3, text="Controller Input:", width=17).pack(side="left")

        self.slot_options = [
            "LB + N (Up)",
            "LB + NE (Up-Right)",
            "LB + E (Right)",
            "LB + SE (Down-Right)",
            "LB + S (Down)",
            "LB + SW (Down-Left)",
            "LB + W (Left)",
            "LB + NW (Up-Left)",
            "Button A (Quick Tap)",
            "Button B (Quick Tap)",
            "Button X (Quick Tap)",
            "Button Y (Quick Tap)",
            "RB + N (Shared Media)",
            "RB + NE (Shared Media)",
            "RB + E (Shared Media)",
            "RB + SE (Shared Media)",
            "RB + S (Shared Media)",
            "RB + SW (Shared Media)",
            "RB + W (Shared Media)",
            "RB + NW (Shared Media)",
        ]
        self.slot_var = tk.StringVar(value=self.slot_options[0])
        self.slot_combo = ttk.Combobox(
            row3, textvariable=self.slot_var, values=self.slot_options, state="readonly", width=26
        )
        self.slot_combo.pack(side="left")
        self.slot_combo.bind("<<ComboboxSelected>>", lambda e: self.load_slot_details())

        # Row 4: Display Label on HUD
        row4 = ttk.Frame(container)
        row4.pack(fill="x", pady=5)
        ttk.Label(row4, text="HUD Label:", width=17).pack(side="left")
        self.label_var = tk.StringVar()
        tk.Entry(
            row4,
            textvariable=self.label_var,
            bg="#1f1f23",
            fg="#f4f4f5",
            insertbackground="#f4f4f5",
            relief="flat",
            width=28,
        ).pack(side="left", ipady=4)

        # Row 5: Action Type
        row5 = ttk.Frame(container)
        row5.pack(fill="x", pady=5)
        ttk.Label(row5, text="Action Type:", width=17).pack(side="left")
        self.type_var = tk.StringVar(value="hotkey")
        type_combo = ttk.Combobox(
            row5, textvariable=self.type_var, values=["hotkey", "text"], state="readonly", width=14
        )
        type_combo.pack(side="left")
        type_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_recorder_ui())

        # Row 6: Interactive Key Recorder Box
        rec_box = tk.Frame(container, bg="#18181b", highlightbackground="#3f3f46", highlightthickness=1, padx=12, pady=10)
        rec_box.pack(fill="x", pady=(10, 8))

        self.rec_status_lbl = tk.Label(
            rec_box,
            text="Mapped Keys: —",
            bg="#18181b",
            fg="#38bdf8",
            font=("Consolas", 11, "bold"),
            anchor="w",
        )
        self.rec_status_lbl.pack(fill="x", pady=(0, 8))

        self.text_entry_var = tk.StringVar()
        self.text_entry = tk.Entry(
            rec_box,
            textvariable=self.text_entry_var,
            bg="#27272a",
            fg="#f4f4f5",
            insertbackground="#f4f4f5",
            relief="flat",
        )

        btn_strip = tk.Frame(rec_box, bg="#18181b")
        btn_strip.pack(fill="x")

        self.record_btn = tk.Button(
            btn_strip,
            text="● Record Keyboard Combo",
            bg="#2563eb",
            fg="#ffffff",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=5,
            command=self.toggle_recording,
        )
        self.record_btn.pack(side="left", padx=(0, 8))

        tk.Button(
            btn_strip,
            text="Clear",
            bg="#27272a",
            fg="#e4e4e7",
            relief="flat",
            padx=10,
            pady=5,
            command=self.clear_recording,
        ).pack(side="left")

        # Row 7: Global Right-Stick Scroll Sensitivity Slider
        scroll_box = tk.Frame(container, bg="#18181b", highlightbackground="#27272a", highlightthickness=1, padx=12, pady=8)
        scroll_box.pack(fill="x", pady=(4, 8))

        current_speed = self.theme_mgr.theme.get("controls", {}).get("right_stick_scroll_speed", 1.4)
        self.scroll_speed_var = tk.DoubleVar(value=current_speed)
        self.scroll_lbl = tk.Label(
            scroll_box,
            text=f"Right-Stick Scroll Sensitivity: {current_speed:.1f}x",
            bg="#18181b",
            fg="#e4e4e7",
            font=("Segoe UI", 9, "bold"),
        )
        self.scroll_lbl.pack(anchor="w")

        tk.Scale(
            scroll_box,
            from_=0.3,
            to=4.0,
            resolution=0.1,
            orient="horizontal",
            variable=self.scroll_speed_var,
            bg="#18181b",
            fg="#a1a1aa",
            troughcolor="#27272a",
            highlightthickness=0,
            showvalue=False,
            command=lambda val: self.scroll_lbl.config(text=f"Right-Stick Scroll Sensitivity: {float(val):.1f}x"),
        ).pack(fill="x")

        # Bottom Save Bar
        footer = ttk.Frame(container)
        footer.pack(fill="x", side="bottom", pady=(6, 0))
        tk.Button(
            footer,
            text="Save & Hot-Reload",
            bg="#16a34a",
            fg="#ffffff",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=16,
            pady=6,
            command=self.save_slot,
        ).pack(side="right")

        self.win.bind("<KeyPress>", self.on_key_press)
        self.win.bind("<KeyRelease>", self.on_key_release)

        self.refresh_profile_list()

    def refresh_profile_list(self, select_name: str | None = None):
        names = [p["name"] for p in self.profile_mgr.data.get("profiles", [])]
        self.profile_combo["values"] = names
        if select_name and select_name in names:
            self.profile_var.set(select_name)
        elif names:
            self.profile_var.set(names[0])
        self.on_profile_selected()

    def get_current_profile(self) -> dict | None:
        target = self.profile_var.get()
        for p in self.profile_mgr.data.get("profiles", []):
            if p["name"] == target:
                return p
        return None

    def parse_slot(self) -> tuple[str, str]:
        raw = self.slot_var.get()
        if raw.startswith("LB + "):
            return "LAYER_1", raw.split(" ")[2]
        elif raw.startswith("RB + "):
            return "LAYER_2", raw.split(" ")[2]
        elif raw.startswith("Button "):
            return "buttons", raw.split(" ")[1]
        return "LAYER_1", "N"

    def on_profile_selected(self):
        prof = self.get_current_profile()
        if not prof:
            return
        self.keywords_var.set(", ".join(prof.get("match_keywords", [])))
        self.load_slot_details()

    def load_slot_details(self):
        self.stop_recording()
        prof = self.get_current_profile()
        if not prof:
            return
        group, key = self.parse_slot()
        if group == "LAYER_2":
            spec = self.profile_mgr.data.get("shared_layers", {}).get("LAYER_2", {}).get(key, {})
        else:
            spec = prof.get(group, {}).get(key, {})

        self.label_var.set(spec.get("label", ""))
        self.type_var.set(spec.get("type", "hotkey"))
        self.recorded_keys = list(spec.get("keys", []))
        self.text_entry_var.set(spec.get("value", ""))
        self.refresh_recorder_ui()

    def refresh_recorder_ui(self):
        if self.type_var.get() == "text":
            self.rec_status_lbl.config(text="Text Snippet to Type:")
            self.record_btn.pack_forget()
            self.text_entry.pack(fill="x", ipady=4, pady=(0, 8))
        else:
            self.text_entry.pack_forget()
            if not self.record_btn.winfo_ismapped():
                self.record_btn.pack(side="left", padx=(0, 8))
            combo_str = " + ".join(k.upper() for k in self.recorded_keys) if self.recorded_keys else "—"
            prefix = "PRESS KEYS NOW: " if self.recording else "Mapped Keys: "
            self.rec_status_lbl.config(
                text=f"{prefix}{combo_str}",
                fg="#f59e0b" if self.recording else "#38bdf8",
            )

    def toggle_recording(self):
        if self.recording:
            self.stop_recording()
        else:
            self.recording = True
            self.recorded_keys = []
            self.active_held.clear()
            self.record_btn.config(text="■ Stop Recording", bg="#dc2626")
            self.refresh_recorder_ui()

    def stop_recording(self):
        self.recording = False
        self.active_held.clear()
        if self.win and self.win.winfo_exists():
            self.record_btn.config(text="● Record Keyboard Combo", bg="#2563eb")
            self.refresh_recorder_ui()

    def clear_recording(self):
        self.recorded_keys = []
        self.text_entry_var.set("")
        self.refresh_recorder_ui()

    def normalize_tk_event(self, event) -> str | None:
        if event.keysym in TK_KEYSYM_MAP:
            return TK_KEYSYM_MAP[event.keysym]
        if len(event.keysym) == 1:
            return event.keysym.lower()
        if event.keysym.startswith("F") and event.keysym[1:].isdigit():
            return event.keysym.lower()
        return None

    def on_key_press(self, event):
        if not self.recording:
            return "break"
        norm = self.normalize_tk_event(event)
        if norm and norm not in self.recorded_keys:
            self.recorded_keys.append(norm)
        if norm:
            self.active_held.add(norm)
        self.refresh_recorder_ui()
        return "break"

    def on_key_release(self, event):
        if not self.recording:
            return "break"
        norm = self.normalize_tk_event(event)
        if norm and norm in self.active_held:
            self.active_held.remove(norm)
        if not self.active_held and self.recorded_keys:
            self.stop_recording()
        return "break"

    def create_new_profile_dialog(self):
        dlg = tk.Toplevel(self.win)
        dlg.title("New Profile")
        dlg.geometry("300x130")
        dlg.configure(bg="#18181b")
        tk.Label(dlg, text="Profile Name (e.g. Figma, Terminal):", bg="#18181b", fg="#f4f4f5").pack(pady=(12, 4))
        name_var = tk.StringVar()
        tk.Entry(dlg, textvariable=name_var, bg="#27272a", fg="#f4f4f5", relief="flat").pack(pady=4, ipady=3)

        def confirm():
            name = name_var.get().strip()
            if not name:
                return
            new_prof = {
                "name": name,
                "match_keywords": [name.lower()],
                "accent": "#ec4899",
                "buttons": {},
                "LAYER_1": {},
            }
            self.profile_mgr.data["profiles"].insert(0, new_prof)
            self.profile_mgr.save()
            self.refresh_profile_list(select_name=name)
            dlg.destroy()

        tk.Button(dlg, text="Create", bg="#2563eb", fg="#fff", relief="flat", padx=12, command=confirm).pack(pady=8)

    def save_slot(self):
        self.stop_recording()
        prof = self.get_current_profile()
        if not prof:
            return

        if prof["name"].lower() != "default":
            kws = [k.strip().lower() for k in self.keywords_var.get().split(",") if k.strip()]
            prof["match_keywords"] = kws

        group, key = self.parse_slot()
        label = self.label_var.get().strip()
        action_type = self.type_var.get()

        if group == "LAYER_2":
            target_dict = self.profile_mgr.data.setdefault("shared_layers", {}).setdefault("LAYER_2", {})
        else:
            target_dict = prof.setdefault(group, {})

        if not label and not self.recorded_keys and not self.text_entry_var.get().strip():
            target_dict.pop(key, None)
        else:
            if action_type == "text":
                target_dict[key] = {
                    "label": label or "Snippet",
                    "type": "text",
                    "value": self.text_entry_var.get(),
                }
            else:
                target_dict[key] = {
                    "label": label or "+".join(self.recorded_keys).upper(),
                    "type": "hotkey",
                    "keys": self.recorded_keys,
                }

        # Persist Right-Stick scroll sensitivity into hud_theme.json
        self.theme_mgr.theme.setdefault("controls", {})["right_stick_scroll_speed"] = round(
            float(self.scroll_speed_var.get()), 2
        )
        self.theme_mgr.save()

        self.profile_mgr.save()
        self.on_saved()
        messagebox.showinfo("Saved", f"Updated '{prof['name']}' & saved settings!", parent=self.win)


class RadialHUD:
    def __init__(self, root: tk.Tk, theme_mgr: ThemeManager):
        self.root = root
        self.theme_mgr = theme_mgr
        self.visible = False
        self.last_render_key = None
        self.cursor_id = None
        self.wheel_cx = 220
        self.wheel_cy = 195
        self.applied_theme_version = -1

        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=TRANS_KEY)

        self.canvas = tk.Canvas(self.root, bg=TRANS_KEY, highlightthickness=0)
        self.canvas.pack()
        self.apply_window_geometry()
        make_window_no_activate(self.root)
        self.hide()

    def apply_window_geometry(self):
        t = self.theme_mgr.theme
        g = t["geometry"]
        outer_r = g["outer_radius"]
        halo = g["halo_padding"]
        pill_w = g["pill_width"]
        pill_h = g["pill_height"]
        pill_gap = g["pill_gap"]
        pill_margin = g["pill_top_margin"]

        wheel_diam = (outer_r + halo) * 2
        pills_total_w = 4 * pill_w + 3 * pill_gap
        hud_w = max(wheel_diam + 24, pills_total_w + 24)
        hud_h = wheel_diam + pill_margin + pill_h + 24

        self.wheel_cx = hud_w // 2
        self.wheel_cy = outer_r + halo + 12

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{hud_w}x{hud_h}+{(sw - hud_w)//2}+{(sh - hud_h)//2}")
        self.canvas.config(width=hud_w, height=hud_h)
        self.applied_theme_version = self.theme_mgr.version

    def draw_pill(self, x: int, y: int, w: int, h: int, fill: str, outline: str):
        r = h // 2
        self.canvas.create_arc(x, y, x + h, y + h, start=90, extent=180, fill=fill, outline=outline)
        self.canvas.create_arc(x + w - h, y, x + w, y + h, start=270, extent=180, fill=fill, outline=outline)
        self.canvas.create_rectangle(x + r, y, x + w - r, y + h, fill=fill, outline="")
        self.canvas.create_line(x + r, y, x + w - r, y, fill=outline)
        self.canvas.create_line(x + r, y + h, x + w - r, y + h, fill=outline)

    def show(
        self,
        profile_name: str,
        accent: str,
        layer: str,
        layer_actions: dict,
        button_actions: dict,
        selected_wedge: str | None,
        stick_xy: tuple[float, float],
        config_version: int,
    ):
        self.theme_mgr.reload_if_changed()
        if self.applied_theme_version != self.theme_mgr.version:
            self.apply_window_geometry()

        if not self.visible:
            self.root.deiconify()
            self.visible = True

        render_key = (profile_name, layer, selected_wedge, self.theme_mgr.version, config_version)
        if render_key != self.last_render_key:
            self.last_render_key = render_key
            self.redraw_static_layers(profile_name, accent, layer, layer_actions, button_actions, selected_wedge)

        self.update_stick_cursor(accent, layer, stick_xy)

    def redraw_static_layers(
        self,
        profile_name: str,
        accent: str,
        layer: str,
        layer_actions: dict,
        button_actions: dict,
        selected_wedge: str | None,
    ):
        self.canvas.delete("all")
        self.cursor_id = None

        t = self.theme_mgr.theme
        g = t["geometry"]
        c = t["colors"]
        typo = t["typography"]

        outer_r = g["outer_radius"]
        inner_r = g["inner_radius"]
        halo = g["halo_padding"]
        ring_accent = accent if layer == "LAYER_1" else c["layer_2_accent"]
        font_family = typo["font_family"]

        if halo > 0:
            self.canvas.create_oval(
                self.wheel_cx - outer_r - halo,
                self.wheel_cy - outer_r - halo,
                self.wheel_cx + outer_r + halo,
                self.wheel_cy + outer_r + halo,
                fill=c["outer_halo"],
                outline="",
            )

        for idx, direction in enumerate(WEDGES):
            start_angle = idx * 45 - 22.5
            is_active = direction == selected_wedge
            fill_color = ring_accent if is_active else c["wedge_bg"]
            text_color = c["text_active"] if is_active else c["text_default"]

            self.canvas.create_arc(
                self.wheel_cx - outer_r,
                self.wheel_cy - outer_r,
                self.wheel_cx + outer_r,
                self.wheel_cy + outer_r,
                start=start_angle,
                extent=45,
                fill=fill_color,
                outline=c["wedge_border"],
                width=g["wedge_border_width"],
            )

            rad = math.radians(idx * 45)
            label_r = (outer_r + inner_r) * 0.54
            lx = self.wheel_cx + label_r * math.cos(rad)
            ly = self.wheel_cy - label_r * math.sin(rad)

            action_label = layer_actions.get(direction, {}).get("label", "—")
            self.canvas.create_text(
                lx,
                ly,
                text=action_label,
                fill=text_color,
                font=(font_family, typo["wedge_font_size"], "bold" if is_active else "normal"),
                width=int((outer_r - inner_r) * 0.62),
                justify="center",
            )

        self.canvas.create_oval(
            self.wheel_cx - inner_r,
            self.wheel_cy - inner_r,
            self.wheel_cx + inner_r,
            self.wheel_cy + inner_r,
            fill=c["hub_bg"],
            outline=ring_accent,
            width=2,
        )
        hub_top = profile_name.upper() if layer == "LAYER_1" else "MEDIA"
        hub_bottom = selected_wedge if selected_wedge else "CANCEL"
        self.canvas.create_text(
            self.wheel_cx,
            self.wheel_cy - 10,
            text=hub_top,
            fill=c["text_muted"],
            font=(font_family, typo["hub_title_size"], "bold"),
        )
        self.canvas.create_text(
            self.wheel_cx,
            self.wheel_cy + 8,
            text=hub_bottom,
            fill=ring_accent if selected_wedge else c["text_muted"],
            font=(font_family, typo["hub_direction_size"], "bold"),
        )

        pill_w = g["pill_width"]
        pill_h = g["pill_height"]
        gap = g["pill_gap"]
        total_w = 4 * pill_w + 3 * gap
        start_x = self.wheel_cx - (total_w // 2)
        pill_y = self.wheel_cy + outer_r + halo + g["pill_top_margin"]

        for idx, btn_name in enumerate(["A", "B", "X", "Y"]):
            px = start_x + idx * (pill_w + gap)
            self.draw_pill(px, pill_y, pill_w, pill_h, fill=c["pill_bg"], outline=c["pill_border"])

            badge_x = px + 14
            badge_y = pill_y + pill_h // 2
            badge_color = c["face_badges"].get(btn_name, "#a1a1aa")
            self.canvas.create_oval(
                badge_x - 8, badge_y - 8, badge_x + 8, badge_y + 8, fill=badge_color, outline=""
            )
            self.canvas.create_text(
                badge_x,
                badge_y,
                text=btn_name,
                fill=c["text_active"],
                font=(font_family, typo["pill_font_size"], "bold"),
            )

            btn_label = button_actions.get(btn_name, {}).get("label", "—")
            self.canvas.create_text(
                px + 26 + (pill_w - 32) // 2,
                badge_y,
                text=btn_label,
                fill=c["pill_text"],
                font=(font_family, typo["pill_font_size"], "bold"),
                width=pill_w - 32,
            )

    def update_stick_cursor(self, accent: str, layer: str, stick_xy: tuple[float, float]):
        t = self.theme_mgr.theme
        if not t["cursor"].get("show_stick_cursor", True):
            return
        inner_r = t["geometry"]["inner_radius"]
        r = t["cursor"].get("cursor_radius", 4)
        ring_accent = accent if layer == "LAYER_1" else t["colors"]["layer_2_accent"]

        travel = max(inner_r - r - 6, 8)
        cx = self.wheel_cx + stick_xy[0] * travel
        cy = self.wheel_cy + stick_xy[1] * travel

        if self.cursor_id is None:
            self.cursor_id = self.canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r, fill=ring_accent, outline=""
            )
        else:
            self.canvas.coords(self.cursor_id, cx - r, cy - r, cx + r, cy + r)

    def hide(self):
        if self.visible:
            self.root.withdraw()
            self.visible = False
            self.last_render_key = None
            self.cursor_id = None


def create_tray_image(color: str) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((6, 6, 58, 58), fill="#18181b", outline=color, width=6)
    draw.ellipse((22, 22, 42, 42), fill=color)
    return img


class RadialDeckProductionApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.joy: pygame.joystick.Joystick | None = None
        self.theme_mgr = ThemeManager()
        self.hud = RadialHUD(root, self.theme_mgr)
        self.toast = ModeToastHUD(root, self.theme_mgr)
        self.profiles = ProfileManager()
        self.editor = ProfileEditorWindow(root, self.profiles, self.theme_mgr, self.on_editor_saved)

        self.active_profile = self.profiles.match_profile("")
        self.active_layer: str | None = None
        self.selected_wedge: str | None = None
        self.prev_buttons: set[int] = set()
        self.last_window_check = 0.0
        self.last_reconnect_check = 0.0
        self.scroll_accumulator = 0.0
        self.locked = False
        self.lock_combo_active = False
        self.start_solo_candidate = False
        self.running = True
        self.tray_icon: pystray.Icon | None = None
        self.last_tray_status = None

        self.connect_controller()

    def on_editor_saved(self):
        title = get_active_window_title()
        self.active_profile = self.profiles.match_profile(title)
        self.update_tray_status()

    def connect_controller(self) -> bool:
        try:
            pygame.joystick.quit()
            pygame.joystick.init()
            if pygame.joystick.get_count() > 0:
                self.joy = pygame.joystick.Joystick(0)
                self.joy.init()
                print(f"[USB] Connected: {self.joy.get_name()}")
                self.update_tray_status()
                if self.theme_mgr.theme["notifications"].get("show_mode_toast", True):
                    self.toast.show_toast(
                        "CONTROLLER CONNECTED",
                        f"Deck Armed • Profile: {self.active_profile['name']}",
                        "#22c55e",
                    )
                return True
        except Exception:
            pass
        self.joy = None
        self.update_tray_status()
        return False

    def update_tray_status(self):
        if not self.tray_icon:
            return
        if self.joy is None:
            status = ("disconnected", "#71717a", "Radial Deck (No Controller)")
        elif self.locked:
            status = ("locked", "#f59e0b", "Radial Deck (Gaming Mode / Locked)")
        else:
            status = ("armed", "#22c55e", f"Radial Deck ({self.active_profile['name']})")

        if status != self.last_tray_status:
            self.last_tray_status = status
            self.tray_icon.icon = create_tray_image(status[1])
            self.tray_icon.title = status[2]

    def pulse_rumble(self, low: float, high: float, duration_ms: int):
        if not self.joy:
            return
        try:
            self.joy.rumble(low, high, duration_ms)
        except Exception:
            pass

    def toggle_lock(self):
        self.locked = not self.locked
        show_toast = self.theme_mgr.theme["notifications"].get("show_mode_toast", True)
        if self.locked:
            self.active_layer = None
            self.selected_wedge = None
            self.hud.hide()
            print("[STATE] LOCKED (Gaming Mode)")
            self.pulse_rumble(0.7, 0.7, 300)
            if show_toast:
                self.toast.show_toast(
                    "GAMING MODE (LOCKED)",
                    "Shortcuts disabled • Press BACK + START to resume",
                    "#f59e0b",
                )
        else:
            print("[STATE] ARMED (Deck Active)")
            self.pulse_rumble(0.4, 0.4, 85)
            self.root.after(140, lambda: self.pulse_rumble(0.4, 0.4, 85))
            if show_toast:
                self.toast.show_toast(
                    "DECK ARMED (ACTIVE)",
                    f"Active Profile: {self.active_profile['name']}",
                    "#22c55e",
                )
        self.update_tray_status()

    def trigger_wedge(self, profile: dict, layer: str, wedge: str):
        spec = self.profiles.get_layer_actions(profile, layer).get(wedge)
        if not spec:
            return
        print(f"[EXEC] [{profile['name']}] {layer} | {wedge} -> {spec['label']}")
        execute_action(spec)
        self.pulse_rumble(0.35, 0.35, 70)

    def trigger_face_button(self, profile: dict, btn_name: str):
        spec = self.profiles.get_button_actions(profile).get(btn_name)
        if not spec:
            return
        print(f"[QUICK] [{profile['name']}] {btn_name} -> {spec['label']}")
        execute_action(spec)
        self.pulse_rumble(0.25, 0.25, 45)

    def handle_right_stick_scroll(self, rx: float, ry: float):
        if abs(ry) > 0.0:
            scroll_mult = self.theme_mgr.theme.get("controls", {}).get("right_stick_scroll_speed", 1.4)
            speed = math.copysign(ry * ry, ry) * scroll_mult
            self.scroll_accumulator -= speed
            steps = int(self.scroll_accumulator)
            if steps != 0:
                mouse.scroll(0, steps)
                self.scroll_accumulator -= steps
        else:
            self.scroll_accumulator = 0.0

    def tick(self):
        if not self.running:
            return

        now = time.monotonic()

        # 1. USB Hot-Plug Recovery
        if self.joy is None:
            if (now - self.last_reconnect_check) > 2.0:
                self.last_reconnect_check = now
                self.connect_controller()
            self.root.after(200, self.tick)
            return

        deadzone = self.theme_mgr.theme.get("controls", {}).get("deadzone", 0.20)

        try:
            pygame.event.pump()
            if pygame.joystick.get_count() == 0:
                raise RuntimeError("Controller disconnected")

            lx, ly = apply_radial_deadzone(self.joy.get_axis(0), self.joy.get_axis(1), deadzone)
            rx, ry = apply_radial_deadzone(self.joy.get_axis(2), self.joy.get_axis(3), deadzone)
            pressed = {i for i in range(self.joy.get_numbuttons()) if self.joy.get_button(i)}
        except Exception:
            print("[USB] Controller unplugged — waiting for reconnect...")
            self.joy = None
            self.active_layer = None
            self.selected_wedge = None
            self.hud.hide()
            self.update_tray_status()
            if self.theme_mgr.theme["notifications"].get("show_mode_toast", True):
                self.toast.show_toast("CONTROLLER DISCONNECTED", "Waiting for USB reconnect...", "#71717a")
            self.root.after(200, self.tick)
            return

        # 2. Active Window Context Check
        if not self.locked and self.active_layer is None and (now - self.last_window_check) > 0.30:
            self.last_window_check = now
            title = get_active_window_title()
            new_profile = self.profiles.match_profile(title)
            if new_profile.get("name") != self.active_profile.get("name"):
                self.active_profile = new_profile
                self.update_tray_status()
                print(f"[PROFILE] Switched -> {self.active_profile['name']}")
                if self.theme_mgr.theme["notifications"].get("show_profile_toast", True):
                    self.toast.show_toast(
                        f"PROFILE: {self.active_profile['name'].upper()}",
                        "Context-aware shortcuts active",
                        self.active_profile.get("accent", "#38bdf8"),
                    )

        just_pressed = pressed - self.prev_buttons
        just_released = self.prev_buttons - pressed
        self.prev_buttons = pressed

        # 3. Safety Lock Combo (BACK 6 + START 7) vs Solo START Tap (Open Editor)
        if 6 in pressed and 7 in pressed:
            self.start_solo_candidate = False
            if not self.lock_combo_active:
                self.lock_combo_active = True
                self.toggle_lock()
            self.root.after(16, self.tick)
            return
        elif 6 not in pressed and 7 not in pressed:
            self.lock_combo_active = False

        # Track solo START (7) press/release when BACK (6) is not held
        if 7 in just_pressed and 6 not in pressed:
            self.start_solo_candidate = True
        if 6 in pressed:
            self.start_solo_candidate = False
        if 7 in just_released and self.start_solo_candidate:
            self.start_solo_candidate = False
            self.pulse_rumble(0.25, 0.25, 45)
            self.editor.open()

        if self.locked:
            self.root.after(32, self.tick)
            return

        # 4. Right-Stick Analog Scrolling
        self.handle_right_stick_scroll(rx, ry)

        # 5. Hysteresis Compass & Radial State Machine
        wedge = get_compass_wedge_hysteresis(lx, ly, self.selected_wedge)

        if 4 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_1"
        elif 5 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_2"

        if self.active_layer is not None:
            self.selected_wedge = wedge
            self.hud.show(
                self.active_profile["name"],
                self.active_profile.get("accent", "#38bdf8"),
                self.active_layer,
                self.profiles.get_layer_actions(self.active_profile, self.active_layer),
                self.profiles.get_button_actions(self.active_profile),
                self.selected_wedge,
                (lx, ly),
                self.profiles.version,
            )

            if 0 in just_pressed and self.selected_wedge is not None:
                self.trigger_wedge(self.active_profile, self.active_layer, self.selected_wedge)
        else:
            for btn_idx in just_pressed:
                if btn_idx in FACE_BUTTON_INDEX:
                    self.trigger_face_button(self.active_profile, FACE_BUTTON_INDEX[btn_idx])

        if (4 in just_released and self.active_layer == "LAYER_1") or (
            5 in just_released and self.active_layer == "LAYER_2"
        ):
            chosen_profile = self.active_profile
            chosen_layer = self.active_layer
            chosen_wedge = self.selected_wedge
            self.active_layer = None
            self.selected_wedge = None
            self.hud.hide()

            if chosen_wedge is not None:
                self.root.after(15, lambda: self.trigger_wedge(chosen_profile, chosen_layer, chosen_wedge))

        self.root.after(16, self.tick)

    def shutdown(self):
        self.running = False
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.after(0, self.root.destroy)


def start_tray(app: RadialDeckProductionApp):
    menu = pystray.Menu(
        pystray.MenuItem("Configure Profiles & Shortcuts...", lambda icon, item: app.root.after(0, app.editor.open)),
        pystray.MenuItem("Pause / Resume Deck", lambda icon, item: app.root.after(0, app.toggle_lock)),
        pystray.MenuItem(
            "Reload Configs",
            lambda icon, item: app.root.after(
                0, lambda: (app.profiles.reload_if_changed(), app.theme_mgr.reload_if_changed())
            ),
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", lambda icon, item: app.shutdown()),
    )
    icon = pystray.Icon("radial_deck", create_tray_image("#71717a"), "Radial Deck", menu)
    app.tray_icon = icon
    app.update_tray_status()
    icon.run()


def main():
    pygame.init()
    pygame.joystick.init()

    root = tk.Tk()
    app = RadialDeckProductionApp(root)

    tray_thread = threading.Thread(target=start_tray, args=(app,), daemon=True)
    tray_thread.start()

    root.after(16, app.tick)
    print("Radial Deck running. Press START on controller or right-click tray icon to configure.")

    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.shutdown()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()