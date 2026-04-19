#!/usr/bin/env python3

import re
import sys
from pathlib import Path
from PyQt6.QtCore import QUrl, QObject, pyqtSlot
from PyQt6.QtGui import QGuiApplication, QFont
from PyQt6.QtQml import QQmlApplicationEngine

# Mapping of special keys for display
SPECIAL_KEYS = {
    "left": "←",
    "right": "→",
    "up": "↑",
    "down": "↓",
    "Grave": "`",
    "SPACE": "Space",
    "TAB": "Tab",
    "ESC": "Esc",
    "Escape": "Esc",
    "ENTER": "Enter",
    "BACKSPACE": "Backspace",
    "DELETE": "Delete",
    "INSERT": "Insert",
    "HOME": "Home",
    "END": "End",
    "PAGEUP": "PgUp",
    "PAGEDOWN": "PgDown",
    "F1": "F1",
    "F2": "F2",
    "F3": "F3",
    "F4": "F4",
    "F5": "F5",
    "F6": "F6",
    "F7": "F7",
    "F8": "F8",
    "F9": "F9",
    "F10": "F10",
    "F11": "F11",
    "F12": "F12",
    "XF86AudioRaiseVolume": "Volume Up",
    "XF86AudioLowerVolume": "Volume Down",
    "XF86AudioMute": "Mute",
    "XF86AudioMicMute": "Mic Mute",
    "XF86MonBrightnessUp": "Brightness Up",
    "XF86MonBrightnessDown": "Brightness Down",
    "XF86AudioNext": "Next Track",
    "XF86AudioPrev": "Prev Track",
    "XF86AudioPlay": "Play/Pause",
    "XF86AudioPause": "Pause",
    "XF86AudioStop": "Stop",
    "mouse:272": "Left Mouse Button",
    "mouse:273": "Right Mouse Button",
    "mouse:274": "Middle Mouse Button",
}

# Set of special keys for sorting
SPECIAL_KEYS_SET = set(SPECIAL_KEYS.keys())

# Order of special keys for sorting (preserves order from SPECIAL_KEYS)
SPECIAL_ORDER = {key: i for i, key in enumerate(SPECIAL_KEYS.keys())}

# Set of special keys in lower case for case‑insensitive checking
SPECIAL_KEYS_LOWER = {k.lower() for k in SPECIAL_KEYS}
# Mapping from lower‑case to order
SPECIAL_ORDER_LOWER = {k.lower(): i for i, k in enumerate(SPECIAL_KEYS)}


def parse_hypr_bindings(config_dir):
    """Parses all .conf files in the Hyprland configuration directory (recursively)"""
    from pathlib import Path

    bindings = []
    config_path = Path(config_dir)

    if not config_path.exists():
        print(f"Error: Config directory not found at {config_dir}")
        return []

    # Find all .conf files in the directory and subdirectories (recursively)
    conf_files = list(config_path.rglob("*.conf"))
    if not conf_files:
        print(f"No .conf files found in {config_dir}")
        return []

    # Regular expressions for different binding types
    patterns = [
        # bind = MOD, KEY, action, [params]
        r"^(bind\w*)\s*=\s*([^,]*?)\s*,\s*([^,]*?)\s*,\s*(.*?)\s*$",
        # For entries with parameters in the action
        r"^(bind\w*)\s*=\s*([^,]*?)\s*,\s*([^,]*?)\s*,\s*(\w+)\s*,\s*(.*?)\s*$",
        # gesture = param1, param2, action
        r"^(gesture|hyprexpo-gesture)\s*=\s*([^,]*?)\s*,\s*([^,]*?)\s*,\s*(.*?)\s*$",
    ]

    for conf_file in conf_files:
        try:
            with open(conf_file, "r") as f:
                for line_num, raw_line in enumerate(f, 1):
                    # Save the original line without the newline character
                    original_line = raw_line.rstrip("\n")
                    line = original_line.strip()
                    if not line or line.startswith("#"):
                        continue

                    for pattern in patterns:
                        match = re.match(pattern, line)
                        if match:
                            groups = match.groups()
                            bind_type = groups[0]

                            # Processing gesture
                            if bind_type.startswith("gesture"):
                                # For gesture groups[1] = param1, groups[2] = param2, groups[3] = action
                                param1 = groups[1].strip() if len(groups) > 1 else ""
                                param2 = groups[2].strip() if len(groups) > 2 else ""
                                action_text = (
                                    groups[3].strip() if len(groups) > 3 else ""
                                )
                                # Form the key as a combination of parameters
                                mod = ""
                                key = f"{param1}, {param2}"
                            else:
                                # Regular bind bindings
                                mod = groups[1].strip() if len(groups) > 1 else ""
                                key = groups[2].strip() if len(groups) > 2 else ""
                                # Determine the action and its arguments
                                if len(groups) == 5:  # With parameters
                                    action = groups[3].strip()
                                    params = groups[4].strip()
                                    action_text = f"{action} {params}"
                                else:  # Without parameters
                                    action_text = (
                                        groups[3].strip() if len(groups) > 3 else ""
                                    )

                            # Skip empty or uninteresting entries
                            if not action_text:
                                continue
                            # For non‑gesture skip empty key
                            if not bind_type.startswith("gesture") and (
                                not key or key == ","
                            ):
                                continue

                            # Remove extra trailing commas
                            action_text = action_text.rstrip(",")

                            binding = {
                                "type": bind_type,
                                "mod": mod if mod and mod != "," else "",
                                "key": key,
                                "action": action_text,
                                "source_file": conf_file.name,
                                "source_path": str(conf_file),
                                "original_line": original_line,
                            }
                            bindings.append(binding)
                            break
        except Exception as e:
            print(f"Error reading config file {conf_file}: {e}")
            continue

    return bindings


