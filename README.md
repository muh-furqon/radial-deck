# Radial Deck

Turn an Xbox 360 (or any XInput/standard) controller into a context-aware, Stream Deck–style macro launcher for Windows and Linux—complete with a transparent non-focus-stealing radial HUD, automatic active-window profile switching, tactile rumble confirmation, and a built-in GUI shortcut recorder.

## Features

* **8-Way Radial Pie HUD:** Hold `LB` (Profile Layer) or `RB` (Media/System Layer) to summon a transparent overlay at the center of your screen without stealing keyboard focus from your active app.

* **Angular Hysteresis & Deadzone Filtering:** Circular radial deadzone (`0.20`) eliminates analog stick drift, while a `±4°` hysteresis buffer prevents wedge flicker along diagonal borders.

* **Automatic Context Switching:** Detects the active desktop window and swaps profiles automatically (e.g., *Browser*, *Code Editor*, *Default*) with a non-intrusive top-center toast notification.

* **ABXY Context Quick-Actions:** Single-tap `A`, `B`, `X`, or `Y` when no bumper is held to fire per-app quick keys (such as `Enter`, `Esc`, `Ctrl+L`, or `Ctrl+S`), displayed in a live 4-pill legend beneath the wheel.

* **Right-Stick Analog Scrolling:** Push the right analog stick vertically for smooth, variable-speed page and code scrolling, with customizable sensitivity (`0.3x` to `4.0x`).

* **Gaming Mode Safety Lock:** Press `BACK + START` together anytime to lock/unlock macro execution with distinct controller rumble feedback.

* **GUI Shortcut Recorder & Hot-Reload Configs:** Press `START` on your controller (or right-click the system tray icon and choose **Configure Profiles & Shortcuts...**) to record multi-key combinations visually and tune scroll sensitivity—or edit `profiles.json` and `hud_theme.json` directly with instant live reload.

* **USB Hot-Plug Recovery:** Automatically detects controller disconnects and reconnects seamlessly in the background.

## Controls Overview

| Input | Action | 
| ----- | ----- | 
| **Hold `LB` + Left Stick** | Open **Profile Radial Menu** (`LAYER_1`), aim at a wedge, and release `LB` (or tap `A`) to execute | 
| **Hold `RB` + Left Stick** | Open **Media & System Radial Menu** (`LAYER_2`) and release `RB` (or tap `A`) to execute | 
| **Center Hub (`CANCEL`)** | Return Left Stick to center before releasing `LB`/`RB` to cancel without firing | 
| **`A` / `B` / `X` / `Y` (No Bumper)** | Trigger context-aware single-tap quick actions for the active application | 
| **Right Stick (Up / Down)** | Smooth analog vertical scrolling (sensitivity adjustable in the GUI editor) | 
| **`START` (Solo Tap)** | Open the **Profile & Controls Editor** window directly from your controller | 
| **`BACK + START` (Together)** | Toggle **Deck Armed** vs. **Gaming Mode (Locked)** | 

## Quick Start (From Source)

### 1. Clone & Install Dependencies

```bash
git clone https://github.com/<your-username>/radial-deck.git
cd radial-deck
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

*(Linux users: install `xdotool` via your package manager so active window titles can be detected for automatic profile switching.)*

### 2. Run Radial Deck

```bash
python radial_deck.py
```

The app runs quietly in your system tray (green dot = armed, amber dot = gaming lock, gray dot = waiting for controller). On first launch, `profiles.json` and `hud_theme.json` are generated automatically in the application directory.

## Building a Standalone Executable (`.exe`)

To package `radial_deck.py` into a single double-clickable binary for non-technical users:

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "RadialDeck" radial_deck.py
```

The compiled binary is output to `dist/RadialDeck.exe`. Configuration files (`profiles.json` and `hud_theme.json`) are created and read right next to the executable so user customizations persist across updates.

## Project Structure

```text
radial-deck/
├── radial_deck.py      # Main application, HUD renderer, GUI editor & tray loop
├── profiles.json       # Auto-generated profile & shortcut definitions
├── hud_theme.json      # Auto-generated HUD colors, radii, controls & toast settings
├── tests/              # Incremental phase prototypes (Phases 1–6)
├── requirements.txt
└── README.md
```

## Customizing Appearance & Controls (`hud_theme.json`)

You can adjust Right-Stick scroll sensitivity (`0.3x`–`4.0x`) directly in the GUI editor (**Press `START`** -> drag the **Right-Stick Scroll Sensitivity** slider -> **Save & Hot-Reload**), or edit `hud_theme.json` directly for instant hot-reload:

* **`controls`**: Adjust `right_stick_scroll_speed` (default `1.4`) and stick `deadzone` (default `0.20`).

* **`geometry`**: Adjust `outer_radius`, `inner_radius`, `halo_padding`, and bottom pill sizes.

* **`colors`**: Customize `wedge_bg`, `outer_halo`, `hub_bg`, `layer_2_accent`, and `face_badges`.

* **`cursor`**: Toggle `show_stick_cursor` to show or hide the live analog position dot inside the center hub.

* **`notifications`**: Enable/disable mode and profile switch toast popups or adjust `toast_duration_ms`.

## Notes

For now, this app is fully compatible with Xbox based controller. Other than that (PlayStation, Nintendo), some tweak might be needed. Feel free to contact me if you have controller other than Xbox and wanted to contribute.