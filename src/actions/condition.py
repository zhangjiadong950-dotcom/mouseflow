"""C 系列：条件动作。"""
import time

from .base import Action


class WaitAction(Action):
    type = "wait"

    def execute(self):
        # 时间轴推进由 Player 负责；若手写任务带 duration 字段，则在此额外等待
        duration = self.data.get("duration")
        if duration:
            time.sleep(duration)
