import ctypes
import json
import math
import os
import platform
import subprocess
import time
import tkinter as tk
import pygame
from pynput.keyboard import Controller as KeyboardController, Key

DEADZONE = 0.20
WEDGES = ["E", "NE", "N", "NW", "W", "SW", "S", "SE"]
CONFIG_PATH = "profiles.json"

HUD_SIZE = 390
CENTER = HUD_SIZE // 2
OUTER_RADIUS = 178
INNER_RADIUS = 52
TRANS_KEY = "#010203"

keyboard = KeyboardController()

SPECIAL_KEYS = {
    "ctrl": Key.ctrl,
    "shift": Key.shift,
    "alt": Key.alt,
    "cmd": Key.cmd,
    "win": Key.cmd,
    "tab": Key.tab,
    "enter": Key.enter,
    "esc": Key.esc,
    "space": Key.space,
    "left": Key.left,
    "right": Key.right,
    "up": Key.up,
    "down": Key.down,
    "pageup": Key.page_up,
    "pagedown": Key.page_down,
    "print_screen": Key.print_screen,
    "media_volume_up": Key.media_volume_up,
    "media_volume_down": Key.media_volume_down,
    "media_volume_mute": Key.media_volume_mute,
    "media_next": Key.media_next,
    "media_previous": Key.media_previous,
    "media_play_pause": Key.media_play_pause,
}


def resolve_key(name: str):
    lower = name.lower()
    return SPECIAL_KEYS.get(lower, name)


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


class ProfileManager:
    def __init__(self, path: str = CONFIG_PATH):
        self.path = path
        self.last_mtime = 0.0
        self.data = {"profiles": [], "shared_layers": {}}
        self.reload_if_changed()

    def reload_if_changed(self):
        try:
            mtime = os.path.getmtime(self.path)
            if mtime != self.last_mtime:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                self.last_mtime = mtime
                print(f"[CONFIG] Loaded {self.path}")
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


def apply_radial_deadzone(x: float, y: float, deadzone: float = DEADZONE) -> tuple[float, float]:
    magnitude = math.hypot(x, y)
    if magnitude < deadzone:
        return 0.0, 0.0
    normalized_mag = min((magnitude - deadzone) / (1.0 - deadzone), 1.0)
    scale = normalized_mag / magnitude
    return x * scale, y * scale


def get_compass_wedge(x: float, y: float) -> str | None:
    if x == 0.0 and y == 0.0:
        return None
    angle_deg = math.degrees(math.atan2(-y, x)) % 360
    sector = int(((angle_deg + 22.5) % 360) // 45)
    return WEDGES[sector]


class RadialHUD:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.visible = False
        self.last_render_key = None

        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=TRANS_KEY)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{HUD_SIZE}x{HUD_SIZE}+{(sw - HUD_SIZE)//2}+{(sh - HUD_SIZE)//2}")

        self.canvas = tk.Canvas(
            self.root, width=HUD_SIZE, height=HUD_SIZE, bg=TRANS_KEY, highlightthickness=0
        )
        self.canvas.pack()

        if platform.system() == "Windows":
            self.root.attributes("-transparentcolor", TRANS_KEY)
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style | 0x08000080)
        else:
            self.root.attributes("-alpha", 0.92)

        self.hide()

    def show(self, profile_name: str, accent: str, layer: str, layer_actions: dict, selected_wedge: str | None):
        if not self.visible:
            self.root.deiconify()
            self.visible = True

        render_key = (profile_name, layer, selected_wedge)
        if render_key == self.last_render_key:
            return
        self.last_render_key = render_key

        self.canvas.delete("all")
        ring_accent = accent if layer == "LAYER_1" else "#a78bfa"

        for idx, direction in enumerate(WEDGES):
            start_angle = idx * 45 - 22.5
            is_active = direction == selected_wedge
            fill_color = ring_accent if is_active else "#18181b"
            text_color = "#09090b" if is_active else "#f4f4f5"

            self.canvas.create_arc(
                CENTER - OUTER_RADIUS,
                CENTER - OUTER_RADIUS,
                CENTER + OUTER_RADIUS,
                CENTER + OUTER_RADIUS,
                start=start_angle,
                extent=45,
                fill=fill_color,
                outline="#27272a",
                width=2,
            )

            rad = math.radians(idx * 45)
            label_r = (OUTER_RADIUS + INNER_RADIUS) * 0.54
            lx = CENTER + label_r * math.cos(rad)
            ly = CENTER - label_r * math.sin(rad)

            action_label = layer_actions.get(direction, {}).get("label", "—")
            self.canvas.create_text(
                lx,
                ly,
                text=action_label,
                fill=text_color,
                font=("Segoe UI", 9, "bold" if is_active else "normal"),
                width=74,
                justify="center",
            )

        self.canvas.create_oval(
            CENTER - INNER_RADIUS,
            CENTER - INNER_RADIUS,
            CENTER + INNER_RADIUS,
            CENTER + INNER_RADIUS,
            fill="#09090b",
            outline=ring_accent,
            width=2,
        )
        hub_top = profile_name.upper() if layer == "LAYER_1" else "MEDIA"
        hub_bottom = selected_wedge if selected_wedge else "CANCEL"
        self.canvas.create_text(CENTER, CENTER - 9, text=hub_top, fill="#a1a1aa", font=("Segoe UI", 7, "bold"))
        self.canvas.create_text(
            CENTER,
            CENTER + 8,
            text=hub_bottom,
            fill=ring_accent if selected_wedge else "#71717a",
            font=("Segoe UI", 9, "bold"),
        )

    def hide(self):
        if self.visible:
            self.root.withdraw()
            self.visible = False
            self.last_render_key = None


