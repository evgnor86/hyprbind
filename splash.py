#!/usr/bin/env python3

import re
import sys
from pathlib import Path
from PyQt6.QtCore import QUrl, QObject, pyqtSlot
from PyQt6.QtGui import QGuiApplication, QFont
from PyQt6.QtQml import QQmlApplicationEngine

# Маппинг специальных клавиш для отображения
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

# Множество специальных клавиш для сортировки
SPECIAL_KEYS_SET = set(SPECIAL_KEYS.keys())

# Порядок специальных клавиш для сортировки (сохраняет порядок из SPECIAL_KEYS)
SPECIAL_ORDER = {key: i for i, key in enumerate(SPECIAL_KEYS.keys())}

# Множество специальных клавиш в нижнем регистре для регистронезависимой проверки
SPECIAL_KEYS_LOWER = {k.lower() for k in SPECIAL_KEYS}
# Сопоставление нижнего регистра с порядком
SPECIAL_ORDER_LOWER = {k.lower(): i for i, k in enumerate(SPECIAL_KEYS)}


def parse_hypr_bindings(config_dir):
    """Парсит все файлы .conf в директории конфигурации Hyprland (рекурсивно)"""
    from pathlib import Path

    bindings = []
    config_path = Path(config_dir)

    if not config_path.exists():
        print(f"Error: Config directory not found at {config_dir}")
        return []

    # Находим все файлы .conf в директории и поддиректориях (рекурсивно)
    conf_files = list(config_path.rglob("*.conf"))
    if not conf_files:
        print(f"No .conf files found in {config_dir}")
        return []

    # Регулярные выражения для разных типов биндингов
    patterns = [
        # bind = MOD, KEY, action, [params]
        r"^(bind\w*)\s*=\s*([^,]*?)\s*,\s*([^,]*?)\s*,\s*(.*?)\s*$",
        # Для записей с параметрами в действии
        r"^(bind\w*)\s*=\s*([^,]*?)\s*,\s*([^,]*?)\s*,\s*(\w+)\s*,\s*(.*?)\s*$",
        # gesture = param1, param2, action
        r"^(gesture|hyprexpo-gesture)\s*=\s*([^,]*?)\s*,\s*([^,]*?)\s*,\s*(.*?)\s*$",
    ]

    for conf_file in conf_files:
        try:
            with open(conf_file, "r") as f:
                for line_num, raw_line in enumerate(f, 1):
                    # Сохраняем исходную строку без символа новой строки
                    original_line = raw_line.rstrip("\n")
                    line = original_line.strip()
                    if not line or line.startswith("#"):
                        continue

                    for pattern in patterns:
                        match = re.match(pattern, line)
                        if match:
                            groups = match.groups()
                            bind_type = groups[0]

                            # Обработка gesture
                            if bind_type.startswith("gesture"):
                                # Для gesture groups[1] = param1, groups[2] = param2, groups[3] = action
                                param1 = groups[1].strip() if len(groups) > 1 else ""
                                param2 = groups[2].strip() if len(groups) > 2 else ""
                                action_text = (
                                    groups[3].strip() if len(groups) > 3 else ""
                                )
                                # Формируем ключ как комбинацию параметров
                                mod = ""
                                key = f"{param1}, {param2}"
                            else:
                                # Обычные bind биндинги
                                mod = groups[1].strip() if len(groups) > 1 else ""
                                key = groups[2].strip() if len(groups) > 2 else ""
                                # Определяем действие и его аргументы
                                if len(groups) == 5:  # С параметрами
                                    action = groups[3].strip()
                                    params = groups[4].strip()
                                    action_text = f"{action} {params}"
                                else:  # Без параметров
                                    action_text = (
                                        groups[3].strip() if len(groups) > 3 else ""
                                    )

                            # Пропускаем пустые или неинтересные записи
                            if not action_text:
                                continue
                            # Для не-gesture пропускаем пустой ключ
                            if not bind_type.startswith("gesture") and (
                                not key or key == ","
                            ):
                                continue

                            # Убираем лишние запятые в конце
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
    """Обработчик сохранения биндингов обратно в файлы"""

    @pyqtSlot(list)
    def saveBindings(self, bindings):
        """Сохраняет отсортированные биндинги в исходные файлы"""
        if not bindings:
            return

        # Группируем биндинги по исходным файлам
        files_content = {}
        for bind in bindings:
            source_path = bind.get("source_path")
            original_line = bind.get("original_line")
            bind_type = bind.get("type")
            if not source_path or not original_line:
                continue
            if source_path not in files_content:
                files_content[source_path] = []
            subgroup = get_subgroup(bind)
            files_content[source_path].append((bind_type, subgroup, original_line))

        # Перезаписываем каждый файл только отсортированными биндингами
        for file_path, entries in files_content.items():
            try:
                with open(file_path, "w") as f:
                    prev_type = None
                    prev_subgroup = None
                    for bind_type, subgroup, line in entries:
                        if prev_type is not None and (
                            prev_type != bind_type or prev_subgroup != subgroup
                        ):
                            f.write("\n")  # Пустая строка как разделитель групп
                        f.write(line + "\n")
                        prev_type = bind_type
                        prev_subgroup = subgroup
            except Exception:
                pass  # Игнорируем ошибки сохранения