class SaveHandler(QObject):
    """Handler for saving bindings back to files"""

    @pyqtSlot(list)
    def saveBindings(self, bindings):
        """Saves sorted bindings into a single file bindings.conf"""
        if not bindings:
            return

        from pathlib import Path

        bindings_path = Path.home() / ".config" / "hypr" / "bindings.conf"

        # Collect original lines, sorted by type and subgroup
        # (bindings are already sorted in the same order as in the interface)
        prev_type = None
        prev_subgroup = None
        try:
            with open(bindings_path, "w") as f:
                for bind in bindings:
                    original_line = bind.get("original_line")
                    bind_type = bind.get("type")
                    if not original_line:
                        continue
                    subgroup = get_subgroup(bind)
                    if prev_type is not None and (
                        prev_type != bind_type or prev_subgroup != subgroup
                    ):
                        f.write("\n")  # Empty line as a group separator
                    f.write(original_line + "\n")
                    prev_type = bind_type
                    prev_subgroup = subgroup
        except Exception:
            pass  # Ignore save errors

        # Check and adjust source = entries for bindings.conf in hyprland.conf
        hyprland_conf = Path.home() / ".config" / "hypr" / "hyprland.conf"
        if hyprland_conf.exists():
            try:
                with open(hyprland_conf, "r") as f:
                    lines = f.readlines()
                import re

                # Pattern for source = ... bindings.conf lines (any path)
                pattern = re.compile(
                    r"^\s*source\s*=\s*.*bindings\.conf\s*$", re.IGNORECASE
                )
                target_line = "source = ~/.config/hypr/bindings.conf"
                indices_to_remove = []
                has_correct = False
                for i, line in enumerate(lines):
                    if pattern.match(line):
                        # Check if this line is already correct
                        if line.strip() == target_line:
                            has_correct = True
                        else:
                            # Remove only duplicates (incorrect paths)
                            indices_to_remove.append(i)
                # Remove duplicates (from the end so indices don't shift)
                for i in reversed(indices_to_remove):
                    del lines[i]
                # If the correct line was not present, add it at the end
                if not has_correct:
                    lines.append(target_line + "\n")
                # Rewrite the file only if there were changes
                if indices_to_remove or not has_correct:
                    with open(hyprland_conf, "w") as f:
                        f.writelines(lines)
            except Exception:
                pass  # Ignore errors


