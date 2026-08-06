"""A 系列：鼠标动作。"""
import pyautogui

from ..utils.config import MIN_MOVE_DURATION
from .base import Action


class MouseMoveAction(Action):
    type = "mouse_move"

    def execute(self, duration=None):
        self.require("x", "y")
        pyautogui.moveTo(self.data["x"], self.data["y"], duration=duration or MIN_MOVE_DURATION)


class ClickAction(Action):
    type = "click"

    def execute(self):
        self.require("x", "y")
        pyautogui.click(self.data["x"], self.data["y"], button=self.data.get("button", "left"))


class DoubleClickAction(Action):
    type = "double_click"

    def execute(self):
        self.require("x", "y")
        pyautogui.doubleClick(self.data["x"], self.data["y"], button=self.data.get("button", "left"))


class ScrollAction(Action):
    type = "scroll"

    def execute(self):
        self.require("x", "y", "dy")
        pyautogui.scroll(int(self.data["dy"]), x=self.data["x"], y=self.data["y"])


class MouseDownAction(Action):
    type = "mouse_down"

    def execute(self):
        self.require("x", "y", "button")
        pyautogui.mouseDown(self.data["x"], self.data["y"], button=self.data["button"])


class MouseUpAction(Action):
    type = "mouse_up"

    def execute(self):
        self.require("x", "y", "button")
        pyautogui.mouseUp(self.data["x"], self.data["y"], button=self.data["button"])
