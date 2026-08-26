"""任务 JSON 的保存、读取与校验。"""
import json
from pathlib import Path


class JsonError(Exception):
    """任务文件相关错误（文件不存在 / JSON 格式错误）。"""


def save(task, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(task, f, ensure_ascii=False, indent=2)


def load(path):
    path = Path(path)
    if not path.exists():
        raise JsonError("任务文件不存在: %s" % path)
    try:
        with open(path, "r", encoding="utf-8-sig") as f:  # ?? UTF-8 BOM
            return json.load(f)
    except json.JSONDecodeError as e:
        raise JsonError(
            "任务文件 JSON 格式错误: %s (第 %d 行 第 %d 列)" % (path, e.lineno, e.colno)
        ) from e


def validate(task):
    """校验任务结构，返回问题列表（list[str]），空列表表示通过。"""
    issues = []
    if not isinstance(task, dict):
        return ["任务顶层必须是 JSON 对象"]
    if not isinstance(task.get("name"), str) or not task.get("name"):
        issues.append("缺少 name 字段（任务名称）")
    if not isinstance(task.get("version"), str):
        issues.append("缺少 version 字段")
    speed = task.get("speed", 1)
    if not isinstance(speed, (int, float)) or speed <= 0:
        issues.append("speed 必须为正数")
    actions = task.get("actions")
    if not isinstance(actions, list):
        issues.append("缺少 actions 数组")
        return issues
    prev_time = None
    for i, a in enumerate(actions):
        prefix = "actions[%d]" % i
        if not isinstance(a, dict):
            issues.append("%s 必须是对象" % prefix)
            continue
        atype = a.get("type")
        if not isinstance(atype, str) or not atype:
            issues.append("%s 缺少 type 字段" % prefix)
            continue
        if atype in ("mouse_move", "click", "double_click", "scroll"):
            if not isinstance(a.get("x"), (int, float)) or not isinstance(a.get("y"), (int, float)):
                issues.append("%s (%s) 缺少有效的 x/y 坐标" % (prefix, atype))
        if atype in ("click", "double_click", "mouse_down", "mouse_up"):
            if a.get("button") not in (None, "left", "right", "middle"):
                issues.append("%s (%s) button 无效" % (prefix, atype))
        if atype == "scroll":
            if not isinstance(a.get("dy"), (int, float)):
                issues.append("%s (scroll) 缺少 dy" % prefix)
        if atype in ("mouse_down", "mouse_up"):
            if not isinstance(a.get("x"), (int, float)) or not isinstance(a.get("y"), (int, float)):
                issues.append("%s (%s) 缺少有效的 x/y 坐标" % (prefix, atype))
        if atype == "key":
            if not isinstance(a.get("key"), str) or not a.get("key"):
                issues.append("%s (key) 缺少 key" % prefix)
        if atype == "text":
            if not isinstance(a.get("text"), str):
                issues.append("%s (text) 缺少 text" % prefix)
        if atype == "hotkey":
            keys = a.get("keys")
            if not isinstance(keys, list) or not keys or not all(isinstance(k, str) for k in keys):
                issues.append("%s (hotkey) 缺少 keys 列表" % prefix)
        if atype in ("key_down", "key_up"):
            if not isinstance(a.get("key"), str) or not a.get("key"):
                issues.append("%s (%s) 缺少 key" % (prefix, atype))
        if atype == "wait":
            d = a.get("duration")
            if d is not None and (not isinstance(d, (int, float)) or d < 0):
                issues.append("%s (wait) duration 必须为非负数" % prefix)
        t = a.get("time")
        if t is not None:
            if not isinstance(t, (int, float)):
                issues.append("%s time 必须为数字" % prefix)
            elif prev_time is not None and t < prev_time:
                issues.append("%s time 小于前一动作（时间必须非递减）" % prefix)
            else:
                prev_time = t
    return issues


def summarize(task):
    """生成任务摘要文本。"""
    actions = task.get("actions", [])
    series = {"A": 0, "B": 0, "C": 0, "D": 0, "?": 0}
    for a in actions:
        aid = str(a.get("id", ""))
        key = aid[:1] if aid[:1] in series else "?"
        series[key] += 1
    env = task.get("environment", {})
    total = 0.0
    times = [a.get("time", 0.0) for a in actions if isinstance(a.get("time"), (int, float))]
    if times:
        total = max(times) - min(times)
    return "\n".join([
        "任务名称 : %s" % task.get("name", "未命名"),
        "版本     : %s" % task.get("version", "?"),
        "回放倍速 : %sx" % task.get("speed", 1),
        "环境     : %sx%s @%s%%" % (
            env.get("screen_width", "?"), env.get("screen_height", "?"), env.get("scale", "?")),
        "动作总数 : %d (A:%d B:%d C:%d D:%d 其他:%d)" % (
            len(actions), series["A"], series["B"], series["C"], series["D"], series["?"]),
        "总时长   : %.2f 秒 (1x)" % total,
    ])