def get_subgroup(bind):
    """Возвращает кортеж (group, mod_key, key_type) для определения подгруппы биндинга."""
    mod = bind.get("mod", "")
    key = bind.get("key", "")
    # Разбираем модификаторы
    import re

    mods = re.split(r"[,\s]+", mod.strip()) if mod else []
    mods = [m.upper() for m in mods if m]

    # Определяем флаги
    has_super = any(m in ("SUPER", "SUPER_L", "SUPER_R") for m in mods)
    has_alt = any(m == "ALT" for m in mods)
    has_ctrl = any(m == "CTRL" for m in mods)
    has_shift = any(m == "SHIFT" for m in mods)
    has_alt_ctrl_shift = has_alt or has_ctrl or has_shift

    # Определяем группу согласно иерархии:
    # 0: нет модификаторов (ни SUPER, ни alt/ctrl/shift)
    # 1: только alt/ctrl/shift (без SUPER)
    # 2: SUPER с alt/ctrl/shift
    # 3: SUPER без alt/ctrl/shift (только SUPER)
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

    # Создаем ключ сортировки модификаторов внутри группы
    priority_order = {"ALT": 1, "CTRL": 2, "SHIFT": 3}
    mods_filtered = [m for m in mods if m in priority_order]
    mods_sorted = sorted(mods_filtered, key=lambda m: priority_order[m])
    mod_key = " ".join(mods_sorted)  # например, "ALT" или "ALT SHIFT"

    # Определяем тип ключа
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
    """Ключ сортировки биндингов с учетом иерархии модификаторов и приоритета специальных клавиш"""
    key = bind.get("key", "")
    # Получаем группу, модификаторы и тип ключа из get_subgroup
    group, mod_key, key_type = get_subgroup(bind)

    # Приоритет в зависимости от типа ключа
    type_priority = {"special": 0, "digit": 1, "letter": 2, "other": 3}[key_type]

    # Определяем порядок сортировки внутри типа
    key_lower = key.lower()
    if key_type == "special":
        order = SPECIAL_ORDER_LOWER[key_lower]  # порядковый номер из словаря
    else:
        order = key_lower  # для цифр, букв и других сортируем по алфавиту

    # Внутри группы сортируем по модификаторам, затем по приоритету типа, затем по порядку
    return (group, mod_key, type_priority, order)


