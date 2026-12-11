import math
import subprocess
import time
import pygame
from pynput.keyboard import Controller as KeyboardController, Key

DEADZONE = 0.20
WEDGES = ["E", "NE", "N", "NW", "W", "SW", "S", "SE"]
keyboard = KeyboardController()


def send_hotkey(*keys):
    """Presses keys in order and guarantees release in reverse order."""
    try:
        for k in keys:
            keyboard.press(k)
        time.sleep(0.03)  # Brief hold so OS window managers register the combo
    finally:
        for k in reversed(keys):
            keyboard.release(k)


def run_command(cmd: list[str]):
    """Launches a desktop app or CLI command without blocking the 60Hz loop."""
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# Action Registry: Map (Layer, Wedge) -> (Label, Callable)
ACTIONS = {
    # Layer 1 (Button 4 / LB): Browser & Productivity
    ("LAYER_1", "N"):  ("New Tab",          lambda: send_hotkey(Key.ctrl, "t")),
    ("LAYER_1", "NE"): ("Reopen Tab",       lambda: send_hotkey(Key.ctrl, Key.shift, "t")),
    ("LAYER_1", "E"):  ("Next Tab",         lambda: send_hotkey(Key.ctrl, Key.tab)),
    ("LAYER_1", "W"):  ("Previous Tab",     lambda: send_hotkey(Key.ctrl, Key.shift, Key.tab)),
    ("LAYER_1", "S"):  ("Close Tab",        lambda: send_hotkey(Key.ctrl, "w")),
    ("LAYER_1", "SW"): ("Copy",             lambda: send_hotkey(Key.ctrl, "c")),
    ("LAYER_1", "SE"): ("Paste",            lambda: send_hotkey(Key.ctrl, "v")),
    ("LAYER_1", "NW"): ("Switch Window",    lambda: send_hotkey(Key.alt, Key.tab)),

    # Layer 2 (Button 5 / RB): Media & System Controls
    ("LAYER_2", "N"):  ("Volume Up",        lambda: send_hotkey(Key.media_volume_up)),
    ("LAYER_2", "S"):  ("Volume Down",      lambda: send_hotkey(Key.media_volume_down)),
    ("LAYER_2", "E"):  ("Next Track",       lambda: send_hotkey(Key.media_next)),
    ("LAYER_2", "W"):  ("Previous Track",   lambda: send_hotkey(Key.media_previous)),
    ("LAYER_2", "NE"): ("Play / Pause",     lambda: send_hotkey(Key.media_play_pause)),
    ("LAYER_2", "NW"): ("Mute Audio",       lambda: send_hotkey(Key.media_volume_mute)),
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


class RadialDeckEngine:
    def __init__(self, joy: pygame.joystick.Joystick):
        self.joy = joy
        self.active_layer: str | None = None
        self.selected_wedge: str | None = None
        self.prev_buttons: set[int] = set()

    def trigger_action(self, layer: str, wedge: str):
        entry = ACTIONS.get((layer, wedge))
        if not entry:
            print(f"[UNBOUND] {layer} -> {wedge}")
            return

        label, action_fn = entry
        print(f"[EXEC] {layer} | {wedge} -> {label}")
        action_fn()

        # Subtle 80ms tactile rumble pulse to confirm execution
        try:
            self.joy.rumble(0.4, 0.4, 80)
        except Exception:
            pass

    def update(self, lx: float, ly: float, pressed_buttons: set[int]):
        just_pressed = pressed_buttons - self.prev_buttons
        just_released = self.prev_buttons - pressed_buttons
        self.prev_buttons = set(pressed_buttons)

        wedge = get_compass_wedge(lx, ly)

        # Open Layer 1 (Button 4) or Layer 2 (Button 5)
        if 4 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_1"
            print("\n[OPEN] LAYER_1 (Browser / Edit)")
        elif 5 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_2"
            print("\n[OPEN] LAYER_2 (Media / System)")

        if self.active_layer is not None:
            if wedge != self.selected_wedge:
                self.selected_wedge = wedge
                label = ACTIONS.get((self.active_layer, wedge), ("-", None))[0] if wedge else "Cancel"
                print(f"[HOVER] {wedge or 'CENTER'} ({label})")

            # Quick-fire: Tap A (Button 0) while pointing at a wedge without releasing bumper
            if 0 in just_pressed and self.selected_wedge is not None:
                self.trigger_action(self.active_layer, self.selected_wedge)

        # Release bumper to execute selected wedge
        if (4 in just_released and self.active_layer == "LAYER_1") or (
            5 in just_released and self.active_layer == "LAYER_2"
        ):
            if self.selected_wedge is not None:
                self.trigger_action(self.active_layer, self.selected_wedge)
            else:
                print("[CLOSE] Cancelled")

            self.active_layer = None
            self.selected_wedge = None


def main():
    pygame.init()
    pygame.joystick.init()

    if pygame.joystick.get_count() == 0:
        print("No controller detected.")
        return

    joy = pygame.joystick.Joystick(0)
    joy.init()
    engine = RadialDeckEngine(joy)

    print(f"Phase 3 Active on: {joy.get_name()}")
    print("Hold Button 4 (Browser) or Button 5 (Media), aim Left Stick, and release (or tap A).\n")

    try:
        while True:
            pygame.event.pump()
            lx, ly = apply_radial_deadzone(joy.get_axis(0), joy.get_axis(1))
            pressed = {i for i in range(joy.get_numbuttons()) if joy.get_button(i)}

            engine.update(lx, ly, pressed)
            time.sleep(1 / 60)
    except KeyboardInterrupt:
        print("\nExiting Phase 3.")
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()