def get_subgroup(bind):
    """Returns a tuple (group, mod_key, key_type) for determining the binding's subgroup."""
    mod = bind.get("mod", "")
    key = bind.get("key", "")
    # Parse modifiers
    import re

    mods = re.split(r"[,\s]+", mod.strip()) if mod else []
    mods = [m.upper() for m in mods if m]

    # Determine flags
    has_super = any(m in ("SUPER", "SUPER_L", "SUPER_R") for m in mods)
    has_alt = any(m == "ALT" for m in mods)
    has_ctrl = any(m == "CTRL" for m in mods)
    has_shift = any(m == "SHIFT" for m in mods)
    has_alt_ctrl_shift = has_alt or has_ctrl or has_shift

    # Determine the group according to the hierarchy:
    # 0: no modifiers (neither SUPER nor alt/ctrl/shift)
    # 1: only alt/ctrl/shift (without SUPER)
    # 2: SUPER with alt/ctrl/shift
    # 3: SUPER without alt/ctrl/shift (only SUPER)
    if not mods:
        group = 0
    elif not has_super and has_alt_ctrl_shift:
        group = 1
    elif has_super and has_alt_ctrl_shift:
        group = 2
    elif has_super and not has_alt_ctrl_shift:
        group = 3
    else:
        group = 0

    # Create a modifier sorting key within the group
    priority_order = {"ALT": 1, "CTRL": 2, "SHIFT": 3}
    mods_filtered = [m for m in mods if m in priority_order]
    mods_sorted = sorted(mods_filtered, key=lambda m: priority_order[m])
    mod_key = " ".join(mods_sorted)  # e.g., "ALT" or "ALT SHIFT"

    # Determine the key type
    key_lower = key.lower()
    if key_lower in SPECIAL_KEYS_LOWER:
        key_type = "special"
    elif len(key) == 1 and key.isdigit():
        key_type = "digit"
    elif len(key) == 1 and key.isalpha():
        key_type = "letter"
    else:
        key_type = "other"

    return (group, mod_key, key_type)


def sort_key(bind):
    """Sorting key for bindings considering modifier hierarchy and special key priority"""
    key = bind.get("key", "")
    # Get group, modifiers, and key type from get_subgroup
    group, mod_key, key_type = get_subgroup(bind)

    # Priority depending on key type
    type_priority = {"special": 0, "digit": 1, "letter": 2, "other": 3}[key_type]

    # Determine sorting order within the type
    key_lower = key.lower()
    if key_type == "special":
        order = SPECIAL_ORDER_LOWER[key_lower]  # ordinal number from the dictionary
    else:
        order = key_lower  # for digits, letters, and others sort alphabetically

    # Within a group, sort by modifiers, then by type priority, then by order
    return (group, mod_key, type_priority, order)


def format_key_combo(bind):
    """Formats the key combination for display"""
    # If the type is gesture, format as a readable gesture
    if bind.get("type", "").startswith("gesture"):
        key = bind.get("key", "")
        parts = [p.strip() for p in key.split(",")]
        if len(parts) >= 2:
            fingers = parts[0]
            direction = parts[1]
            # Direction mapping for readability
            dir_map = {
                "horizontal": "horizontal",
                "vertical": "vertical",
                "left": "left",
                "right": "right",
                "up": "up",
                "down": "down",
            }
            direction = dir_map.get(direction, direction)
            return f"{fingers} fingers {direction}"
        else:
            return key
    # Modifiers
    mods = []
    if bind.get("mod"):
        # Split modifiers by comma and space
        raw = bind["mod"]
        # Replace commas with spaces, then split
        raw = raw.replace(",", " ")
        mod_list = [m.strip() for m in raw.split() if m.strip()]
        mod_map = {
            "SUPER": "Super",
            "CTRL": "Ctrl",
            "ALT": "Alt",
            "SHIFT": "Shift",
            "SUPER_L": "Super",
            "SUPER_R": "Super",
            "CTRL_L": "Ctrl",
            "CTRL_R": "Ctrl",
        }
        for mod in mod_list:
            mods.append(mod_map.get(mod.upper(), mod.upper()))

    # Key
    key = bind.get("key", "?")
    # Check if the key is in the special key mapping
    if key in SPECIAL_KEYS:
        key = SPECIAL_KEYS[key]
    elif key.startswith("XF86"):
        # General case of XF86 keys
        key = key[4:]  # Remove the prefix
        key = key.replace("_", " ").title()
    elif key.isdigit():
        key = key  # Leave as is
    elif len(key) == 1 and key.isalpha():
        key = key.upper()
    elif key.startswith("mouse:"):
        key = key.replace("mouse:", "Mouse ")
    else:
        # Leave as is, but capitalize the first letter
        key = key.replace("_", " ").title()

    # Assemble the combination
    if mods:
        return " + ".join(mods + [key])
    else:
        return key


