"""s+d+f 组合键监听器：用于录制结束与回放紧急停止。"""
import threading

from pynput import keyboard

from .config import STOP_COMBO
from .keys import normalize_key


class StopHotkey:
    """监听 s+d+f 同时按下，触发回调（on_trigger）。"""

    def __init__(self, on_trigger=None):
        self.pressed = set()
        self.triggered = False
        self._on_trigger = on_trigger
        self._event = threading.Event()
        self._listener = None

    def start(self):
        self._listener = keyboard.Listener(
            on_press=self._on_press, on_release=self._on_release
        )
        self._listener.daemon = True
        self._listener.start()

    def stop(self):
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None

    def _on_press(self, key):
        _, name = normalize_key(key)
        name = name.lower()
        if name in STOP_COMBO:
            self.pressed.add(name)
            if set(STOP_COMBO).issubset(self.pressed) and not self.triggered:
                self.triggered = True
                self._event.set()
                if self._on_trigger is not None:
                    try:
                        self._on_trigger()
                    except Exception:
                        pass

    def _on_release(self, key):
        _, name = normalize_key(key)
        self.pressed.discard(name.lower())

    def wait(self, timeout=None):
        return self._event.wait(timeout)
