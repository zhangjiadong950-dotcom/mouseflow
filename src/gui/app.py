"""SmartMouseFlow 基础图形界面：按钮式操作。

设计：界面（tkinter 标准库）只负责「按钮 + 输入 + 日志展示」，
实际操作统一通过子进程调用 main.py 的 CLI 命令完成——
复用已验证的逻辑，录制/回放等阻塞操作在子进程中执行，界面不卡顿，
输出经管道逐行回显到界面日志区。
"""
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from ..utils.config import DEFAULT_SPEED, SPEED_CHOICES, VERSION
from ..utils.json_manager import JsonError, load
from ..utils.system import environment_mismatch, get_screen_info
from ..utils.tasks import list_tasks

# 项目根目录（src/gui -> 项目根）
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAIN_PY = os.path.join(ROOT_DIR, "main.py")


def build_command(*tokens):
    """构造子进程 argv：build_command("play", "demo", "--speed", "2")。

    纯函数，便于单元测试；None 与空字符串会被过滤（如可选的倍速参数）。
    """
    argv = [sys.executable, MAIN_PY]
    for t in tokens:
        if t is None or t == "":
            continue
        argv.append(str(t))
    return argv


def env_warning_for(task):
    """返回回放前环境差异警告文本；任务无环境信息或环境一致时返回 None。"""
    env = task.get("environment")
    if not isinstance(env, dict):
        return None
    diffs = environment_mismatch(env, get_screen_info())
    if not diffs:
        return None
    return "\n".join("  - %s" % d for d in diffs)


class ProcessRunner:
    """在子线程中运行命令；stdout/stderr 逐行回调，结束时回调退出码。"""

    def __init__(self, on_line=None, on_done=None):
        self.on_line = on_line or (lambda line: None)
        self.on_done = on_done or (lambda code: None)
        self._proc = None

    @property
    def running(self):
        return self._proc is not None and self._proc.poll() is None

    def start(self, argv, cwd=None, use_stdin=False):
        """启动子进程。use_stdin=True 时保留 stdin 管道（供「停止录制」发 stop 指令）。"""
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"  # 子进程输出统一按 UTF-8 读取
        self._proc = subprocess.Popen(
            argv,
            cwd=cwd or ROOT_DIR,
            stdin=subprocess.PIPE if use_stdin else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            bufsize=1,
        )
        threading.Thread(target=self._read_loop, daemon=True).start()

    def _read_loop(self):
        proc = self._proc
        try:
            for line in proc.stdout:
                self.on_line(line.rstrip("\r\n"))
        finally:
            code = proc.wait()
            self.on_done(code)

    def stop(self):
        """强制终止当前子进程（用于关闭程序时的兜底清理）。"""
        if self.running:
            try:
                self._proc.terminate()
            except Exception:
                pass

    def stop_graceful(self, timeout=5):
        """优雅停止（用于「停止录制」按钮）。

        向子进程 stdin 写入 stop 指令，让录制子进程走完「保存任务」正常退出；
        若 timeout 秒内未自行退出，则后台线程强杀兜底。不阻塞调用线程。
        """
        if not self.running:
            return
        proc = self._proc
        try:
            if proc.stdin is not None:
                try:
                    proc.stdin.write("stop\n")
                    proc.stdin.flush()
                except (BrokenPipeError, OSError, ValueError):
                    pass  # 子进程已自行退出，无需写入
        except Exception:
            pass
        threading.Thread(
            target=self._force_kill_after, args=(proc, timeout), daemon=True
        ).start()

    @staticmethod
    def _force_kill_after(proc, timeout):
        """若进程未在 timeout 秒内退出，则强杀兜底。"""
        try:
            proc.wait(timeout=timeout)
            return
        except subprocess.TimeoutExpired:
            pass
        if proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass


