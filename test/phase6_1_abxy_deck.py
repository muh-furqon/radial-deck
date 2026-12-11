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

# Your verified button mapping
FACE_BUTTON_INDEX = {
    0: "A",
    1: "B",
    2: "Y",
    3: "X",
}

FACE_BADGE_COLORS = {
    "A": "#22c55e",  # Green
    "B": "#ef4444",  # Red
    "X": "#3b82f6",  # Blue
    "Y": "#eab308",  # Yellow
}

HUD_WIDTH = 440
HUD_HEIGHT = 445
WHEEL_CX = HUD_WIDTH // 2
WHEEL_CY = 195
OUTER_RADIUS = 176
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
                print(f"[CONFIG] Reloaded {self.path}")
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
        self.root.geometry(f"{HUD_WIDTH}x{HUD_HEIGHT}+{(sw - HUD_WIDTH)//2}+{(sh - HUD_HEIGHT)//2}")

        self.canvas = tk.Canvas(
            self.root, width=HUD_WIDTH, height=HUD_HEIGHT, bg=TRANS_KEY, highlightthickness=0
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
    ):
        if not self.visible:
            self.root.deiconify()
            self.visible = True

        render_key = (profile_name, layer, selected_wedge)
        if render_key == self.last_render_key:
            return
        self.last_render_key = render_key

        self.canvas.delete("all")
        ring_accent = accent if layer == "LAYER_1" else "#a78bfa"

        # 1. Draw 8 radial wedges
        for idx, direction in enumerate(WEDGES):
            start_angle = idx * 45 - 22.5
            is_active = direction == selected_wedge
            fill_color = ring_accent if is_active else "#18181b"
            text_color = "#09090b" if is_active else "#f4f4f5"

            self.canvas.create_arc(
                WHEEL_CX - OUTER_RADIUS,
                WHEEL_CY - OUTER_RADIUS,
                WHEEL_CX + OUTER_RADIUS,
                WHEEL_CY + OUTER_RADIUS,
                start=start_angle,
                extent=45,
                fill=fill_color,
                outline="#27272a",
                width=2,
            )

            rad = math.radians(idx * 45)
            label_r = (OUTER_RADIUS + INNER_RADIUS) * 0.54
            lx = WHEEL_CX + label_r * math.cos(rad)
            ly = WHEEL_CY - label_r * math.sin(rad)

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

        # 2. Center hub
        self.canvas.create_oval(
            WHEEL_CX - INNER_RADIUS,
            WHEEL_CY - INNER_RADIUS,
            WHEEL_CX + INNER_RADIUS,
            WHEEL_CY + INNER_RADIUS,
            fill="#09090b",
            outline=ring_accent,
            width=2,
        )
        hub_top = profile_name.upper() if layer == "LAYER_1" else "MEDIA"
        hub_bottom = selected_wedge if selected_wedge else "CANCEL"
        self.canvas.create_text(WHEEL_CX, WHEEL_CY - 9, text=hub_top, fill="#a1a1aa", font=("Segoe UI", 7, "bold"))
        self.canvas.create_text(
            WHEEL_CX,
            WHEEL_CY + 8,
            text=hub_bottom,
            fill=ring_accent if selected_wedge else "#71717a",
            font=("Segoe UI", 9, "bold"),
        )

        # 3. Bottom 4-pill ABXY Quick-Action Legend
        pill_w = 100
        pill_h = 26
        gap = 8
        total_w = 4 * pill_w + 3 * gap
        start_x = (HUD_WIDTH - total_w) // 2
        pill_y = WHEEL_CY + OUTER_RADIUS + 20

        for idx, btn_name in enumerate(["A", "B", "X", "Y"]):
            px = start_x + idx * (pill_w + gap)
            self.draw_pill(px, pill_y, pill_w, pill_h, fill="#18181b", outline="#3f3f46")

            # Colored face-button badge dot
            badge_x = px + 14
            badge_y = pill_y + pill_h // 2
            self.canvas.create_oval(
                badge_x - 8,
                badge_y - 8,
                badge_x + 8,
                badge_y + 8,
                fill=FACE_BADGE_COLORS[btn_name],
                outline="",
            )
            self.canvas.create_text(
                badge_x, badge_y, text=btn_name, fill="#09090b", font=("Segoe UI", 8, "bold")
            )

            btn_label = button_actions.get(btn_name, {}).get("label", "—")
            self.canvas.create_text(
                px + 60,
                badge_y,
                text=btn_label,
                fill="#e4e4e7",
                font=("Segoe UI", 8, "bold"),
                width=64,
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
        self.locked = False
        self.lock_combo_active = False

    def pulse_rumble(self, low: float, high: float, duration_ms: int):
        try:
            self.joy.rumble(low, high, duration_ms)
        except Exception:
            pass

    def toggle_lock(self):
        self.locked = not self.locked
        if self.locked:
            self.active_layer = None
            self.selected_wedge = None
            self.hud.hide()
            print("[STATE] LOCKED (Gaming Mode) - Press BACK + START to unlock")
            self.pulse_rumble(0.7, 0.7, 320)
        else:
            print("[STATE] ARMED (Deck Active)")
            self.pulse_rumble(0.4, 0.4, 90)
            self.root.after(150, lambda: self.pulse_rumble(0.4, 0.4, 90))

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

    def tick(self):
        now = time.monotonic()
        if not self.locked and self.active_layer is None and (now - self.last_window_check) > 0.30:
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

        # 1. Check BACK (6) + START (7) safety lock combo
        if 6 in pressed and 7 in pressed:
            if not self.lock_combo_active:
                self.lock_combo_active = True
                self.toggle_lock()
            self.root.after(16, self.tick)
            return
        elif 6 not in pressed and 7 not in pressed:
            self.lock_combo_active = False

        if self.locked:
            self.root.after(16, self.tick)
            return

        wedge = get_compass_wedge(lx, ly)

        # 2. Layer activation via bumpers
        if 4 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_1"
        elif 5 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_2"

        # 3. Active Radial HUD mode vs Standalone ABXY mode
        if self.active_layer is not None:
            self.selected_wedge = wedge
            self.hud.show(
                self.active_profile["name"],
                self.active_profile.get("accent", "#38bdf8"),
                self.active_layer,
                self.profiles.get_layer_actions(self.active_profile, self.active_layer),
                self.profiles.get_button_actions(self.active_profile),
                self.selected_wedge,
            )

            # Tap A while holding bumper = quick-confirm radial wedge
            if 0 in just_pressed and self.selected_wedge is not None:
                self.trigger_wedge(self.active_profile, self.active_layer, self.selected_wedge)
        else:
            # No bumper held -> face buttons fire context-aware quick-actions
            for btn_idx in just_pressed:
                if btn_idx in FACE_BUTTON_INDEX:
                    self.trigger_face_button(self.active_profile, FACE_BUTTON_INDEX[btn_idx])

        # 4. Release bumper to fire selected wedge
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


def main():
    pygame.init()
    pygame.joystick.init()

    if pygame.joystick.get_count() == 0:
        print("No controller detected.")
        return

    joy = pygame.joystick.Joystick(0)
    joy.init()
    print(f"Phase 6.1 Deck active on: {joy.get_name()}")
    print("Tip: Press BACK + START together anytime to toggle Gaming/Lock mode.")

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