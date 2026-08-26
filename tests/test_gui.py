"""GUI 相关测试：命令构造、回放环境预检、play --force、界面冒烟。"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.gui import app as gui_mod


def _tk_available():
    try:
        import tkinter  # noqa: F401
        return True
    except Exception:
        return False


# ---- build_command ----
def test_build_command_basic():
    argv = gui_mod.build_command("play", "demo", "--speed", "2")
    assert argv[0] == sys.executable
    assert argv[1].endswith("main.py")
    assert argv[2:] == ["play", "demo", "--speed", "2"]


def test_build_command_filters_none_and_empty():
    argv = gui_mod.build_command("play", None, "", "--force")
    assert argv[2:] == ["play", "--force"]
    assert "None" not in argv


def test_build_command_keeps_str_types():
    argv = gui_mod.build_command("play", "demo", "--speed", "2")
    assert argv[2:] == ["play", "demo", "--speed", "2"]


# ---- env_warning_for ----
def test_env_warning_no_env():
    assert gui_mod.env_warning_for({"actions": []}) is None
    assert gui_mod.env_warning_for({}) is None


def test_env_warning_match(monkeypatch):
    monkeypatch.setattr(
        gui_mod, "get_screen_info",
        lambda: {"screen_width": 1920, "screen_height": 1080, "scale": 150},
    )
    task = {"environment": {"screen_width": 1920, "screen_height": 1080, "scale": 150}}
    assert gui_mod.env_warning_for(task) is None


def test_env_warning_mismatch(monkeypatch):
    monkeypatch.setattr(
        gui_mod, "get_screen_info",
        lambda: {"screen_width": 1920, "screen_height": 1080, "scale": 150},
    )
    task = {"environment": {"screen_width": 1280, "screen_height": 720, "scale": 100}}
    warning = gui_mod.env_warning_for(task)
    assert warning is not None
    assert "屏幕宽度" in warning
    assert "缩放比例" in warning


# ---- play --force（CLI 层） ----
def _make_task():
    return {
        "name": "t",
        "version": "1.0",
        "speed": 1,
        "actions": [{"id": "A001", "type": "mouse_move", "x": 1, "y": 1, "time": 0.0}],
    }


def test_cmd_play_force_skips_env_confirm(monkeypatch, tmp_path):
    import main as main_mod
    from src.utils.json_manager import save

    p = tmp_path / "t.json"
    save(_make_task(), p)
    calls = {"confirm": 0, "play": 0}

    def fake_confirm(task):
        calls["confirm"] += 1
        return False

    class FakePlayer:
        def __init__(self, task, speed=None):
            pass

        def start(self):
            calls["play"] += 1

    monkeypatch.setattr(main_mod, "_confirm_environment", fake_confirm)
    monkeypatch.setattr(main_mod, "Player", FakePlayer)
    args = main_mod.build_parser().parse_args(["play", str(p), "--force"])
    main_mod.cmd_play(args)
    assert calls == {"confirm": 0, "play": 1}


def test_cmd_play_calls_env_confirm_without_force(monkeypatch, tmp_path):
    import main as main_mod
    from src.utils.json_manager import save

    p = tmp_path / "t.json"
    save(_make_task(), p)
    calls = {"confirm": 0, "play": 0}

    def fake_confirm(task):
        calls["confirm"] += 1
        return False  # 用户取消

    class FakePlayer:
        def __init__(self, task, speed=None):
            pass

        def start(self):
            calls["play"] += 1

    monkeypatch.setattr(main_mod, "_confirm_environment", fake_confirm)
    monkeypatch.setattr(main_mod, "Player", FakePlayer)
    args = main_mod.build_parser().parse_args(["play", str(p)])
    main_mod.cmd_play(args)
    assert calls == {"confirm": 1, "play": 0}


# ---- ProcessRunner 优雅停止 ----
def test_runner_stop_graceful_writes_stop_signal():
    """「停止录制」按钮：向子进程 stdin 写 stop，子进程走完保存流程正常退出（退出码 0）。"""
    import time

    runner = gui_mod.ProcessRunner()
    lines, codes = [], []
    runner.on_line = lines.append
    runner.on_done = codes.append
    script = (
        "import sys\n"
        "for line in sys.stdin:\n"
        "    if line.strip().lower() == 'stop':\n"
        "        print('saving task...')\n"
        "        break\n"
        "print('done')\n"
    )
    runner.start([sys.executable, "-c", script], use_stdin=True)
    time.sleep(0.5)  # 等待子进程就绪
    runner.stop_graceful(timeout=5)
    deadline = time.time() + 8
    while not codes and time.time() < deadline:
        time.sleep(0.1)
    assert codes == [0]
    assert "done" in lines


def test_runner_stop_graceful_force_kill_fallback():
    """子进程不响应 stop 指令时，超时后被强杀兜底（不会永久挂起）。"""
    import time

    runner = gui_mod.ProcessRunner()
    codes = []
    runner.on_done = codes.append
    runner.start([sys.executable, "-c", "import time; time.sleep(30)"], use_stdin=True)
    time.sleep(0.5)
    runner.stop_graceful(timeout=1)
    deadline = time.time() + 8
    while not codes and time.time() < deadline:
        time.sleep(0.1)
    assert codes, "兜底强杀应使进程退出"
    assert codes[0] != 0  # 被强杀，非正常退出码 0


# ---- 单实例互斥 ----
@pytest.mark.skipif(sys.platform != "win32", reason="仅 Windows 支持命名互斥体")
def test_single_instance_mutex():
    """命名互斥体：第二个实例获取失败；释放后可重新获取。"""
    from src.gui import single_instance as si

    si.release_single_instance()
    assert si.acquire_single_instance("SMF_Test_Mutex") is True
    assert si.acquire_single_instance("SMF_Test_Mutex") is False
    si.release_single_instance()
    assert si.acquire_single_instance("SMF_Test_Mutex") is True
    si.release_single_instance()


# ---- GUI 冒烟（单 Tk 实例；环境不支持 tkinter 时跳过） ----
@pytest.mark.skipif(not _tk_available(), reason="tkinter 不可用")
def test_gui_smoke_and_stop_record():
    """启动界面后自动关闭，验证窗口构建、列表刷新与「停止录制」分支。
    注意：合并为单 Tk 实例——部分 Windows Python 发行版在 pytest 下
    销毁后重建 Tk 实例会失败（TclError），真实使用只创建一个实例不受影响。"""
    try:
        app = gui_mod.SmartMouseFlowApp()
    except Exception as e:
        pytest.skip("Tk 初始化失败: %s" % e)
    app.withdraw()  # 不显示窗口

    # ① 界面构建 + 任务列表刷新不报错
    app.refresh_tasks()
    assert app.title().startswith("SmartMouseFlow")

    # ② 「停止录制」分支：调用优雅停止而非强杀
    graceful_calls = []
    orig_stop = app._runner.stop_graceful
    app._runner.stop_graceful = lambda: graceful_calls.append("graceful")
    app._recording = True
    app._toggle_record()
    assert graceful_calls == ["graceful"]
    app._runner.stop_graceful = orig_stop

    app.after(100, app.destroy)
    app.mainloop()