def main():
    # Create the application
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Hyprland Hotkeys")

    # Set the global font
    font = QFont("Adwaita Mono Nerd Font", 14)
    font.setWeight(QFont.Weight.Bold)
    app.setFont(font)

    # Path to the Hyprland configuration directory
    config_dir = Path.home() / ".config" / "hypr"

    # Parse bindings from all .conf files in the directory
    bindings = parse_hypr_bindings(config_dir)

    if not bindings:
        print("No bindings found or error reading config file")
        sys.exit(1)

    # Grouping and sorting bindings (reverse type order)
    type_order = ["hyprexpo-gesture", "gesture", "bindm", "bindl", "bindel", "bind"]
    grouped = {t: [] for t in type_order}
    for bind in bindings:
        t = bind["type"]
        if t in grouped:
            grouped[t].append(bind)
        else:
            # If the type is unknown, add it at the end
            if "unknown" not in grouped:
                grouped["unknown"] = []
            grouped["unknown"].append(bind)

    # Use the external sort_key function defined above

    formatted_bindings = []
    raw_bindings_for_save = []  # Keep original bindings with original_line
    prev_type = None
    for t in type_order + (["unknown"] if "unknown" in grouped else []):
        if t in grouped and grouped[t]:
            # Add a separator between types if there was a previous type
            if prev_type is not None:
                formatted_bindings.append({
                    "isSeparator": True,
                    "keyCombo": "",
                    "action": "",
                    "bindType": "",
                    "sourceFile": "",
                    "sourcePath": "",
                    "originalLine": "",
                })
            # Sorting within the group considering modifiers
            group = sorted(grouped[t], key=sort_key)
            prev_subgroup = None
            for bind in group:
                subgroup = get_subgroup(bind)
                if prev_subgroup is not None and subgroup != prev_subgroup:
                    # Add a separator between subgroups
                    formatted_bindings.append({
                        "isSeparator": True,
                        "keyCombo": "",
                        "action": "",
                        "bindType": "",
                        "sourceFile": "",
                        "sourcePath": "",
                        "originalLine": "",
                    })
                formatted_bindings.append({
                    "keyCombo": format_key_combo(bind),
                    "action": bind["action"],
                    "bindType": bind["type"],
                    "sourceFile": bind.get("source_file", ""),
                    "sourcePath": bind.get("source_path", ""),
                    "originalLine": bind.get("original_line", ""),
                })
                raw_bindings_for_save.append(bind)
                prev_subgroup = subgroup
            prev_type = t
    print(f"Loaded {len(formatted_bindings)} bindings")

    # Collect unique source files for display in the header
    unique_files = set()
    for bind in formatted_bindings:
        sf = bind.get("sourcePath")
        if sf:
            unique_files.add(sf)
    source_info = (
        f"Source files: {', '.join(sorted(unique_files))}"
        if unique_files
        else "No source files"
    )

    # Create the QML engine
    engine = QQmlApplicationEngine()

    # Create the save handler
    save_handler = SaveHandler()

    # Pass bindings, font, source info, and save handler to the QML context
    context = engine.rootContext()
    if context:
        context.setContextProperty("bindingsModel", formatted_bindings)
        context.setContextProperty("appFont", font)
        context.setContextProperty("sourceInfo", source_info)
        context.setContextProperty("saveHandler", save_handler)
        context.setContextProperty("rawBindingsForSave", raw_bindings_for_save)

    # Load the QML file
    qml_file = Path(__file__).parent / "HotkeyWindow.qml"
    if not qml_file.exists():
        print(f"QML file not found: {qml_file}")
        sys.exit(1)

    engine.load(QUrl.fromLocalFile(str(qml_file)))

    if not engine.rootObjects():
        print("Failed to load QML")
        sys.exit(1)

    # Automatic close after 10 seconds (optional)
    # from PyQt6.QtCore import QTimer
    # QTimer.singleShot(10000, engine.rootObjects()[0].close)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
