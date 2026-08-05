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


def beep(freq=880, duration_ms=150):
    try:
        import winsound
        winsound.Beep(freq, duration_ms)
    except Exception:
        pass


def countdown(seconds, msg="即将开始"):
    for i in range(seconds, 0, -1):
        beep(660 if i > 1 else 990, 150)
        print("\r%s %d 秒..." % (msg, i), end="", flush=True)
        time.sleep(1)
    print()
    beep(990, 300)
