"""CLI 辅助函数：交互选择任务代号。"""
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
