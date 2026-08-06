"""Player 回放准备：禁用 pyautogui 默认停顿。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pyautogui

from src.player import player as player_mod


def test_prepare_replay_disables_pause(monkeypatch):
    """回放前应把 pyautogui.PAUSE 清零，避免每个动作额外停顿 0.1s。"""
    old = pyautogui.PAUSE
    try:
        pyautogui.PAUSE = 0.5
        monkeypatch.setattr(player_mod, "setup_dpi_awareness", lambda: None)
        p = player_mod.Player.__new__(player_mod.Player)
        p._prepare_replay()
        assert pyautogui.PAUSE == 0
    finally:
        pyautogui.PAUSE = old
