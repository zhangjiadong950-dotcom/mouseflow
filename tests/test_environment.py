"""回放前环境校验：录制环境与当前环境对比。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.system import environment_mismatch


RECORDED = {"screen_width": 1920, "screen_height": 1080, "scale": 150}


def test_identical_env_no_diff():
    assert environment_mismatch(RECORDED, dict(RECORDED)) == []


def test_resolution_diff():
    diffs = environment_mismatch(RECORDED, {"screen_width": 1366, "screen_height": 768, "scale": 150})
    assert len(diffs) == 2
    assert "屏幕宽度" in diffs[0]
    assert "屏幕高度" in diffs[1]


def test_scale_diff():
    diffs = environment_mismatch(RECORDED, {"screen_width": 1920, "screen_height": 1080, "scale": 100})
    assert len(diffs) == 1
    assert "缩放比例" in diffs[0]


def test_missing_fields_skipped():
    # 老任务可能只有部分字段：只对比存在的字段，不告警缺失
    assert environment_mismatch({"screen_width": 1920}, RECORDED) == []
    assert environment_mismatch({}, RECORDED) == []


def test_non_dict_recorded():
    assert environment_mismatch(None, RECORDED) == ["任务缺少环境信息"]
