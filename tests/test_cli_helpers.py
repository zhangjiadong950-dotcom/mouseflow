"""CLI 辅助函数：交互选择任务代号、环境确认。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import main as main_mod


def test_prompt_task_selects_by_name(monkeypatch):
    monkeypatch.setattr(main_mod, "list_tasks", lambda: [{"name": "alpha", "path": "P"}])
    monkeypatch.setattr(main_mod, "format_task_list", lambda: "list")
    monkeypatch.setattr("builtins.input", lambda *a: "alpha")
    assert main_mod._prompt_task() == "alpha"


def test_prompt_task_selects_by_index(monkeypatch):
    tasks = [
        {"name": "alpha", "path": "/x/alpha.json"},
        {"name": "beta", "path": "/x/beta.json"},
    ]
    monkeypatch.setattr(main_mod, "list_tasks", lambda: tasks)
    monkeypatch.setattr(main_mod, "format_task_list", lambda: "list")
    monkeypatch.setattr("builtins.input", lambda *a: "2")
    assert main_mod._prompt_task() == "/x/beta.json"


def test_prompt_task_cancel(monkeypatch):
    monkeypatch.setattr(main_mod, "list_tasks", lambda: [{"name": "alpha", "path": "P"}])
    monkeypatch.setattr(main_mod, "format_task_list", lambda: "list")
    monkeypatch.setattr("builtins.input", lambda *a: "")
    assert main_mod._prompt_task() is None


def test_prompt_task_no_tasks(monkeypatch):
    monkeypatch.setattr(main_mod, "list_tasks", lambda: [])
    monkeypatch.setattr(main_mod, "format_task_list", lambda: "list")
    assert main_mod._prompt_task() is None


# ---- 回放前环境校验 ----
def test_confirm_environment_ok(monkeypatch):
    """环境一致时不询问，直接放行。"""
    monkeypatch.setattr(main_mod, "get_screen_info", lambda: {
        "screen_width": 1920, "screen_height": 1080, "scale": 150})
    called = {"n": 0}

    def fake_input(*a):
        called["n"] += 1
        return "y"

    monkeypatch.setattr("builtins.input", fake_input)
    assert main_mod._confirm_environment({"environment": {
        "screen_width": 1920, "screen_height": 1080, "scale": 150}}) is True
    assert called["n"] == 0  # 没有询问


def test_confirm_environment_mismatch_continue(monkeypatch):
    monkeypatch.setattr(main_mod, "get_screen_info", lambda: {
        "screen_width": 1366, "screen_height": 768, "scale": 150})
    monkeypatch.setattr("builtins.input", lambda *a: "y")
    assert main_mod._confirm_environment({"environment": {
        "screen_width": 1920, "screen_height": 1080, "scale": 150}}) is True


def test_confirm_environment_mismatch_cancel(monkeypatch):
    monkeypatch.setattr(main_mod, "get_screen_info", lambda: {
        "screen_width": 1366, "screen_height": 768, "scale": 150})
    monkeypatch.setattr("builtins.input", lambda *a: "")
    assert main_mod._confirm_environment({"environment": {
        "screen_width": 1920, "screen_height": 1080, "scale": 150}}) is False


def test_confirm_environment_missing_env(monkeypatch):
    assert main_mod._confirm_environment({"actions": []}) is True
