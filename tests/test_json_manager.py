import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.json_manager import JsonError, load, save, validate


def make_task():
    return {
        "name": "demo",
        "version": "1.0",
        "speed": 1,
        "environment": {"screen_width": 1920, "screen_height": 1080, "scale": 150},
        "actions": [
            {"id": "A001", "type": "mouse_move", "x": 100, "y": 200, "time": 0.0},
            {"id": "A002", "type": "click", "x": 100, "y": 200, "button": "left", "time": 0.3},
            {"id": "B002", "type": "key", "key": "enter", "time": 0.8},
            {"id": "C001", "type": "wait", "time": 1.5},
        ],
    }


def test_roundtrip():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.json")
        save(make_task(), p)
        loaded = load(p)
        assert loaded["name"] == "demo"
        assert len(loaded["actions"]) == 4
        assert loaded["actions"][1]["type"] == "click"


def test_save_creates_dir():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "sub", "t.json")
        save(make_task(), p)
        assert os.path.exists(p)


def test_load_missing():
    try:
        load(os.path.join(tempfile.gettempdir(), "no_such_task_xyz.json"))
        assert False, "should raise"
    except JsonError:
        pass


def test_load_bad_json():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "bad.json")
        with open(p, "w", encoding="utf-8") as f:
            f.write("{not valid json")
        try:
            load(p)
            assert False, "should raise"
        except JsonError:
            pass


def test_validate_ok():
    assert validate(make_task()) == []


def test_validate_missing_xy():
    t = make_task()
    t["actions"][0].pop("x")
    issues = validate(t)
    assert any("x/y" in i for i in issues)


def test_validate_decreasing_time():
    t = make_task()
    t["actions"][2]["time"] = 0.2
    issues = validate(t)
    assert any("非递减" in i for i in issues)


def test_validate_speed():
    t = make_task()
    t["speed"] = 0
    issues = validate(t)
    assert any("speed" in i for i in issues)


def test_validate_unknown_type_ok():
    # 未知动作类型不阻止校验（为未来扩展预留），但缺少必需字段会报错
    t = make_task()
    t["actions"].append({"id": "D001", "type": "vision", "time": 2.0})
    assert validate(t) == []


def test_validate_wait_duration_ok():
    t = make_task()
    t["actions"].append({"id": "C001", "type": "wait", "time": 2.0, "duration": 3})
    assert validate(t) == []


def test_validate_wait_duration_negative():
    t = make_task()
    t["actions"].append({"id": "C001", "type": "wait", "time": 2.0, "duration": -1})
    issues = validate(t)
    assert any("duration" in i for i in issues)


def test_validate_wait_duration_not_number():
    t = make_task()
    t["actions"].append({"id": "C001", "type": "wait", "time": 2.0, "duration": "3s"})
    issues = validate(t)
    assert any("duration" in i for i in issues)
