"""任务管理：名称清理、代号解析、任务列表。"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils import tasks
from src.utils.tasks import (
    TaskError,
    default_output_for,
    format_task_list,
    list_tasks,
    resolve_task_file,
    sanitize_name,
)


def _write_task(dirpath, filename, name, **kw):
    task = {"name": name, "version": "1.0", "speed": 1, "actions": []}
    task.update(kw)
    p = Path(dirpath) / filename
    p.write_text(json.dumps(task, ensure_ascii=False), encoding="utf-8")
    return p


def test_sanitize_name():
    assert sanitize_name("video_task") == "video_task"
    assert sanitize_name("my task") == "my_task"
    assert sanitize_name("a/b\\c:d") == "a_b_c_d"
    assert sanitize_name("   ") == "task"
    assert sanitize_name("") == "task"


def test_default_output_for(tmp_path, monkeypatch):
    monkeypatch.setattr(tasks, "TASKS_DIR", tmp_path)
    assert default_output_for("my task") == tmp_path / "my_task.json"
    assert default_output_for("video") == tmp_path / "video.json"


def test_resolve_existing_path(tmp_path):
    f = _write_task(tmp_path, "a.json", "alpha")
    assert resolve_task_file(str(f), tmp_path) == f


def test_resolve_bare_filename_in_tasks_dir(tmp_path):
    f = _write_task(tmp_path, "alpha.json", "alpha")
    assert resolve_task_file("alpha.json", tmp_path) == f


def test_resolve_by_name(tmp_path):
    _write_task(tmp_path, "alpha.json", "alpha")
    assert resolve_task_file("alpha", tmp_path) == tmp_path / "alpha.json"


def test_resolve_by_name_field(tmp_path):
    # 文件名与 name 字段不同：按 name 字段匹配
    f = _write_task(tmp_path, "x.json", "beta")
    assert resolve_task_file("beta", tmp_path) == f


def test_resolve_not_found_raises(tmp_path):
    try:
        resolve_task_file("nope", tmp_path)
        assert False, "should raise"
    except TaskError:
        pass


def test_resolve_missing_path_raises(tmp_path):
    try:
        resolve_task_file(str(tmp_path / "missing.json"), tmp_path)
        assert False, "should raise"
    except TaskError:
        pass


def test_resolve_empty_raises(tmp_path):
    try:
        resolve_task_file("  ", tmp_path)
        assert False, "should raise"
    except TaskError:
        pass


def test_list_tasks(tmp_path):
    _write_task(tmp_path, "a.json", "alpha", speed=2,
                actions=[{"time": 0.0}, {"time": 5.0}])
    _write_task(tmp_path, "b.json", "beta")
    lst = list_tasks(tmp_path)
    names = [t["name"] for t in lst]
    assert names == ["alpha", "beta"]
    alpha = lst[0]
    assert alpha["actions"] == 2
    assert abs(alpha["duration"] - 5.0) < 1e-6
    assert alpha["path"] == Path(tmp_path) / "a.json"


def test_list_tasks_skips_broken_json(tmp_path):
    _write_task(tmp_path, "a.json", "alpha")
    (Path(tmp_path) / "broken.json").write_text("{not json", encoding="utf-8")
    lst = list_tasks(tmp_path)
    assert [t["name"] for t in lst] == ["alpha"]


def test_format_task_list_empty(tmp_path):
    assert "暂无任务" in format_task_list(tmp_path)


def test_format_task_list_contains_names(tmp_path):
    _write_task(tmp_path, "a.json", "alpha")
    text = format_task_list(tmp_path)
    assert "alpha" in text
    assert "代号" in text
