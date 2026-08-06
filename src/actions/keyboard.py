"""B 系列：键盘动作。"""
import pyautogui

from .base import Action


class KeyAction(Action):
    type = "key"

    def execute(self):
        self.require("key")
        pyautogui.press(self.data["key"])


class TextAction(Action):
    type = "text"

    def execute(self):
        self.require("text")
        pyautogui.write(self.data["text"], interval=0.01)


class HotkeyAction(Action):
    type = "hotkey"

    def execute(self):
        self.require("keys")
        pyautogui.hotkey(*self.data["keys"])


class KeyDownAction(Action):
    type = "key_down"

    def execute(self):
        self.require("key")
        pyautogui.keyDown(self.data["key"])


class KeyUpAction(Action):
    type = "key_up"

    def execute(self):
        self.require("key")
        pyautogui.keyUp(self.data["key"])
