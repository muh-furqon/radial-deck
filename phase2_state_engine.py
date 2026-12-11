import math
import time
import pygame

DEADZONE = 0.20

# Your verified button mapping
BUTTON_MAP = {
    0: "A",
    1: "B",
    2: "Y",
    3: "X",
    4: "LB",     # Layer 1 modifier
    5: "RB",     # Layer 2 modifier
    6: "BACK",
    7: "START",
}

WEDGES = ["E", "NE", "N", "NW", "W", "SW", "S", "SE"]


def apply_radial_deadzone(x: float, y: float, deadzone: float = DEADZONE) -> tuple[float, float]:
    magnitude = math.hypot(x, y)
    if magnitude < deadzone:
        return 0.0, 0.0
    normalized_mag = min((magnitude - deadzone) / (1.0 - deadzone), 1.0)
    scale = normalized_mag / magnitude
    return x * scale, y * scale


def get_compass_wedge(x: float, y: float) -> str | None:
    """Maps (x, y) stick coordinates to one of 8 compass directions."""
    if x == 0.0 and y == 0.0:
        return None

    # Invert Y so Up is positive (+1.0), matching standard Cartesian math
    angle_rad = math.atan2(-y, x)
    angle_deg = math.degrees(angle_rad) % 360  # Normalize to [0, 360)

    # Shift by +22.5 deg so East centers around 0 deg (-22.5 to +22.5)
    sector = int(((angle_deg + 22.5) % 360) // 45)
    return WEDGES[sector]


class RadialDeckEngine:
    def __init__(self):
        self.active_layer: str | None = None
        self.selected_wedge: str | None = None
        self.prev_buttons: set[int] = set()

    def update(self, lx: float, ly: float, pressed_buttons: set[int]):
        just_pressed = pressed_buttons - self.prev_buttons
        just_released = self.prev_buttons - pressed_buttons
        self.prev_buttons = set(pressed_buttons)

        wedge = get_compass_wedge(lx, ly)

        # 1. Detect layer activation (LB = Button 4, RB = Button 5)
        if 4 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_1 (LB)"
            print(f"\n[OPEN]  {self.active_layer}")

        elif 5 in just_pressed and self.active_layer is None:
            self.active_layer = "LAYER_2 (RB)"
            print(f"\n[OPEN]  {self.active_layer}")

        # 2. Track wedge highlight while a layer is held
        if self.active_layer is not None:
            if wedge != self.selected_wedge:
                self.selected_wedge = wedge
                print(f"[HOVER] {self.active_layer} -> {self.selected_wedge or 'CENTER (Cancel)'}")

            # Quick-confirm option: tapping A while holding a wedge fires immediately
            if 0 in just_pressed and self.selected_wedge is not None:
                print(f"[EXEC]  {self.active_layer} | {self.selected_wedge} (via A-tap)")

        # 3. Release bumper to execute (or cancel if centered)
        if (4 in just_released and self.active_layer == "LAYER_1 (LB)") or (
            5 in just_released and self.active_layer == "LAYER_2 (RB)"
        ):
            if self.selected_wedge is not None:
                print(f"[EXEC]  {self.active_layer} | {self.selected_wedge} (on release)")
            else:
                print(f"[CLOSE] {self.active_layer} cancelled")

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
    engine = RadialDeckEngine()

    print(f"Loaded Phase 2 Engine on: {joy.get_name()}")
    print("Hold Button 4 (LB) or Button 5 (RB), move Left Stick to a direction, and release.\n")

    try:
        while True:
            pygame.event.pump()
            lx, ly = apply_radial_deadzone(joy.get_axis(0), joy.get_axis(1))
            pressed = {i for i in range(joy.get_numbuttons()) if joy.get_button(i)}

            engine.update(lx, ly, pressed)
            time.sleep(1 / 60)
    except KeyboardInterrupt:
        print("\nExiting Phase 2 engine.")
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()