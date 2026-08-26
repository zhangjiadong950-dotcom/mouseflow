"""system 工具测试：倒计时输出逐行可实时读取（GUI 管道按行回显）。"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import system


def test_countdown_outputs_lines(monkeypatch, capsys):
    """倒计时逐行输出（每行带换行），GUI 按行读取可实时显示，不再攒到进程结束。"""
    monkeypatch.setattr(system, "beep", lambda *a, **k: None)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    system.countdown(3, "准备开始录制")
    out = capsys.readouterr().out
    lines = [l for l in out.splitlines() if l.strip()]
    assert lines == [
        "准备开始录制 3 秒...",
        "准备开始录制 2 秒...",
        "准备开始录制 1 秒...",
    ]


def test_countdown_no_carriage_return(monkeypatch, capsys):
    """输出不使用 \\r 单行刷新（旧实现会导致 GUI 管道缓冲、倒计时不实时显示）。"""
    monkeypatch.setattr(system, "beep", lambda *a, **k: None)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    system.countdown(2, "即将开始")
    out = capsys.readouterr().out
    assert "\r" not in out
