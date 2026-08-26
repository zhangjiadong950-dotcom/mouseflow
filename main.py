#!/usr/bin/env python3
"""SmartMouseFlow 命令行入口。

用法示例：
  python main.py record --name video_task            # 录制，自动保存为 tasks/video_task.json
  python main.py list                                # 列出已保存的任务（代号）
  python main.py play video_task                     # 按代号回放
  python main.py play tasks/video_task.json          # 按文件路径回放
  python main.py info video_task                     # 查看任务摘要
  python main.py validate video_task                 # 校验任务 JSON
  python main.py gui                                 # 启动图形界面（按钮式操作，推荐）
  python main.py play video_task --force             # 回放并跳过环境确认（供 GUI 使用）
  python main.py record --watch-stdin                # 录制并监听 stdin 的 stop 指令（供 GUI「停止录制」按钮使用）
"""
import argparse
import sys

from src.player.player import Player
from src.recorder.recorder import Recorder
from src.utils.config import DEFAULT_SPEED, SPEED_CHOICES, VERSION
from src.utils.json_manager import JsonError, load, save, summarize, validate
from src.utils.system import environment_mismatch, get_screen_info, setup_dpi_awareness
from src.utils.tasks import TaskError, default_output_for, format_task_list, list_tasks, resolve_task_file


def cmd_record(args):
    setup_dpi_awareness()
    speed = args.speed if args.speed else _prompt_speed()
    name = args.name
    if not name:
        name = input("任务名称（代号，直接回车使用默认 \"task\"）: ").strip() or "task"
    output = args.output or str(default_output_for(name))
    print("任务名称: %s  回放倍速: %sx  输出文件: %s" % (name, speed, output))
    rec = Recorder(speed=speed, name=name)
    stop_input = sys.stdin if args.watch_stdin else None
    task = rec.run(stop_input=stop_input)
    save(task, output)
    print("\n任务已保存: %s" % output)
    print(summarize(task))


def _prompt_speed():
    choices = "/".join(str(s) for s in SPEED_CHOICES)
    while True:
        raw = input("请选择回放倍速 [%s]（默认 %s）: " % (choices, DEFAULT_SPEED)).strip()
        if not raw:
            return DEFAULT_SPEED
        try:
            v = float(raw)
            if v > 0:
                return v
        except ValueError:
            pass
        print("输入无效，请输入正数倍速。")


def _prompt_task():
    """交互选择要回放的任务：返回任务代号/路径，取消返回 None。"""
    tasks = list_tasks()
    print(format_task_list())
    if not tasks:
        return None
    while True:
        raw = input("\n请输入要回放的任务代号或序号（回车取消）: ").strip()
        if not raw:
            return None
        if raw.isdigit():
            idx = int(raw)
            if 1 <= idx <= len(tasks):
                return str(tasks[idx - 1]["path"])
            print("序号无效，请输入 1-%d。" % len(tasks))
            continue
        return raw


def _resolve_or_exit(arg):
    try:
        return resolve_task_file(arg)
    except TaskError as e:
        print("[错误] %s" % e)
        sys.exit(1)


def _load_or_exit(path):
    try:
        return load(path)
    except JsonError as e:
        print("[错误] %s" % e)
        sys.exit(1)


def _confirm_environment(task):
    """回放前环境校验：环境与录制时不一致时警告并询问是否继续。返回 True 表示可回放。"""
    env = task.get("environment")
    if not isinstance(env, dict):
        print("[提示] 任务缺少环境信息，跳过环境校验。")
        return True
    diffs = environment_mismatch(env, get_screen_info())
    if not diffs:
        return True
    print("[警告] 当前环境与录制时不一致，坐标可能偏移：")
    for d in diffs:
        print("  - %s" % d)
    raw = input("是否仍继续回放？输入 y 继续，直接回车取消: ").strip().lower()
    return raw == "y"


def cmd_play(args):
    setup_dpi_awareness()
    task_arg = args.task
    if not task_arg:
        task_arg = _prompt_task()
        if task_arg is None:
            print("已取消回放。")
            return
    path = _resolve_or_exit(task_arg)
    print("回放任务: %s" % path)
    task = _load_or_exit(path)
    issues = validate(task)
    if issues:
        print("[警告] 任务存在以下问题，仍尝试回放：")
        for issue in issues:
            print("  - %s" % issue)
    if not args.force and not _confirm_environment(task):
        print("已取消回放。")
        return
    Player(task, speed=args.speed).start()


def cmd_info(args):
    path = _resolve_or_exit(args.task)
    task = _load_or_exit(path)
    print("文件: %s" % path)
    print(summarize(task))


def cmd_validate(args):
    path = _resolve_or_exit(args.task)
    task = _load_or_exit(path)
    issues = validate(task)
    if issues:
        print("校验未通过：")
        for issue in issues:
            print("  - %s" % issue)
        sys.exit(1)
    print("校验通过 OK (%s)" % path)


def cmd_list(args):
    print(format_task_list())


def cmd_gui(args):
    """启动图形界面（按钮式操作）。"""
    from src.gui.app import run
    run()


def build_parser():
    parser = argparse.ArgumentParser(
        prog="smf",
        description="SmartMouseFlow - Windows 桌面自动化工作流系统",
    )
    parser.add_argument("--version", action="version", version="SmartMouseFlow %s" % VERSION)
    sub = parser.add_subparsers(dest="command", required=True)

    p_record = sub.add_parser("record", help="录制鼠标键盘操作")
    p_record.add_argument("--output", "-o", default=None, help="输出 JSON 文件路径（默认 tasks/<任务名称>.json）")
    p_record.add_argument("--name", "-n", default=None, help="任务名称（代号），不指定则交互询问")
    p_record.add_argument("--speed", type=float, default=None, help="回放倍速（不指定则交互询问）")
    p_record.add_argument("--watch-stdin", action="store_true",
                          help="监听 stdin 的 stop 指令以结束录制（供图形界面「停止录制」按钮使用）")
    p_record.set_defaults(func=cmd_record)

    p_play = sub.add_parser("play", help="回放任务（支持任务代号或文件路径，不指定则交互选择）")
    p_play.add_argument("task", nargs="?", default=None, help="任务代号或 JSON 文件路径")
    p_play.add_argument("--speed", type=float, default=None, help="覆盖任务内的回放倍速")
    p_play.add_argument("--force", action="store_true",
                        help="跳过回放前环境确认（供图形界面使用，界面已自行确认）")
    p_play.set_defaults(func=cmd_play)

    p_info = sub.add_parser("info", help="查看任务摘要（支持任务代号或文件路径）")
    p_info.add_argument("task", help="任务代号或 JSON 文件路径")
    p_info.set_defaults(func=cmd_info)

    p_validate = sub.add_parser("validate", help="校验任务 JSON（支持任务代号或文件路径）")
    p_validate.add_argument("task", help="任务代号或 JSON 文件路径")
    p_validate.set_defaults(func=cmd_validate)

    p_list = sub.add_parser("list", help="列出已保存的任务（代号）")
    p_list.set_defaults(func=cmd_list)

    p_gui = sub.add_parser("gui", help="启动图形界面（按钮式操作，推荐新手使用）")
    p_gui.set_defaults(func=cmd_gui)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
