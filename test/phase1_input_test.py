import math
import time
import pygame

DEADZONE = 0.18  # Adjust between 0.15 and 0.25 if your sticks still drift at rest

def apply_radial_deadzone(x: float, y: float, deadzone: float = DEADZONE) -> tuple[float, float]:
    """Zeroes out tiny resting drift while smoothly rescaling the remaining range."""
    magnitude = math.hypot(x, y)
    if magnitude < deadzone:
        return 0.0, 0.0
    
    # Rescale so movement starts smoothly from 0.0 right outside the deadzone
    normalized_mag = min((magnitude - deadzone) / (1.0 - deadzone), 1.0)
    scale = normalized_mag / magnitude
    return round(x * scale, 3), round(y * scale, 3)

def main():
    pygame.init()
    pygame.joystick.init()

    if pygame.joystick.get_count() == 0:
        print("No controller detected. Plug in your Xbox 360 controller and try again.")
        return

    joy = pygame.joystick.Joystick(0)
    joy.init()
    print(f"Connected: {joy.get_name()}")
    print(f"Axes: {joy.get_numaxes()} | Buttons: {joy.get_numbuttons()} | Hats: {joy.get_numhats()}")
    print("Move sticks, pull triggers, or press buttons (Ctrl+C to exit)...\n")

    try:
        while True:
            pygame.event.pump()

            # Standard XInput axis layout on Windows/Linux
            lx, ly = apply_radial_deadzone(joy.get_axis(0), joy.get_axis(1))
            rx, ry = apply_radial_deadzone(joy.get_axis(2), joy.get_axis(3))

            # Triggers (some drivers map LT/RT to axes 4 & 5, others combine on axis 2)
            lt = round((joy.get_axis(4) + 1) / 2, 2) if joy.get_numaxes() > 4 else 0.0
            rt = round((joy.get_axis(5) + 1) / 2, 2) if joy.get_numaxes() > 5 else 0.0

            pressed_buttons = [
                i for i in range(joy.get_numbuttons()) if joy.get_button(i)
            ]
            dpad = joy.get_hat(0) if joy.get_numhats() > 0 else (0, 0)

            print(
                f"\rL-Stick: ({lx:+.2f}, {ly:+.2f}) | "
                f"R-Stick: ({rx:+.2f}, {ry:+.2f}) | "
                f"LT/RT: ({lt:.2f}, {rt:.2f}) | "
                f"DPad: {dpad} | Buttons: {pressed_buttons}      ",
                end="",
                flush=True,
            )
            time.sleep(1 / 60)
    except KeyboardInterrupt:
        print("\nExiting Phase 1 test.")
    finally:
        pygame.quit()

if __name__ == "__main__":
    main()