import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pynput.keyboard import Key, KeyCode

from src.utils.keys import is_modifier, normalize_key


def test_char():
    kind, name = normalize_key(KeyCode.from_char("a"))
    assert (kind, name) == ("char", "a")


def test_shifted_char_preserves_case():
    kind, name = normalize_key(KeyCode.from_char("A"))
    assert (kind, name) == ("char", "A")


def test_special_char():
    kind, name = normalize_key(KeyCode.from_char("!"))
    assert (kind, name) == ("char", "!")


def test_enter():
    kind, name = normalize_key(Key.enter)
    assert (kind, name) == ("key", "enter")


def test_ctrl_mapping():
    kind, name = normalize_key(Key.ctrl_l)
    assert (kind, name) == ("key", "ctrl")
    assert is_modifier(name)


def test_alt_r_mapping():
    kind, name = normalize_key(Key.alt_r)
    assert name == "alt"


def test_shift_r_mapping():
    kind, name = normalize_key(Key.shift_r)
    assert name == "shift"


def test_cmd_mapping():
    kind, name = normalize_key(Key.cmd)
    assert name == "win"


def test_f_keys():
    kind, name = normalize_key(Key.f5)
    assert (kind, name) == ("key", "f5")


def test_arrows():
    assert normalize_key(Key.up)[1] == "up"
    assert normalize_key(Key.left)[1] == "left"
