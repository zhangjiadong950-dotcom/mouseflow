"""Recorder：记录用户真实操作，生成任务 dict。"""
import threading
import time

from pynput import keyboard, mouse

from ..utils.compress import compress_move_points
from ..utils.config import (
    ALL_MODIFIERS,
    COMPRESS_MOVE_INTERVAL_FACTOR,
    DOUBLE_CLICK_GAP,
    DRAG_MOVE_THRESHOLD,
    KEY_HOLD_THRESHOLD,
    MAX_SAMPLE_RATE,
    MIN_POINT_SLOT,
    MOUSE_HOLD_THRESHOLD,
    RECORD_COUNTDOWN_SECONDS,
    STOP_COMBO,
)
from ..utils.keys import normalize_key
from ..utils.system import countdown, get_screen_info


class Recorder:
    """录制器。

    职责：记录鼠标移动（按倍速采样）、点击/双击/拖动/长按、滚轮、键盘按键/长按与组合键；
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
        self._key_holds = {}  # 已按下待判定 tap/hold 的按键: name -> {"t","idx","kind"}
        self._last_sample_t = None
        self._last_left_click = None  # (t, x, y) 最近一次左键点击（用于双击判定）
        self._mouse_hold = {}  # 已按下的鼠标按钮: button -> {"t","x","y","idx","replace"}
        self._mouse_listener = None
        self._key_listener = None

    # ---- 采样间隔：T = 倍速 M * 单点最小执行开销 K ----
    @property
    def sample_interval(self):
        interval = self.speed * MIN_POINT_SLOT
        min_interval = 1.0 / MAX_SAMPLE_RATE
        return max(interval, min_interval)

    # ---- 对外接口 ----
    def run(self, stop_input=None):
        """阻塞运行：倒计时 -> 监听 -> 直到 s+d+f 或外部 stop 指令停止 -> 返回任务 dict。

        stop_input: 可选文件对象；读取到 "stop" 行时触发结束（与 s+d+f 等效，
        供图形界面「停止录制」按钮通过子进程 stdin 优雅停止，保证任务正常保存）。
        """
        if stop_input is not None:
            threading.Thread(
                target=self._watch_stdin, args=(stop_input,), daemon=True
            ).start()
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

    def _watch_stdin(self, stop_input):
        """监听外部停止指令：读到 "stop" 行即触发结束（GUI「停止录制」按钮写入）。"""
        try:
            for line in stop_input:
                if line.strip().lower() == "stop":
                    self._stop_requested = True
                    self._stop_event.set()
                    return
        except Exception:
            pass

    def _finalize(self):
        for listener in (self._mouse_listener, self._key_listener):
            if listener is not None:
                try:
                    listener.stop()
                except Exception:
                    pass

    def build_task(self):
        # 自由移动段关键点压缩：保留点间隔 = 系数 × 采样间隔 T（始终保留每段首末点）
        min_interval = COMPRESS_MOVE_INTERVAL_FACTOR * self.speed * MIN_POINT_SLOT
        actions = compress_move_points(self.actions, min_interval)
        return {
            "name": self.name or "task",
            "version": "1.0",
            "speed": self.speed,
            "environment": get_screen_info(),
            "actions": actions,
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
        btn = getattr(button, "name", "left")
        if not pressed:
            self._handle_button_up(btn, x, y, t)
            return
        # 左键双击判定（第二次按下在间隔内且同坐标）
        if btn == "left" and self._last_left_click is not None:
            last_t, last_x, last_y = self._last_left_click
            if (t - last_t) <= DOUBLE_CLICK_GAP and (int(x), int(y)) == (last_x, last_y):
                replace_idx = self._find_click_index(btn, last_x, last_y, last_t)
                if replace_idx is not None:
                    self.actions[replace_idx] = {
                        "id": "A004", "type": "double_click",
                        "button": "left", "x": int(x), "y": int(y), "time": last_t,
                    }
                else:
                    self.actions.append(
                        {"id": "A004", "type": "double_click", "button": "left",
                         "x": int(x), "y": int(y), "time": t}
                    )
                self._last_left_click = None
                # 第二次按下本身作为 hold 记录（若其后拖动则补 mouse_down/up）
                self._mouse_hold[btn] = {
                    "t": t, "x": int(x), "y": int(y),
                    "idx": len(self.actions), "replace": False,
                }
                return
        aid = "A002" if btn == "left" else "A003"
        self.actions.append(
            {"id": aid, "type": "click", "button": btn, "x": int(x), "y": int(y), "time": t}
        )
        self._mouse_hold[btn] = {
            "t": t, "x": int(x), "y": int(y), "idx": None, "replace": True,
        }
        if btn == "left":
            self._last_left_click = (t, int(x), int(y))

    def _find_click_index(self, btn, x, y, t):
        """从后向前查找指定位置/时间的 click 动作下标（用于替换为双击/按下）。"""
        for i in range(len(self.actions) - 1, -1, -1):
            a = self.actions[i]
            if (
                a.get("type") == "click"
                and a.get("button") == btn
                and a.get("x") == x
                and a.get("y") == y
                and a.get("time") == t
            ):
                return i
        return None

    def _handle_button_up(self, btn, x, y, t):
        hold = self._mouse_hold.pop(btn, None)
        if hold is None:
            return
        duration = t - hold["t"]
        displacement = ((x - hold["x"]) ** 2 + (y - hold["y"]) ** 2) ** 0.5
        if duration <= MOUSE_HOLD_THRESHOLD and displacement <= DRAG_MOVE_THRESHOLD:
            return  # 快速点击：保持 click 动作
        # 长按 / 拖动：click 替换为 mouse_down，并追加 mouse_up
        down = {
            "id": "A006", "type": "mouse_down", "button": btn,
            "x": hold["x"], "y": hold["y"], "time": hold["t"],
        }
        if hold["replace"]:
            replace_idx = self._find_click_index(btn, hold["x"], hold["y"], hold["t"])
            if replace_idx is not None:
                self.actions[replace_idx] = down
            else:
                self.actions.append(down)
        else:
            self.actions.insert(hold["idx"], down)
        self.actions.append(
            {"id": "A007", "type": "mouse_up", "button": btn,
             "x": int(x), "y": int(y), "time": t}
        )
        if btn == "left":
            self._last_left_click = None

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
        if name_l in self._pressed:
            # 长按自动重复：字符继续记录为 tap（保留自动重复）；修饰键/特殊键已缓冲，忽略重复
            if kind == "char":
                self.actions.append({"id": "B001", "type": "key", "key": name, "time": t})
            return
        self._pressed.add(name_l)
        if name_l in ALL_MODIFIERS:
            # 修饰键：缓冲，松开时判定 tap / hold / chord
            self._key_holds[name_l] = {"t": t, "idx": len(self.actions), "kind": kind}
            return
        # 非修饰键按下：Shift 视为参与本次按键（折叠进字符大小写或组合键），不再单独记录
        self._key_holds.pop("shift", None)
        hotkey_mods = [m for m in ("ctrl", "alt", "win") if m in self._pressed]
        if hotkey_mods:
            main = name.lower() if kind == "char" else name
            mods = hotkey_mods
            if "shift" in self._pressed:
                mods = mods + ["shift"]
            self.actions.append(
                {"id": "B003", "type": "hotkey", "keys": mods + [main], "time": t}
            )
            for m in mods:
                self._key_holds.pop(m, None)
            return
        if kind == "char":
            # 字符：立即记录为 tap（长按自动重复由重复事件保留）
            self.actions.append({"id": "B001", "type": "key", "key": name, "time": t})
        else:
            # 特殊键（Enter/退格/方向键等）：缓冲，松开时判定 tap / hold
            self._key_holds[name_l] = {"t": t, "idx": len(self.actions), "kind": kind}

    def _on_key_release(self, key):
        _, name = normalize_key(key)
        name_l = name.lower()
        if self._stop_requested:
            self._pressed.discard(name_l)
            self._key_holds.pop(name_l, None)
            return
        hold = self._key_holds.pop(name_l, None)
        if hold is not None:
            self._finish_key_hold(name_l, hold)
        self._pressed.discard(name_l)

    def _finish_key_hold(self, name_l, hold):
        """松开按键时判定 tap / hold：
        - 期间产生了其他动作或按得够久 -> key_down + key_up（长按，如多选时按住 Ctrl）；
        - 修饰键与其他键构成组合但无动作 -> 不记录；
        - 否则为快速点按 -> 记录独立按键（如 Shift 切换输入法）。"""
        t = self._t()
        duration = t - hold["t"]
        actions_during = len(self.actions) - hold["idx"] > 0
        if actions_during or duration > KEY_HOLD_THRESHOLD:
            self.actions.insert(
                hold["idx"],
                {"id": "B004", "type": "key_down", "key": name_l, "time": hold["t"]},
            )
            self.actions.append({"id": "B005", "type": "key_up", "key": name_l, "time": t})
        elif name_l in ALL_MODIFIERS and len(self._pressed) > 1:
            # 组合未完成：不单独记录，剩余修饰键一并清除
            for m in list(self._key_holds):
                if m in ALL_MODIFIERS:
                    self._key_holds.pop(m, None)
        else:
            # 快速点按：记录为独立按键
            self.actions.append(
                {"id": "B002", "type": "key", "key": name_l, "time": hold["t"]}
            )
