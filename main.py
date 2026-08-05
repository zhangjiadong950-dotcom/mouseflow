#!/usr/bin/env python3
"""SmartMouseFlow 命令行入口。

用法示例：
  python main.py record --name video_task --output tasks/video_task.json
  python main.py play tasks/video_task.json
  python main.py info tasks/video_task.json
  python main.py validate tasks/video_task.json
"""
import argparse
import sys

from src.player.player import Player
from src.recorder.recorder import Recorder
from src.utils.config import DEFAULT_OUTPUT, DEFAULT_SPEED, SPEED_CHOICES, VERSION
from src.utils.json_manager import JsonError, load, save, summarize, validate
from src.utils.system import setup_dpi_awareness


def cmd_record(args):
    setup_dpi_awareness()
    speed = args.speed if args.speed else _prompt_speed()
    name = args.name
    if not name:
        name = input("任务名称（直接回车使用默认）: ").strip() or "task"
    output = args.output
    print("回放倍速: %sx  输出文件: %s" % (speed, output))
    rec = Recorder(speed=speed, name=name)
    task = rec.run()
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


def _load_or_exit(path):
    try:
        return load(path)
    except JsonError as e:
        print("[错误] %s" % e)
        sys.exit(1)


def cmd_play(args):
    setup_dpi_awareness()
    task = _load_or_exit(args.task)
    issues = validate(task)
    if issues:
        print("[警告] 任务存在以下问题，仍尝试回放：")
        for issue in issues:
            print("  - %s" % issue)
    Player(task, speed=args.speed).start()


def cmd_info(args):
    task = _load_or_exit(args.task)
    print(summarize(task))


def cmd_validate(args):
    task = _load_or_exit(args.task)
    issues = validate(task)
    if issues:
        print("校验未通过：")
        for issue in issues:
            print("  - %s" % issue)
        sys.exit(1)
    print("校验通过 OK")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="smf",
        description="SmartMouseFlow - Windows 桌面自动化工作流系统",
    )
    parser.add_argument("--version", action="version", version="SmartMouseFlow %s" % VERSION)
    sub = parser.add_subparsers(dest="command", required=True)

    p_record = sub.add_parser("record", help="录制鼠标键盘操作")
    p_record.add_argument("--output", "-o", default=str(DEFAULT_OUTPUT), help="输出 JSON 文件路径")
    p_record.add_argument("--name", "-n", default=None, help="任务名称")
    p_record.add_argument("--speed", type=float, default=None, help="回放倍速（不指定则交互询问）")
    p_record.set_defaults(func=cmd_record)

    p_play = sub.add_parser("play", help="回放任务")
    p_play.add_argument("task", help="任务 JSON 文件路径")
    p_play.add_argument("--speed", type=float, default=None, help="覆盖任务内的回放倍速")
    p_play.set_defaults(func=cmd_play)

    p_info = sub.add_parser("info", help="查看任务摘要")
    p_info.add_argument("task", help="任务 JSON 文件路径")
    p_info.set_defaults(func=cmd_info)

    p_validate = sub.add_parser("validate", help="校验任务 JSON")
    p_validate.add_argument("task", help="任务 JSON 文件路径")
    p_validate.set_defaults(func=cmd_validate)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