class ContextDeckApp:
    def __init__(self, root: tk.Tk, joy: pygame.joystick.Joystick):
        self.root = root
        self.joy = joy
        self.hud = RadialHUD(root)
        self.profiles = ProfileManager()
        self.active_profile = self.profiles.match_profile("")
        self.active_layer: str | None = None
        self.selected_wedge: str | None = None
        self.prev_buttons: set[int] = set()
        self.last_window_check = 0.0

    def trigger(self, profile: dict, layer: str, wedge: str):
        actions = self.profiles.get_layer_actions(profile, layer)
        spec = actions.get(wedge)
        if not spec:
            return
        print(f"[EXEC] [{profile['name']}] {layer} | {wedge} -> {spec['label']}")
        execute_action(spec)
        try:
            self.joy.rumble(0.35, 0.35, 75)
        except Exception:
            pass

    def tick(self):
        now = time.monotonic()
        # Poll active window every 300ms while no layer is currently open
        if self.active_layer is None and (now - self.last_window_check) > 0.30:
            self.last_window_check = now
            title = get_active_window_title()
            new_profile = self.profiles.match_profile(title)
            if new_profile.get("name") != self.active_profile.get("name"):
                self.active_profile = new_profile
                print(f"[PROFILE] Switched -> {self.active_profile['name']}")

        pygame.event.pump()
        lx, ly = apply_radial_deadzone(self.joy.get_axis(0), self.joy.get_axis(1))
        pressed = {i for i in range(self.joy.get_numbuttons()) if self.joy.get_button(i)}

        just_pressed = pressed - self.prev_buttons
        just_released = self.prev_buttons - pressed
        self.prev_buttons = pressed

        wedge = get_compass_wedge(lx, ly)

        if 4 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_1"
        elif 5 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_2"

        if self.active_layer is not None:
            self.selected_wedge = wedge
            layer_actions = self.profiles.get_layer_actions(self.active_profile, self.active_layer)
            self.hud.show(
                self.active_profile["name"],
                self.active_profile.get("accent", "#38bdf8"),
                self.active_layer,
                layer_actions,
                self.selected_wedge,
            )

            if 0 in just_pressed and self.selected_wedge is not None:
                self.trigger(self.active_profile, self.active_layer, self.selected_wedge)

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
                self.root.after(15, lambda: self.trigger(chosen_profile, chosen_layer, chosen_wedge))

        self.root.after(16, self.tick)


def main():
    pygame.init()
    pygame.joystick.init()

    if pygame.joystick.get_count() == 0:
        print("No controller detected.")
        return

    joy = pygame.joystick.Joystick(0)
    joy.init()
    print(f"Phase 5 Context Deck active on: {joy.get_name()}")

    root = tk.Tk()
    app = ContextDeckApp(root, joy)
    root.after(16, app.tick)

    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()