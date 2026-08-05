"""按键名称规范化：pynput 事件 -> SmartMouseFlow 内部名称（与 pyautogui 兼容）。"""
from pynput.keyboard import Key, KeyCode

from .config import ALL_MODIFIERS, HOTKEY_MODIFIERS

# pynput Key.name -> pyautogui 名称
_KEY_NAME_MAP = {
    "enter": "enter", "tab": "tab", "space": "space", "esc": "esc",
    "backspace": "backspace", "delete": "delete", "insert": "insert",
    "home": "home", "end": "end",
    "page_up": "pageup", "page_down": "pagedown",
    "up": "up", "down": "down", "left": "left", "right": "right",
    "caps_lock": "capslock", "num_lock": "numlock", "scroll_lock": "scrolllock",
    "print_screen": "printscreen", "pause": "pause", "menu": "menu",
    "ctrl_l": "ctrl", "ctrl_r": "ctrl",
    "alt_l": "alt", "alt_r": "alt",
    "shift_l": "shift", "shift_r": "shift",
    "cmd": "win", "cmd_l": "win", "cmd_r": "win",
    "media_play_pause": "playpause",
    "volume_up": "volumeup", "volume_down": "volumedown", "volume_mute": "volumemute",
}
for _i in range(1, 25):
    _KEY_NAME_MAP["f%d" % _i] = "f%d" % _i


def normalize_key(key):
    """返回 (kind, name)。

    kind 为 'char' 时表示可打印字符（name 含大小写，shift 已体现在字符上）；
    kind 为 'key' 时表示特殊按键（name 为规范名称，如 enter/ctrl/f5）。
    """
    if isinstance(key, KeyCode):
        if key.char is not None:
            return ("char", key.char)
        return ("key", str(key))
    if isinstance(key, Key):
        return ("key", _KEY_NAME_MAP.get(key.name, key.name))
    return ("key", str(key))


def is_modifier(name):
    return name in ALL_MODIFIERS


def is_hotkey_modifier(name):
    return name in HOTKEY_MODIFIERS
