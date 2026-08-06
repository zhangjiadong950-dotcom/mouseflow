"""移动关键点压缩与回放停顿修复。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.compress import _pick_moves, compress_move_points


def move(t, x=0, y=0):
    return {"id": "A001", "type": "mouse_move", "x": x, "y": y, "time": t}


def click(t, x=0, y=0):
    return {"id": "A002", "type": "click", "button": "left", "x": x, "y": y, "time": t}


def mdown(t, x=0, y=0):
    return {"id": "A006", "type": "mouse_down", "button": "left", "x": x, "y": y, "time": t}


def mup(t, x=0, y=0):
    return {"id": "A007", "type": "mouse_up", "button": "left", "x": x, "y": y, "time": t}


def test_pick_moves_short_run_unchanged():
    ms = [move(0.02), move(0.04)]
    assert _pick_moves(ms, 0.05) == ms


def test_compress_between_clicks_reduces_points():
    """两次点击之间的移动点被抽稀，首末点保留。"""
    actions = [
        click(0.00),
        move(0.02), move(0.04), move(0.06), move(0.08),
        move(0.10), move(0.12), move(0.14),
        click(0.15),
    ]
    out = compress_move_points(actions, 0.05)
    move_times = [a["time"] for a in out if a["type"] == "mouse_move"]
    assert move_times == [0.02, 0.08, 0.14]
    # 非移动动作顺序与数量不变
    assert [a["type"] for a in out] == ["click", "mouse_move", "mouse_move", "mouse_move", "click"]


def test_compress_keeps_drag_points():
    """拖动（mouse_down 与 mouse_up 之间）的移动点全部保留。"""
    actions = [
        mdown(0.00),
        move(0.02), move(0.04), move(0.06), move(0.08),
        mup(0.10),
    ]
    out = compress_move_points(actions, 0.05)
    move_times = [a["time"] for a in out if a["type"] == "mouse_move"]
    assert move_times == [0.02, 0.04, 0.06, 0.08]
    assert [a["type"] for a in out] == ["mouse_down", "mouse_move", "mouse_move", "mouse_move", "mouse_move", "mouse_up"]


def test_compress_free_and_drag_mixed():
    """自由移动段压缩，拖动段保留。"""
    actions = [
        click(0.00),
        move(0.02), move(0.04), move(0.06), move(0.08),
        mdown(0.10),
        move(0.12), move(0.14), move(0.16),
        mup(0.18),
        click(0.20),
        move(0.22), move(0.24), move(0.26), move(0.28),
    ]
    out = compress_move_points(actions, 0.05)
    types = [a["type"] for a in out]
    assert types.count("mouse_move") == 2 + 3 + 2  # 自由段各 2 点，拖动段 3 点


def test_compress_min_interval_none_or_zero_noop():
    actions = [move(0.02), move(0.04), click(0.05)]
    assert compress_move_points(actions, None) == actions
    assert compress_move_points(actions, 0) == actions


def test_compress_preserves_key_actions():
    actions = [
        click(0.0),
        move(0.02), move(0.04), move(0.06), move(0.08),
        {"id": "B001", "type": "key", "key": "a", "time": 0.10},
    ]
    out = compress_move_points(actions, 0.05)
    assert [a["type"] for a in out][-1] == "key"
    assert out[-1]["key"] == "a"
