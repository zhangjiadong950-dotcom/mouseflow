"""系统相关：DPI 感知、屏幕信息、提示音、倒计时。"""
import ctypes
import platform
import time
from datetime import datetime

import pyautogui


def setup_dpi_awareness():
    """设置进程 DPI 感知，保证录制与回放使用一致的坐标空间。"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_DPI_AWARE
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def get_scale_percent():
    try:
        return int(ctypes.windll.shcore.GetScaleFactorForDevice(0))
    except Exception:
        try:
            dpi = ctypes.windll.user32.GetDpiForSystem()
            return int(round(dpi / 96 * 100))
        except Exception:
            return 100


def get_screen_info():
    w, h = pyautogui.size()
    return {
        "screen_width": int(w),
        "screen_height": int(h),
        "scale": get_scale_percent(),
        "os": "%s %s" % (platform.system(), platform.release()),
        "recorded_at": datetime.now().isoformat(timespec="seconds"),
    }


# 参与回放前环境校验的字段（缺字段的老任务不告警，只对比存在的字段）
_ENV_COMPARE_FIELDS = (
    ("screen_width", "屏幕宽度"),
    ("screen_height", "屏幕高度"),
    ("scale", "缩放比例"),
)


def environment_mismatch(recorded, current):
    """对比录制环境与当前环境，返回差异描述列表（空列表表示一致）。"""
    diffs = []
    if not isinstance(recorded, dict):
        return ["任务缺少环境信息"]
    for key, label in _ENV_COMPARE_FIELDS:
        rv = recorded.get(key)
        cv = current.get(key)
        if rv is None or cv is None:
            continue
        try:
            same = int(rv) == int(cv)
        except (TypeError, ValueError):
            same = False
        if not same:
            diffs.append("%s: 录制时 %s -> 当前 %s" % (label, rv, cv))
    return diffs


def beep(freq=880, duration_ms=150):
    try:
        import winsound
        winsound.Beep(freq, duration_ms)
    except Exception:
        pass


def countdown(seconds, msg="即将开始"):
    """倒计时提示。逐行输出（每行带换行），保证 GUI 按行读取管道时可实时显示。"""
    for i in range(seconds, 0, -1):
        beep(660 if i > 1 else 990, 150)
        print("%s %d 秒..." % (msg, i), flush=True)
        time.sleep(1)
    beep(990, 300)
