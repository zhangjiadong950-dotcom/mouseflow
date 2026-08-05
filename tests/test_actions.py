import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.actions import ActionError, create_action
from src.actions.condition import WaitAction
from src.actions.keyboard import HotkeyAction, KeyAction, TextAction
from src.actions.mouse import ClickAction, DoubleClickAction, MouseMoveAction, ScrollAction


def test_create_mouse_move():
    a = create_action({"type": "mouse_move", "x": 1, "y": 2})
    assert isinstance(a, MouseMoveAction)


def test_create_click():
    a = create_action({"type": "click", "x": 1, "y": 2})
    assert isinstance(a, ClickAction)


def test_create_double_click():
    a = create_action({"type": "double_click", "x": 1, "y": 2})
    assert isinstance(a, DoubleClickAction)


def test_create_scroll():
    a = create_action({"type": "scroll", "x": 1, "y": 2, "dy": -3})
    assert isinstance(a, ScrollAction)


def test_create_key():
    a = create_action({"type": "key", "key": "enter"})
    assert isinstance(a, KeyAction)


def test_create_text():
    a = create_action({"type": "text", "text": "hi"})
    assert isinstance(a, TextAction)


def test_create_hotkey():
    a = create_action({"type": "hotkey", "keys": ["ctrl", "c"]})
    assert isinstance(a, HotkeyAction)


def test_create_wait():
    a = create_action({"type": "wait", "duration": 1})
    assert isinstance(a, WaitAction)


def test_unknown_type_raises():
    try:
        create_action({"type": "fly"})
        assert False, "should raise"
    except ActionError:
        pass


def test_require_missing_field():
    a = ClickAction({"type": "click"})
    try:
        a.require("x", "y")
        assert False, "should raise"
    except ActionError:
        pass
