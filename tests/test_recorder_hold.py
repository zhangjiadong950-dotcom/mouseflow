"""Recorder 长按/拖动：修饰键按住跨动作、特殊键长按、鼠标拖动/长按。"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pynput.keyboard import Key, KeyCode
from pynput.mouse import Button

from src.recorder.recorder import Recorder


def make_recorder():
    r = Recorder(speed=1)
    r.start_time = time.time()
    return r


def click(r, x, y, button=Button.left):
    r._on_click(x, y, button, True)
    r._on_click(x, y, button, False)


# ---- 键盘长按 ----
def test_ctrl_hold_across_clicks_records_down_up():
    """多选文件：按住 Ctrl 跨多次点击 -> key_down + clicks + key_up。"""
    r = make_recorder()
    r._on_key_press(Key.ctrl)
    click(r, 100, 100)
    click(r, 200, 100)
    r._on_key_release(Key.ctrl)
    types = [a["type"] for a in r.actions]
    assert types == ["key_down", "click", "click", "key_up"]
    assert r.actions[0]["key"] == "ctrl"
    assert r.actions[-1]["key"] == "ctrl"
    assert r.actions[0]["id"] == "B004"
    assert r.actions[-1]["id"] == "B005"


def test_modifier_long_press_without_action_records_down_up():
    """单独长按修饰键（超过阈值）-> key_down + key_up。"""
    r = make_recorder()
    r._on_key_press(Key.ctrl)
    time.sleep(0.35)
    r._on_key_release(Key.ctrl)
    types = [a["type"] for a in r.actions]
    assert types == ["key_down", "key_up"]
    assert r.actions[0]["time"] <= r.actions[1]["time"]


def test_special_key_long_press_records_down_up():
    """长按退格/方向键等特殊键 -> key_down + key_up。"""
    r = make_recorder()
    r._on_key_press(Key.backspace)
    time.sleep(0.35)
    r._on_key_release(Key.backspace)
    types = [a["type"] for a in r.actions]
    assert types == ["key_down", "key_up"]
    assert r.actions[0]["key"] == "backspace"


def test_special_key_hold_across_action_records_down_up():
    """特殊键按住期间产生其他动作 -> key_down + 动作 + key_up。"""
    r = make_recorder()
    r._on_key_press(Key.enter)
    click(r, 50, 50)
    r._on_key_release(Key.enter)
    types = [a["type"] for a in r.actions]
    assert types == ["key_down", "click", "key_up"]
    assert r.actions[0]["key"] == "enter"


def test_special_key_tap_records_key():
    """快速点按特殊键仍记录为独立按键（B002）。"""
    r = make_recorder()
    r._on_key_press(Key.enter)
    r._on_key_release(Key.enter)
    assert [a["type"] for a in r.actions] == ["key"]
    assert r.actions[0]["id"] == "B002"


def test_shift_plus_char_still_folds():
    """Shift+字母 产生大写字符：不单独记录 shift，也不产生 hold。"""
    r = make_recorder()
    r._on_key_press(Key.shift)
    r._on_key_press(KeyCode.from_char("A"))
    r._on_key_release(KeyCode.from_char("A"))
    r._on_key_release(Key.shift)
    types = [a["type"] for a in r.actions]
    assert types == ["key"]


# ---- 鼠标拖动 / 长按 ----
def test_mouse_drag_records_down_moves_up():
    """按住鼠标拖动 -> mouse_down + moves + mouse_up（click 被替换）。"""
    r = make_recorder()
    r._on_click(100, 100, Button.left, True)
    r._on_move(130, 130)
    r._on_click(130, 130, Button.left, False)
    types = [a["type"] for a in r.actions]
    assert types[0] == "mouse_down"
    assert types[-1] == "mouse_up"
    assert "click" not in types
    assert types.count("mouse_move") == 1
    assert r.actions[0]["id"] == "A006"
    assert r.actions[-1]["id"] == "A007"


def test_mouse_long_press_without_move_records_down_up():
    """按住鼠标不移动（长按）-> mouse_down + mouse_up。"""
    r = make_recorder()
    r._on_click(100, 100, Button.left, True)
    time.sleep(0.35)
    r._on_click(100, 100, Button.left, False)
    types = [a["type"] for a in r.actions]
    assert types == ["mouse_down", "mouse_up"]


def test_mouse_quick_click_stays_click():
    """快速点击（轻微位移）保持 click 动作。"""
    r = make_recorder()
    r._on_click(100, 100, Button.left, True)
    r._on_click(101, 101, Button.left, False)
    types = [a["type"] for a in r.actions]
    assert types == ["click"]


def test_double_click_still_detected():
    """双击仍被识别为 double_click。"""
    r = make_recorder()
    click(r, 100, 100)
    click(r, 100, 100)
    types = [a["type"] for a in r.actions]
    assert types == ["double_click"]


def test_double_click_with_ctrl_hold_keeps_both():
    """Ctrl 按住 + 双击：key_down + double_click + key_up。"""
    r = make_recorder()
    r._on_key_press(Key.ctrl)
    click(r, 100, 100)
    click(r, 100, 100)
    r._on_key_release(Key.ctrl)
    types = [a["type"] for a in r.actions]
    assert types == ["key_down", "double_click", "key_up"]
