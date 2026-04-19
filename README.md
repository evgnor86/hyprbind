# Hyprland Hotkeys Viewer

A simple application for viewing and managing Hyprland hotkeys. Displays all bindings from Hyprland configuration files (`.conf`) in a convenient window with sorting and the ability to save changes.

## Features

- **Configuration parsing** — automatically reads all `.conf` files from `~/.config/hypr/`
- **Grouping and sorting** — bindings are grouped by type (`bind`, `bindel`, `bindm`, `gesture`, `hyprexpo-gesture`) and sorted using a complex hierarchy:
  - First, bindings without modifiers
  - Then only with Alt/Ctrl/Shift (without SUPER)
  - Then SUPER with Alt/Ctrl/Shift
  - Then SUPER without modifiers
  - Within groups, sorting by modifiers (ALT, CTRL, SHIFT)
  - Priority of special keys (F‑keys, arrows, etc.)
  - Separate subgroups for special symbols, digits, letters
- **Visual separators** — empty lines are inserted between binding types and between subgroups for better readability
- **Save sorting** — press `Ctrl+S` in the window to overwrite the original files with sorted bindings (original lines and separators are preserved)
- **Unified configuration file** — all bindings are saved into a single file `~/.config/hypr/bindings.conf` for easier management
- **Automatic source entry management** — the application ensures that `hyprland.conf` contains exactly one `source = ~/.config/hypr/bindings.conf` entry, removing duplicates and incorrect paths
- **Gruvbox Dark theme** — the interface uses a dark Gruvbox theme with color coding for binding types

## Dependencies

- Python 3.7+
- PyQt6
- Hyprland (configuration files)

Install PyQt6:
```bash
pip install PyQt6
```

## Installation

1. Clone the repository or copy the files `splash.py` and `HotkeyWindow.qml` into the same directory.
2. Make sure you have Hyprland configuration files in `~/.config/hypr/`.
3. Run the application:
```bash
python3 splash.py
```

## Usage

After launching, a window will appear listing all hotkeys found in the Hyprland configuration.

- **Left column** — key combination (modifiers + key) framed in a color corresponding to the binding type.
- **Right column** — the action performed by the binding.
- **Type colors**:
  - `bind` — aqua
  - `bindel`, `bindl` — blue
  - `bindm` — purple
  - `gesture` — green
  - `hyprexpo-gesture` — red

### Hotkeys in the interface

- `Escape` — close the window
- `Ctrl+S` — save sorted bindings back to the configuration files (overwrites)
- Click outside the window — also closes the window (thanks to the `Qt.Tool` flag)

## Functionality

When you press `Ctrl+S`, the application writes all bindings into a single file `~/.config/hypr/bindings.conf` in sorted order, preserving empty lines between groups and subgroups. It also ensures that `hyprland.conf` contains a correct `source = ~/.config/hypr/bindings.conf` entry (removing any duplicates or incorrect paths).

**Warning:** This operation irreversibly changes your configuration files. It is recommended to make a backup before the first save.

- **Unified configuration file**: All bindings are now saved into a single file `~/.config/hypr/bindings.conf` for easier management.
- **Automatic source entry management**: The application ensures that `hyprland.conf` contains exactly one `source = ~/.config/hypr/bindings.conf` entry, removing duplicates and incorrect paths.
- **Visual subgroup separators**: Empty lines are inserted between binding subgroups (special keys, digits, letters, others) for better visual organization.

## Implementation details

### Parsing
The `parse_hypr_bindings` function uses regular expressions to extract bindings from lines like:
```
bind = SUPER, A, exec, kitty
bindel = , SUPER, B, exec, firefox
bindm = SUPER, C, movetoworkspace, 1
gesture = swipe, 3, right, hyprexpo:expo:prev
```

For each binding, the original line, type, modifiers, key, and action are stored.

### Sorting
The sort key is determined by the `sort_key` function, which uses the helper function `get_subgroup`. A subgroup is defined as a tuple `(group, mod_key, key_type)`, where:
- `group` — group number (0–3) according to the modifier hierarchy
- `mod_key` — string of sorted modifiers (e.g., "ALT SHIFT")
- `key_type` — key type: `special`, `digit`, `letter`, `other`

Special keys are defined in the `SPECIAL_KEYS` dictionary (including F1–F12, arrows, Page Up/Down, etc.) and have priority during sorting.

### Visual separators
Separator items with the field `isSeparator: true` are added to the data model when the binding type or subgroup changes. In the QML delegate, a separator is displayed as a transparent rectangle 10 pixels high (an empty line), visually separating groups and subgroups.

## License

The project is distributed under the MIT license. Use at your own risk.