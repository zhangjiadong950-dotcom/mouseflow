# 视频播放自动化 Demo 指南

目标：录制"打开网页 → 点击播放视频 → 等待 → 关闭"流程，并用 SmartMouseFlow 自动回放。

## 0. 安全演示（先用 Notepad 验证）

先跑一个不依赖坐标的简单任务，验证录制/回放链路是否正常：

```powershell
# 1. 打开记事本（窗口显示在屏幕上即可）
notepad

# 2. 回放内置示例任务（会向"当前焦点窗口"输入文本）
.\.venv\Scripts\python.exe main.py play tasks\example.json
#    ⚠ 在 2 秒倒计时期间，用鼠标点击一下记事本窗口，让它成为前台窗口；
#    如果不切换，文字会打进命令行窗口。
```

预期：记事本中出现 `hello` 和 `SmartMouseFlow demo` 两行。

## 1. 录制视频任务

```powershell
.\.venv\Scripts\python.exe main.py record --name video_task --output tasks\video_task.json
```

- 选择回放倍速（1 / 2 / 5，直接回车为 1x）
- 输入任务名称（直接回车用默认）
- 3 秒倒计时提示音后开始录制
- 按顺序执行你的操作（打开浏览器 → 进入网页 → 点击视频 → 等待播放 → 关闭）
- **同时按下 s + d + f 结束录制**

## 2. 查看与校验

```powershell
.\.venv\Scripts\python.exe main.py info tasks\video_task.json
.\.venv\Scripts\python.exe main.py validate tasks\video_task.json
```

## 3. 回放

```powershell
.\.venv\Scripts\python.exe main.py play tasks\video_task.json
```

- 2 秒准备提示后开始执行
- 回放过程中 **同时按下 s + d + f** 可紧急停止（完成当前动作后停止）

## 4. 注意事项

1. **坐标一致性**：录制与回放时保持相同分辨率、缩放比例、窗口位置；屏幕或窗口位置变化会导致坐标偏差。
2. **回放前**：把鼠标移到安全位置，避免回放开始瞬间误触发。
3. **原速 / 倍速**：录制时选择的倍速已写入 JSON，也可在 `play` 时用 `--speed` 覆盖。
4. **中文输入**：V1.0 对英文/数字/符号输入支持良好，中文输入法下的文本回放可能不稳定。
5. **紧急停止**：s+d+f 是全局监听，录制/回放过程中按下即生效。
