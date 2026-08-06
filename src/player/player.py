"""Player：读取任务 JSON，沿统一时间轴按倍速执行。"""
import time

import pyautogui

from ..actions import ActionError, create_action
from ..utils.config import (
    MIN_MOVE_DURATION,
    MIN_REPLAY_SLOT,
    PLAY_START_DELAY_SECONDS,
    WAIT_CHUNK_SECONDS,
)
from ..utils.hotkey import StopHotkey
from ..utils.json_manager import summarize
from ..utils.system import countdown, setup_dpi_awareness


def compute_schedule(actions, speed):
    """纯函数：返回 [(index, scheduled_start)]，scheduled 为回放时钟秒数（从第一个动作起）。"""
    if not actions:
        return []
    t0 = actions[0].get("time", 0.0)
    schedule = []
    for i, a in enumerate(actions):
        t = a.get("time", t0)
        schedule.append((i, (t - t0) / speed))
    return schedule


class Player:
    """执行器：读取任务文件并按时间轴回放。s+d+f 紧急停止。"""

    def __init__(self, task, speed=None):
        self.task = task
        self.speed = float(speed) if speed else float(task.get("speed", 1))
        self.stop_requested = False
        self._hotkey = None

    def _prepare_replay(self):
        """回放环境准备：DPI 感知 + 禁用 pyautogui 每次注入后的默认停顿。

        回放节奏由时间轴调度器控制；pyautogui 默认 PAUSE=0.1 会让每个动作
        额外停顿 0.1s，导致 1x 回放明显长于录制时长，因此回放前清零。
        """
        setup_dpi_awareness()
        pyautogui.PAUSE = 0

    def start(self):
        self._prepare_replay()
        actions = self.task.get("actions", [])
        if not actions:
            print("任务没有动作，无需回放。")
            return
        print(summarize(self.task))
        print("即将以 %sx 倍速回放。请在倒计时内切换到目标窗口，同时按下 s+d+f 可紧急停止。" % self.speed)
        countdown(PLAY_START_DELAY_SECONDS, "准备回放")
        self._hotkey = StopHotkey(on_trigger=self._request_stop)
        self._hotkey.start()
        try:
            self._execute(actions)
        finally:
            self._hotkey.stop()
        if self.stop_requested:
            print("\n[已停止] 完成当前动作后由人工接管。")
        else:
            print("\n[完成] 回放结束。")

    def _request_stop(self):
        self.stop_requested = True

    def _execute(self, actions):
        schedule = compute_schedule(actions, self.speed)
        clock_start = time.time()
        for i, (idx, scheduled) in enumerate(schedule):
            if self.stop_requested:
                return
            action = actions[idx]
            self._sleep_until(scheduled, clock_start)
            if self.stop_requested:
                return
            atype = action.get("type")
            if atype == "mouse_move":
                self._execute_move(action, actions, idx)
            else:
                try:
                    create_action(action).execute()
                except ActionError as e:
                    print("\n[错误] 动作 %d 执行失败: %s" % (idx, e))
                    return

    def _execute_move(self, action, actions, idx):
        """连续移动点之间平滑移动；最后一个移动点快速到达，剩余时间由后续动作时间轴接管。"""
        nxt = actions[idx + 1] if idx + 1 < len(actions) else None
        if nxt is not None and nxt.get("type") == "mouse_move":
            slot = max((nxt.get("time", 0) - action.get("time", 0)) / self.speed, MIN_REPLAY_SLOT)
            create_action(action).execute(duration=slot)
        else:
            create_action(action).execute(duration=MIN_MOVE_DURATION)

    def _sleep_until(self, scheduled, clock_start):
        while True:
            remaining = scheduled - (time.time() - clock_start)
            if remaining <= 0:
                return
            step = min(WAIT_CHUNK_SECONDS, remaining)
            time.sleep(step)
            if self.stop_requested:
                return
