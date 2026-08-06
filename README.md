# SmartMouseFlow

面向 Windows 的开源桌面自动化工作流系统

> 📄 **项目交接文档（V1.1）**：[docs/交接文档_V1.1.md](docs/交接文档_V1.1.md)：录制一次鼠标/键盘操作，保存为开放 JSON，
可编辑、可组合、可重复执行。从简单的鼠标宏工具逐步发展为可视化智能自动化平台。

## 当前阶段（V1.1，V1.0 修改完善后的最终版）

- 鼠标录制：移动 / 左键 / 右键 / 双击 / 滚轮 / 拖动
- 键盘录制：普通按键 / 字符输入 / 组合键 / 长按
- 修饰键单独按下（如 Shift 切换输入法）也会被记录
- 开放 JSON 任务文件：可读、可手改、可扩展
- 原速 / 倍速回放（录制开始时选择回放倍速；1x 回放时长 ≈ 录制时长）
- 任务命名保存，`list` 查看历史，`play <代号>` 按代号回放
- 紧急停止：同时按下 `s + d + f`，完成当前动作后停止，交回人工接管
- 环境信息记录：屏幕分辨率、缩放比例、系统、录制时间

## 快速开始

```powershell
# 1. 创建虚拟环境并安装依赖（仅首次）
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 录制一个任务（输入任务名称后自动保存为 tasks/<名称>.json）
.\.venv\Scripts\python.exe main.py record --name video_task

# 3. 列出已保存的任务（代号 = 任务名称）
.\.venv\Scripts\python.exe main.py list

# 4. 按代号查看任务信息 / 回放任务（回放前把鼠标放到安全位置）
.\.venv\Scripts\python.exe main.py info video_task
.\.venv\Scripts\python.exe main.py play video_task
```

也可以使用项目根目录的 `smf.cmd` 包装命令（需在项目目录下执行）：

```powershell
.\smf record --name video_task
.\smf list
.\smf play video_task
```

## CLI 命令

| 命令 | 说明 |
|---|---|
| `record [--name 名称] [--output 路径] [--speed 倍速]` | 录制鼠标键盘操作；不指定 `--output` 时自动保存为 `tasks/<名称>.json` |
| `list` | 列出已保存的任务（代号 = 任务名称） |
| `play [代号或文件] [--speed 倍速]` | 回放任务：支持任务代号或 JSON 文件路径；不指定则交互选择 |
| `info 代号或文件` | 查看任务摘要 |
| `validate 代号或文件` | 校验任务 JSON |

录制流程：输入任务名称（代号）→ 选择/指定回放倍速 → 3 秒倒计时提示音 → 开始记录 → **同时按下 s+d+f 结束录制**，自动保存为 `tasks/<名称>.json`。

回放流程：执行 `smf list` 查看历史任务 → `smf play <代号>` 选择要回放的任务（或直接执行 `smf play` 交互选择）→ 显示任务摘要 → 2 秒准备提示 → 开始执行 → **同时按下 s+d+f 紧急停止**（完成当前动作后停止）。

## 目录结构

```
SmartMouseFlow
├── main.py                 # CLI 入口
├── src
│   ├── recorder            # 录制器
│   ├── player              # 回放器
│   ├── actions             # 动作系统（A 鼠标 / B 键盘 / C 条件）
│   └── utils               # 工具（JSON、任务管理、按键映射、停止热键、系统信息）
├── tasks                   # 任务文件
├── examples                # 示例与操作指南
├── tests                   # 单元测试
└── docs                    # 文档
```

## 开发

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests -q
```

## 已知限制（V1.0）

- 坐标基于录制时的屏幕分辨率/缩放；屏幕或窗口位置变化可能导致坐标偏差
- 中文输入法下的文本回放不稳定（建议英文/数字/符号）
- 录制与回放需在真实 Windows 桌面会话中运行
