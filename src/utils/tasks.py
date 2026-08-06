"""任务管理：任务名称清理、代号解析、任务列表。"""
import json
import re
from pathlib import Path

from .config import TASKS_DIR


class TaskError(Exception):
    """任务代号解析相关错误。"""


def sanitize_name(name):
    """将任务名称转换为安全的文件名主干（非法字符/空白替换为下划线）。"""
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", str(name).strip())
    s = re.sub(r"\s+", "_", s)
    return s or "task"


def default_output_for(name):
    """录制默认输出路径：tasks/<名称>.json。"""
    return TASKS_DIR / ("%s.json" % sanitize_name(name))


def list_tasks(tasks_dir=None):
    """扫描任务目录，返回任务摘要列表（按文件名排序）。"""
    tasks_dir = Path(tasks_dir) if tasks_dir is not None else TASKS_DIR
    result = []
    if not tasks_dir.is_dir():
        return result
    for f in sorted(tasks_dir.glob("*.json")):
        try:
            with open(f, "r", encoding="utf-8-sig") as fh:
                task = json.load(fh)
        except Exception:
            continue
        actions = task.get("actions", [])
        times = [
            a.get("time", 0.0)
            for a in actions
            if isinstance(a, dict) and isinstance(a.get("time"), (int, float))
        ]
        duration = (max(times) - min(times)) if times else 0.0
        result.append({
            "name": task.get("name") or f.stem,
            "path": f,
            "speed": task.get("speed", 1),
            "actions": len(actions),
            "duration": duration,
        })
    return result


def format_task_list(tasks_dir=None):
    """生成可读的任务列表文本（代号 = 任务名称）。"""
    tasks = list_tasks(tasks_dir)
    if not tasks:
        return "（tasks 目录下暂无任务，请先执行 .\\smf record 录制）"
    lines = ["可用任务（代号 = 任务名称）："]
    lines.append("  %-22s %5s %6s %10s  %s" % ("代号", "倍速", "动作数", "时长(1x)", "文件"))
    for t in tasks:
        lines.append("  %-22s %5s %6d %9.2fs  %s" % (
            t["name"], t["speed"], t["actions"], t["duration"], t["path"]))
    return "\n".join(lines)


def resolve_task_file(arg, tasks_dir=None):
    """把用户输入解析为任务文件路径。

    支持：
      1) 显式文件路径（存在、含路径分隔符或以 .json 结尾）；相对文件名会尝试在任务目录下查找；
      2) 任务代号：优先 tasks/<代号>.json，其次按 JSON 的 name 字段匹配；
    找不到或匹配多个时抛出 TaskError（附可用任务列表）。
    """
    tasks_dir = Path(tasks_dir) if tasks_dir is not None else TASKS_DIR
    arg = str(arg).strip()
    if not arg:
        raise TaskError("任务代号不能为空")
    p = Path(arg)
    is_path = (
        p.suffix.lower() == ".json"
        or p.exists()
        or any(sep in arg for sep in ("/", "\\"))
    )
    if is_path:
        candidates = [p]
        if p.parent == Path("."):
            candidates.append(tasks_dir / p.name)
        for c in candidates:
            if c.exists():
                return c
        raise TaskError("任务文件不存在: %s" % arg)
    # 任务代号：优先 tasks/<代号>.json
    candidate = tasks_dir / ("%s.json" % sanitize_name(arg))
    if candidate.exists():
        return candidate
    # 其次按 JSON 的 name 字段匹配
    matches = []
    if tasks_dir.is_dir():
        for f in sorted(tasks_dir.glob("*.json")):
            try:
                with open(f, "r", encoding="utf-8-sig") as fh:
                    task = json.load(fh)
                if task.get("name") == arg:
                    matches.append(f)
            except Exception:
                continue
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise TaskError(
            "任务代号 \"%s\" 匹配到多个任务，请使用更明确的名称或直接指定文件路径。\n%s"
            % (arg, format_task_list(tasks_dir))
        )
    raise TaskError("未找到任务 \"%s\"。\n%s" % (arg, format_task_list(tasks_dir)))
