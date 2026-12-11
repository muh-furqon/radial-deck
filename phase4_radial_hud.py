import ctypes
import math
import platform
import time
import tkinter as tk
import pygame
from pynput.keyboard import Controller as KeyboardController, Key

DEADZONE = 0.20
WEDGES = ["E", "NE", "N", "NW", "W", "SW", "S", "SE"]
keyboard = KeyboardController()

# HUD Visual Config
HUD_SIZE = 380
CENTER = HUD_SIZE // 2
OUTER_RADIUS = 175
INNER_RADIUS = 48
TRANS_KEY = "#010203"  # Chroma-key color stripped away on Windows


def send_hotkey(*keys):
    try:
        for k in keys:
            keyboard.press(k)
        time.sleep(0.03)
    finally:
        for k in reversed(keys):
            keyboard.release(k)


ACTIONS = {
    ("LAYER_1", "N"):  ("New Tab",       lambda: send_hotkey(Key.ctrl, "t")),
    ("LAYER_1", "NE"): ("Reopen Tab",    lambda: send_hotkey(Key.ctrl, Key.shift, "t")),
    ("LAYER_1", "E"):  ("Next Tab",      lambda: send_hotkey(Key.ctrl, Key.tab)),
    ("LAYER_1", "W"):  ("Prev Tab",      lambda: send_hotkey(Key.ctrl, Key.shift, Key.tab)),
    ("LAYER_1", "S"):  ("Close Tab",     lambda: send_hotkey(Key.ctrl, "w")),
    ("LAYER_1", "SW"): ("Copy",          lambda: send_hotkey(Key.ctrl, "c")),
    ("LAYER_1", "SE"): ("Paste",         lambda: send_hotkey(Key.ctrl, "v")),
    ("LAYER_1", "NW"): ("Switch App",    lambda: send_hotkey(Key.alt, Key.tab)),

    ("LAYER_2", "N"):  ("Vol Up",        lambda: send_hotkey(Key.media_volume_up)),
    ("LAYER_2", "S"):  ("Vol Down",      lambda: send_hotkey(Key.media_volume_down)),
    ("LAYER_2", "E"):  ("Next Track",    lambda: send_hotkey(Key.media_next)),
    ("LAYER_2", "W"):  ("Prev Track",    lambda: send_hotkey(Key.media_previous)),
    ("LAYER_2", "NE"): ("Play/Pause",    lambda: send_hotkey(Key.media_play_pause)),
    ("LAYER_2", "NW"): ("Mute",          lambda: send_hotkey(Key.media_volume_mute)),
}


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
        self.last_state = (None, None)

        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=TRANS_KEY)

        # Center HUD on primary monitor
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - HUD_SIZE) // 2
        y = (sh - HUD_SIZE) // 2
        self.root.geometry(f"{HUD_SIZE}x{HUD_SIZE}+{x}+{y}")

        self.canvas = tk.Canvas(
            self.root, width=HUD_SIZE, height=HUD_SIZE, bg=TRANS_KEY, highlightthickness=0
        )
        self.canvas.pack()

        if platform.system() == "Windows":
            self.root.attributes("-transparentcolor", TRANS_KEY)
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            # WS_EX_NOACTIVATE (0x08000000) | WS_EX_TOOLWINDOW (0x00000080)
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style | 0x08000080)
        else:
            self.root.attributes("-alpha", 0.92)

        self.hide()

    def show(self, layer: str, selected_wedge: str | None):
        if not self.visible:
            self.root.deiconify()
            self.visible = True

        if (layer, selected_wedge) == self.last_state:
            return
        self.last_state = (layer, selected_wedge)
        self.draw_wheel(layer, selected_wedge)

    def hide(self):
        if self.visible:
            self.root.withdraw()
            self.visible = False
            self.last_state = (None, None)

    def draw_wheel(self, layer: str, selected_wedge: str | None):
        self.canvas.delete("all")
        accent = "#38bdf8" if layer == "LAYER_1" else "#a78bfa"

        for idx, direction in enumerate(WEDGES):
            start_angle = idx * 45 - 22.5
            is_active = direction == selected_wedge
            fill_color = accent if is_active else "#18181b"
            text_color = "#09090b" if is_active else "#f4f4f5"

            # Outer wedge slice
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

            # Position label at mid-radius along wedge bisector
            rad = math.radians(idx * 45)
            label_r = (OUTER_RADIUS + INNER_RADIUS) * 0.54
            lx = CENTER + label_r * math.cos(rad)
            ly = CENTER - label_r * math.sin(rad)

            action_label = ACTIONS.get((layer, direction), ("—", None))[0]
            self.canvas.create_text(
                lx,
                ly,
                text=action_label,
                fill=text_color,
                font=("Segoe UI", 9, "bold" if is_active else "normal"),
                width=74,
                justify="center",
            )

        # Center hub cutout (acts as Cancel zone)
        self.canvas.create_oval(
            CENTER - INNER_RADIUS,
            CENTER - INNER_RADIUS,
            CENTER + INNER_RADIUS,
            CENTER + INNER_RADIUS,
            fill="#09090b",
            outline=accent,
            width=2,
        )
        hub_text = "CANCEL" if selected_wedge is None else selected_wedge
        self.canvas.create_text(
            CENTER,
            CENTER,
            text=hub_text,
            fill=accent if selected_wedge else "#71717a",
            font=("Segoe UI", 9, "bold"),
        )


class RadialDeckApp:
    def __init__(self, root: tk.Tk, joy: pygame.joystick.Joystick):
        self.root = root
        self.joy = joy
        self.hud = RadialHUD(root)
        self.active_layer: str | None = None
        self.selected_wedge: str | None = None
        self.prev_buttons: set[int] = set()

    def trigger_action(self, layer: str, wedge: str):
        entry = ACTIONS.get((layer, wedge))
        if not entry:
            return
        label, action_fn = entry
        print(f"[EXEC] {layer} | {wedge} -> {label}")
        action_fn()
        try:
            self.joy.rumble(0.4, 0.4, 80)
        except Exception:
            pass

    def tick(self):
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
            self.hud.show(self.active_layer, self.selected_wedge)

            if 0 in just_pressed and self.selected_wedge is not None:
                self.trigger_action(self.active_layer, self.selected_wedge)

        if (4 in just_released and self.active_layer == "LAYER_1") or (
            5 in just_released and self.active_layer == "LAYER_2"
        ):
            chosen_layer = self.active_layer
            chosen_wedge = self.selected_wedge
            self.active_layer = None
            self.selected_wedge = None
            self.hud.hide()

            # Small delay ensures HUD closes cleanly before firing window shortcuts
            if chosen_wedge is not None:
                self.root.after(15, lambda: self.trigger_action(chosen_layer, chosen_wedge))

        self.root.after(16, self.tick)  # ~60Hz non-blocking event loop


def main():
    pygame.init()
    pygame.joystick.init()

    if pygame.joystick.get_count() == 0:
        print("No controller detected.")
        return

    joy = pygame.joystick.Joystick(0)
    joy.init()
    print(f"Phase 4 Radial HUD running on: {joy.get_name()}")
    print("Hold Button 4 or Button 5 to summon the radial overlay. Press Ctrl+C in terminal to quit.")

    root = tk.Tk()
    app = RadialDeckApp(root, joy)
    root.after(16, app.tick)

    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()