def format_key_combo(bind):
    """Форматирует комбинацию клавиш для отображения"""
    # Если тип gesture, форматируем как читаемый жест
    if bind.get("type", "").startswith("gesture"):
        key = bind.get("key", "")
        parts = [p.strip() for p in key.split(",")]
        if len(parts) >= 2:
            fingers = parts[0]
            direction = parts[1]
            # Маппинг направлений для читаемости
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
    # Модификаторы
    mods = []
    if bind.get("mod"):
        # Разделяем модификаторы по запятой и пробелу
        raw = bind["mod"]
        # Заменяем запятые на пробелы, затем split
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

    # Клавиша
    key = bind.get("key", "?")
    # Проверяем, есть ли ключ в маппинге специальных клавиш
    if key in SPECIAL_KEYS:
        key = SPECIAL_KEYS[key]
    elif key.startswith("XF86"):
        # Общий случай XF86 клавиш
        key = key[4:]  # Убираем префикс
        key = key.replace("_", " ").title()
    elif key.isdigit():
        key = key  # Оставляем как есть
    elif len(key) == 1 and key.isalpha():
        key = key.upper()
    elif key.startswith("mouse:"):
        key = key.replace("mouse:", "Mouse ")
    else:
        # Оставляем как есть, но делаем первую букву заглавной
        key = key.replace("_", " ").title()

    # Собираем комбинацию
    if mods:
        return " + ".join(mods + [key])
    else:
        return key


def main():
    # Создаем приложение
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Hyprland Hotkeys")

    # Устанавливаем глобальный шрифт
    font = QFont("Adwaita Mono Nerd Font", 14)
    font.setWeight(QFont.Weight.Bold)
    app.setFont(font)

    # Путь к директории конфигурации Hyprland
    config_dir = Path.home() / ".config" / "hypr"

    # Парсим биндинги из всех .conf файлов в директории
    bindings = parse_hypr_bindings(config_dir)

    if not bindings:
        print("No bindings found or error reading config file")
        sys.exit(1)

    # Группировка и сортировка биндингов (обратный порядок типов)
    type_order = ["hyprexpo-gesture", "gesture", "bindm", "bindl", "bindel", "bind"]
    grouped = {t: [] for t in type_order}
    for bind in bindings:
        t = bind["type"]
        if t in grouped:
            grouped[t].append(bind)
        else:
            # Если тип не известен, добавляем в конец
            if "unknown" not in grouped:
                grouped["unknown"] = []
            grouped["unknown"].append(bind)

    # Используем внешнюю функцию sort_key, определенную выше

    formatted_bindings = []
    raw_bindings_for_save = []  # Сохраняем оригинальные биндинги с original_line
    prev_type = None
    for t in type_order + (["unknown"] if "unknown" in grouped else []):
        if t in grouped and grouped[t]:
            # Добавляем разделитель между типами, если предыдущий тип был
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
            # Сортировка внутри группы с учетом модификаторов
            group = sorted(grouped[t], key=sort_key)
            prev_subgroup = None
            for bind in group:
                subgroup = get_subgroup(bind)
                if prev_subgroup is not None and subgroup != prev_subgroup:
                    # Добавляем разделитель между подгруппами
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

    # Собираем уникальные исходные файлы для отображения в заголовке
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

    # Создаем QML движок
    engine = QQmlApplicationEngine()

    # Создаем обработчик сохранения
    save_handler = SaveHandler()

    # Передаем биндинги, шрифт, информацию об источниках и обработчик сохранения в контекст QML
    context = engine.rootContext()
    if context:
        context.setContextProperty("bindingsModel", formatted_bindings)
        context.setContextProperty("appFont", font)
        context.setContextProperty("sourceInfo", source_info)
        context.setContextProperty("saveHandler", save_handler)
        context.setContextProperty("rawBindingsForSave", raw_bindings_for_save)

    # Загружаем QML файл
    qml_file = Path(__file__).parent / "HotkeyWindow.qml"
    if not qml_file.exists():
        print(f"QML file not found: {qml_file}")
        sys.exit(1)

    engine.load(QUrl.fromLocalFile(str(qml_file)))

    if not engine.rootObjects():
        print("Failed to load QML")
        sys.exit(1)

    # Автоматическое закрытие через 10 секунд (опционально)
    # from PyQt6.QtCore import QTimer
    # QTimer.singleShot(10000, engine.rootObjects()[0].close)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
