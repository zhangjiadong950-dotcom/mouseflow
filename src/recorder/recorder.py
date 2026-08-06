"""Recorder：记录用户真实操作，生成任务 dict。"""
import threading
import time

from pynput import keyboard, mouse

from ..utils.config import (
    ALL_MODIFIERS,
    DOUBLE_CLICK_GAP,
    MAX_SAMPLE_RATE,
    MIN_POINT_SLOT,
    RECORD_COUNTDOWN_SECONDS,
    STOP_COMBO,
)
from ..utils.keys import normalize_key
from ..utils.system import countdown, get_screen_info


class Recorder:
    """录制器。

    职责：记录鼠标移动（按倍速采样）、点击、滚轮、键盘按键与组合键；
    同时按下 s+d+f 结束录制并生成任务。
    不负责：执行动作、判断流程、修改任务（单一职责）。
    """

    def __init__(self, speed=1, name=None):
        self.speed = float(speed)
        self.name = name
        self.actions = []
        self.start_time = None
        self._stop_requested = False
        self._stop_event = threading.Event()
        self._pressed = set()
        self._pending_mods = {}  # 已按下但尚未决定是否单独记录的修饰键: name -> press_time
        self._last_sample_t = None
        self._last_left_click = None
        self._mouse_listener = None
        self._key_listener = None

    # ---- 采样间隔：T = 倍速 M * 单点最小执行开销 K ----
    @property
    def sample_interval(self):
        interval = self.speed * MIN_POINT_SLOT
        min_interval = 1.0 / MAX_SAMPLE_RATE
        return max(interval, min_interval)

    # ---- 对外接口 ----
    def run(self):
        """阻塞运行：倒计时 -> 监听 -> 直到 s+d+f 停止 -> 返回任务 dict。"""
        countdown(RECORD_COUNTDOWN_SECONDS, "准备开始录制")
        self.start_time = time.time()
        self._mouse_listener = mouse.Listener(
            on_move=self._on_move, on_click=self._on_click, on_scroll=self._on_scroll
        )
        self._key_listener = keyboard.Listener(
            on_press=self._on_key_press, on_release=self._on_key_release
        )
        self._mouse_listener.daemon = True
        self._key_listener.daemon = True
        self._mouse_listener.start()
        self._key_listener.start()
        print("已开始录制... 同时按下 s+d+f 结束录制")
        self._stop_event.wait()
        self._finalize()
        print("录制结束")
        return self.build_task()

    def _finalize(self):
        for listener in (self._mouse_listener, self._key_listener):
            if listener is not None:
                try:
                    listener.stop()
                except Exception:
                    pass

    def build_task(self):
        return {
            "name": self.name or "task",
            "version": "1.0",
            "speed": self.speed,
            "environment": get_screen_info(),
            "actions": self.actions,
        }

    def _t(self):
        return round(time.time() - self.start_time, 3)

    # ---- 停止组合键 ----
    def _check_stop(self, name, t):
        if name in STOP_COMBO:
            self._pressed.add(name)
            if set(STOP_COMBO).issubset(self._pressed):
                self._stop_requested = True
                self._stop_event.set()
                self._cleanup_stop_keys(t)
                return True
        return False

    def _cleanup_stop_keys(self, t):
        """删除触发停止前 1 秒内误录的 s/d/f 按键（避免任务末尾混入停止键）。"""
        cutoff = t - 1.0
        while self.actions:
            last = self.actions[-1]
            if (
                last.get("type") == "key"
                and last.get("key") in STOP_COMBO
                and last.get("time", 0) >= cutoff
            ):
                self.actions.pop()
            else:
                break

    # ---- 鼠标事件 ----
    def _on_move(self, x, y):
        if self._stop_requested:
            return
        t = self._t()
        if self._last_sample_t is None or (t - self._last_sample_t) >= self.sample_interval:
            self.actions.append(
                {"id": "A001", "type": "mouse_move", "x": int(x), "y": int(y), "time": t}
            )
            self._last_sample_t = t

    def _on_click(self, x, y, button, pressed):
        if self._stop_requested:
            return
        t = self._t()
        if not pressed:
            return
        btn = getattr(button, "name", "left")
        if btn == "left" and self._last_left_click is not None:
            last_t, last_x, last_y = self._last_left_click
            if (t - last_t) <= DOUBLE_CLICK_GAP and (int(x), int(y)) == (last_x, last_y):
                if (
                    self.actions
                    and self.actions[-1].get("type") == "click"
                    and self.actions[-1].get("button") == "left"
                ):
                    self.actions[-1] = {
                        "id": "A004", "type": "double_click",
                        "button": "left", "x": int(x), "y": int(y), "time": last_t,
                    }
                else:
                    self.actions.append(
                        {"id": "A004", "type": "double_click", "button": "left",
                         "x": int(x), "y": int(y), "time": t}
                    )
                self._last_left_click = None
                return
        aid = "A002" if btn == "left" else "A003"
        self.actions.append(
            {"id": aid, "type": "click", "button": btn, "x": int(x), "y": int(y), "time": t}
        )
        if btn == "left":
            self._last_left_click = (t, int(x), int(y))

    def _on_scroll(self, x, y, dx, dy):
        if self._stop_requested:
            return
        t = self._t()
        self.actions.append(
            {"id": "A005", "type": "scroll", "x": int(x), "y": int(y),
             "dx": int(dx), "dy": int(dy), "time": t}
        )

    # ---- 键盘事件 ----
    def _on_key_press(self, key):
        t = self._t()
        kind, name = normalize_key(key)
        name_l = name.lower()
        if self._check_stop(name_l, t):
            return
        if self._stop_requested:
            return
        if name_l in ALL_MODIFIERS:
            self._pressed.add(name_l)
            # 修饰键先缓冲：若随后参与字符大小写或组合键则不单独记录；
            # 若单独按下并松开（如 Shift 切换输入法），在松开时记录为独立按键。
            if not (self._pressed - {name_l}):
                self._pending_mods[name_l] = t
            else:
                # 已有其他键按住：本次修饰键构成组合，清空缓冲避免误录
                self._pending_mods.clear()
            return
        self._pressed.add(name_l)
        # 修饰键已参与本次按键（字符大小写 / 组合键），不再单独记录
        self._pending_mods.clear()

        hotkey_mods = [m for m in ("ctrl", "alt", "win") if m in self._pressed]
        if hotkey_mods:
            main = name.lower() if kind == "char" else name
            mods = hotkey_mods
            if "shift" in self._pressed:
                mods = mods + ["shift"]
            self.actions.append(
                {"id": "B003", "type": "hotkey", "keys": mods + [main], "time": t}
            )
            return

        if kind == "char":
            self.actions.append({"id": "B001", "type": "key", "key": name, "time": t})
        else:
            self.actions.append({"id": "B002", "type": "key", "key": name, "time": t})

    def _on_key_release(self, key):
        _, name = normalize_key(key)
        name_l = name.lower()
        if self._stop_requested:
            self._pressed.discard(name_l)
            self._pending_mods.pop(name_l, None)
            return
        if name_l in ALL_MODIFIERS:
            # 纯修饰键点击（如 Shift 切换输入法）：按下到松开期间没有其他按键参与，
            # 记录为独立按键，回放时用 pyautogui.press() 还原（如触发 IME 中英文切换）。
            if name_l in self._pending_mods and len(self._pressed) == 1:
                t = self._pending_mods.pop(name_l)
                self.actions.append(
                    {"id": "B002", "type": "key", "key": name_l, "time": t}
                )
            else:
                self._pending_mods.pop(name_l, None)
            self._pressed.discard(name_l)
        else:
            self._pressed.discard(name_l)
