"""动作系统：类型注册表与工厂。"""
from .base import Action, ActionError
from .condition import WaitAction
from .keyboard import HotkeyAction, KeyAction, KeyDownAction, KeyUpAction, TextAction
from .mouse import (
    ClickAction,
    DoubleClickAction,
    MouseDownAction,
    MouseMoveAction,
    MouseUpAction,
    ScrollAction,
)

ACTION_TYPES = {
    MouseMoveAction.type: MouseMoveAction,
    ClickAction.type: ClickAction,
    DoubleClickAction.type: DoubleClickAction,
    ScrollAction.type: ScrollAction,
    KeyAction.type: KeyAction,
    TextAction.type: TextAction,
    HotkeyAction.type: HotkeyAction,
    KeyDownAction.type: KeyDownAction,
    KeyUpAction.type: KeyUpAction,
    MouseDownAction.type: MouseDownAction,
    MouseUpAction.type: MouseUpAction,
    WaitAction.type: WaitAction,
}


def create_action(data):
    atype = data.get("type")
    cls = ACTION_TYPES.get(atype)
    if cls is None:
        raise ActionError("未知动作类型: %r" % (atype,))
    return cls(data)
