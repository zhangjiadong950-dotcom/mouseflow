"""Recorder 键盘录制：修饰键（Shift/Ctrl/Alt/Win）单独按下时应被记录。"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pynput.keyboard import Key, KeyCode

from src.recorder.recorder import Recorder


def make_recorder():
    r = Recorder(speed=1)
    r.start_time = time.time()
    return r


def keyboard_actions(r):
    return [a for a in r.actions if a.get("type") in ("key", "hotkey")]


def test_shift_tap_records_standalone_key():
    """单独按下并松开 Shift（如切换输入法）应记录为独立按键。"""
    r = make_recorder()
    r._on_key_press(Key.shift)
    r._on_key_release(Key.shift)
    acts = keyboard_actions(r)
    assert len(acts) == 1
    assert acts[0]["type"] == "key"
    assert acts[0]["id"] == "B002"
    assert acts[0]["key"] == "shift"


def test_shift_tap_then_lowercase_typing():
    """用户场景：Shift 切换输入法后松开，再输入小写字母，两者都应被记录。"""
    r = make_recorder()
    r._on_key_press(Key.shift)
    r._on_key_release(Key.shift)
    r._on_key_press(KeyCode.from_char("d"))
    r._on_key_release(KeyCode.from_char("d"))
    acts = keyboard_actions(r)
    assert [a["key"] for a in acts] == ["shift", "d"]
    assert [a["id"] for a in acts] == ["B002", "B001"]


def test_shift_with_uppercase_char_folds_shift():
    """Shift+字母产生大写字符时，shift 不单独记录（已体现在字符大小写中）。"""
    r = make_recorder()
    r._on_key_press(Key.shift)
    r._on_key_press(KeyCode.from_char("A"))
    r._on_key_release(KeyCode.from_char("A"))
    r._on_key_release(Key.shift)
    acts = keyboard_actions(r)
    assert len(acts) == 1
    assert acts[0]["id"] == "B001"
    assert acts[0]["key"] == "A"


def test_hotkey_records_no_standalone_modifier():
    """Ctrl+C 组合键：只记录 hotkey，不单独记录 ctrl。"""
    r = make_recorder()
    r._on_key_press(Key.ctrl)
    r._on_key_press(KeyCode.from_char("c"))
    r._on_key_release(KeyCode.from_char("c"))
    r._on_key_release(Key.ctrl)
    acts = keyboard_actions(r)
    assert len(acts) == 1
    assert acts[0]["type"] == "hotkey"
    assert acts[0]["id"] == "B003"
    assert acts[0]["keys"] == ["ctrl", "c"]


def test_hotkey_with_shift():
    """Ctrl+Shift+Esc：hotkey 包含 shift，且不单独记录修饰键。"""
    r = make_recorder()
    r._on_key_press(Key.ctrl)
    r._on_key_press(Key.shift)
    r._on_key_press(Key.esc)
    r._on_key_release(Key.esc)
    r._on_key_release(Key.shift)
    r._on_key_release(Key.ctrl)
    acts = keyboard_actions(r)
    assert len(acts) == 1
    assert acts[0]["type"] == "hotkey"
    assert acts[0]["keys"] == ["ctrl", "shift", "esc"]


def test_two_modifiers_without_action_record_nothing():
    """按下两个修饰键但无第三个键（未完成组合）时，不应误录任何修饰键。"""
    r = make_recorder()
    r._on_key_press(Key.shift)
    r._on_key_press(Key.ctrl)
    r._on_key_release(Key.ctrl)
    r._on_key_release(Key.shift)
    assert keyboard_actions(r) == []


def test_ctrl_tap_records_standalone():
    """单独按下并松开 Ctrl 也应记录（与 Shift 对称）。"""
    r = make_recorder()
    r._on_key_press(Key.ctrl)
    r._on_key_release(Key.ctrl)
    acts = keyboard_actions(r)
    assert len(acts) == 1
    assert acts[0]["key"] == "ctrl"
    assert acts[0]["id"] == "B002"


def test_standalone_modifier_uses_press_time():
    """独立修饰键动作的时间应取按下时刻（而非松开时刻）。"""
    r = make_recorder()
    t0 = r._t()
    r._on_key_press(Key.shift)
    time.sleep(0.01)
    r._on_key_release(Key.shift)
    t1 = r._t()
    acts = keyboard_actions(r)
    assert len(acts) == 1
    assert t0 <= acts[0]["time"] <= t1