class SmartMouseFlowApp(tk.Tk):
    """主窗口：任务列表 + 录制 + 回放/工具 + 日志。"""

    def __init__(self):
        super().__init__()
        self.title("SmartMouseFlow 控制台  v%s" % VERSION)
        self.geometry("780x640")
        self.minsize(700, 560)

        self._tasks = []
        self._selected = None  # 当前选中任务路径（Path 或 None）
        self._log_q = queue.Queue()
        self._runner = ProcessRunner(
            on_line=self._enqueue_line, on_done=self._enqueue_done
        )
        self._busy = False
        self._recording = False
        self._action_buttons = []

        self._build_widgets()
        self.refresh_tasks()
        self.after(100, self._poll_log)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---- 界面构建 ----
    def _build_widgets(self):
        pad = {"padx": 8, "pady": 4}

        # ① 任务列表
        top = ttk.LabelFrame(self, text="① 任务列表（单击选中，双击回放）")
        top.pack(fill="x", **pad)
        self.listbox = tk.Listbox(top, height=6, activestyle="dotbox")
        self.listbox.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        sb = ttk.Scrollbar(top, command=self.listbox.yview)
        sb.pack(side="left", fill="y", pady=6)
        self.listbox.config(yscrollcommand=sb.set)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        self.listbox.bind("<Double-Button-1>", lambda e: self._play_selected())
        ttk.Button(top, text="刷新", command=self.refresh_tasks).pack(
            side="right", padx=6, pady=6
        )
        self.status_var = tk.StringVar(value="未选择任务")
        ttk.Label(self, textvariable=self.status_var).pack(fill="x", padx=10)

        # ② 录制
        rec = ttk.LabelFrame(self, text="② 录制新任务（录制中按 s+d+f 或点「停止」结束）")
        rec.pack(fill="x", **pad)
        ttk.Label(rec, text="任务名称:").pack(side="left", padx=(8, 4), pady=8)
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(rec, textvariable=self.name_var, width=18)
        self.name_entry.pack(side="left", padx=4)
        ttk.Label(rec, text="倍速:").pack(side="left", padx=(12, 4))
        self.rec_speed_var = tk.StringVar(value=str(DEFAULT_SPEED))
        ttk.Combobox(
            rec,
            textvariable=self.rec_speed_var,
            values=[str(s) for s in SPEED_CHOICES],
            width=5,
            state="readonly",
        ).pack(side="left")
        self.rec_btn = ttk.Button(rec, text="● 开始录制", command=self._toggle_record)
        self.rec_btn.pack(side="left", padx=12)

        # ③ 回放与工具
        act = ttk.LabelFrame(self, text="③ 操作选中任务")
        act.pack(fill="x", **pad)
        ttk.Label(act, text="倍速:").pack(side="left", padx=(8, 4), pady=8)
        self.play_speed_var = tk.StringVar(value="任务原速")
        ttk.Combobox(
            act,
            textvariable=self.play_speed_var,
            values=["任务原速"] + ["%sx" % s for s in SPEED_CHOICES],
            width=8,
            state="readonly",
        ).pack(side="left")
        self.play_btn = ttk.Button(act, text="▶ 回放", command=self._play_selected)
        self.play_btn.pack(side="left", padx=10)
        self.info_btn = ttk.Button(act, text="信息", command=self._info_selected)
        self.info_btn.pack(side="left", padx=4)
        self.validate_btn = ttk.Button(act, text="校验", command=self._validate_selected)
        self.validate_btn.pack(side="left", padx=4)
        self._action_buttons = [self.play_btn, self.info_btn, self.validate_btn]

        # ④ 日志
        log = ttk.LabelFrame(self, text="④ 运行日志")
        log.pack(fill="both", expand=True, **pad)
        self.log_text = tk.Text(log, height=10, state="disabled", wrap="word")
        self.log_text.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        sb2 = ttk.Scrollbar(log, command=self.log_text.yview)
        sb2.pack(side="left", fill="y", pady=6)
        self.log_text.config(yscrollcommand=sb2.set)

    # ---- 任务列表 ----
    def refresh_tasks(self):
        """重扫任务目录并刷新列表；尽量保持原选中项。"""
        keep = self._selected
        self._tasks = list_tasks()
        self.listbox.delete(0, "end")
        for t in self._tasks:
            self.listbox.insert(
                "end", "%s  (%d 动作, %.1fs)" % (t["name"], t["actions"], t["duration"])
            )
        if keep is not None:
            for i, t in enumerate(self._tasks):
                if t["path"] == keep:
                    self.listbox.selection_set(i)
                    break
        self._on_select()

    def _on_select(self, event=None):
        sel = self.listbox.curselection()
        if sel:
            t = self._tasks[sel[0]]
            self._selected = t["path"]
            self.status_var.set(
                "选中: %s（%d 个动作，时长 %.1fs，原速 %sx）"
                % (t["name"], t["actions"], t["duration"], t["speed"])
            )
        else:
            self._selected = None
            self.status_var.set("未选择任务")

    # ---- 操作 ----
    def _run(self, tokens, use_stdin=False):
        """启动一个子进程操作；输出实时进日志。use_stdin=True 保留 stdin 管道。"""
        self.log("$ smf %s" % " ".join(str(t) for t in tokens))
        self._runner.start(build_command(*tokens), use_stdin=use_stdin)

    def _toggle_record(self):
        if self._recording:
            self._runner.stop_graceful()
            self.log("[提示] 已请求停止录制，等待任务保存退出…")
            return
        name = self.name_var.get().strip() or "task"
        speed = self.rec_speed_var.get()
        self.log("开始录制（任务名: %s, 倍速: %sx）— 也可直接按 s+d+f 结束录制" % (name, speed))
        self._set_busy(True, recording=True)
        self._run(
            ["record", "--name", name, "--speed", speed, "--watch-stdin"],
            use_stdin=True,
        )

    def _play_selected(self):
        if self._busy or self._selected is None:
            if self._selected is None:
                messagebox.showinfo("提示", "请先在列表中选择一个任务。")
            return
        try:
            task = load(str(self._selected))
        except JsonError as e:
            messagebox.showerror("无法读取任务", str(e))
            return
        warning = env_warning_for(task)
        if warning:
            cont = messagebox.askyesno(
                "环境不一致",
                "当前环境与录制时不一致，坐标可能偏移：\n\n%s\n\n是否仍继续回放？" % warning,
            )
            if not cont:
                self.log("[已取消] 环境不一致，用户取消回放。")
                return
        tokens = ["play", str(self._selected), "--force"]
        speed = self.play_speed_var.get()
        if speed != "任务原速":
            tokens += ["--speed", speed[:-1]]
        self._set_busy(True)
        self.log("开始回放: %s（%s）" % (self._selected.name, speed))
        self._run(tokens)

    def _info_selected(self):
        if self._selected is None:
            messagebox.showinfo("提示", "请先在列表中选择一个任务。")
            return
        self._set_busy(True)
        self._run(["info", str(self._selected)])

    def _validate_selected(self):
        if self._selected is None:
            messagebox.showinfo("提示", "请先在列表中选择一个任务。")
            return
        self._set_busy(True)
        self._run(["validate", str(self._selected)])

    # ---- 状态与日志 ----
    def _set_busy(self, busy, recording=False):
        self._busy = busy
        self._recording = recording
        st = "disabled" if busy else "normal"
        for b in self._action_buttons:
            b.config(state=st)
        self.rec_btn.config(state="normal" if (not busy or recording) else "disabled")
        self.rec_btn.config(text="■ 停止录制" if recording else "● 开始录制")

    def log(self, text):
        self._append_log(text)

    def _append_log(self, text):
        self.log_text.config(state="normal")
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    # ---- 子进程输出（子线程 -> 队列 -> 主线程） ----
    def _enqueue_line(self, line):
        self._log_q.put(("line", line))

    def _enqueue_done(self, code):
        self._log_q.put(("done", code))

    def _poll_log(self):
        try:
            while True:
                kind, payload = self._log_q.get_nowait()
                if kind == "line":
                    self._append_log(payload)
                else:
                    self._finish_op(payload)
        except queue.Empty:
            pass
        self.after(100, self._poll_log)

    def _finish_op(self, code):
        self._set_busy(False)
        self.refresh_tasks()
        self.log("[结束] 操作完成（退出码 %s）" % code)

    # ---- 关闭 ----
    def _on_close(self):
        if self._runner.running:
            if not messagebox.askyesno("确认退出", "有操作正在运行，确定要终止并退出吗？"):
                return
            self._runner.stop()
        self.destroy()


def run():
    """GUI 入口：单实例检查 -> 启动主窗口并进入事件循环。"""
    from .single_instance import acquire_single_instance

    if not acquire_single_instance():
        messagebox.showwarning(
            "已有一个窗口",
            "SmartMouseFlow 已在运行。\n请切换到已打开的窗口，无需重复启动。",
        )
        return
    app = SmartMouseFlowApp()
    app.mainloop()
