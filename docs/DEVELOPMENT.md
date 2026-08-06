# 开发文档

## 项目结构

```
SmartMouseFlow
├── main.py                 # CLI 入口（argparse 子命令）
├── src
│   ├── recorder            # 录制器：监听鼠标/键盘，生成任务 dict
│   ├── player              # 回放器：按时间轴与倍速执行任务
│   ├── actions             # 动作系统（Action 基类 + 类型注册表）
│   └── utils               # 工具（config / keys / hotkey / json_manager / tasks / system）
├── tasks                   # 任务 JSON 文件
├── examples                # 示例与操作指南
├── tests                   # 单元测试（pytest）
└── docs                    # 文档
```

## JSON 协议（V1.0）

```json
{
  "name": "task",
  "version": "1.0",
  "speed": 1,
  "environment": {
    "screen_width": 1920, "screen_height": 1080, "scale": 150,
    "os": "Windows 11", "recorded_at": "2026-08-05T12:00:00"
  },
  "actions": [
    {"id": "A001", "type": "mouse_move", "x": 500, "y": 300, "time": 0.50},
    {"id": "A002", "type": "click", "button": "left", "x": 500, "y": 300, "time": 0.62},
    {"id": "B002", "type": "key", "key": "enter", "time": 1.20},
    {"id": "C001", "type": "wait", "time": 3.00}
  ]
}
```

- `time`：从录制开始到该动作的绝对时间（秒）。回放时动作之间的间隔 = 时间差 / 倍速。
- `id`：A/B/C 编号体系（A 鼠标 / B 键盘 / C 条件 / D 视觉-未来）。
- 未知字段会被忽略（可扩展）；未知动作类型在回放时报错。

## 动作类型表

| type | 系列 | 说明 | 必需字段 |
|---|---|---|---|
| mouse_move | A001 | 鼠标移动 | x, y |
| click | A002/A003 | 鼠标点击 | x, y, button |
| double_click | A004 | 双击 | x, y |
| scroll | A005 | 滚轮 | x, y, dy |
| mouse_down | A006 | 按住鼠标（长按/拖动起点） | x, y, button |
| mouse_up | A007 | 松开鼠标（长按/拖动终点） | x, y, button |
| key | B001/B002 | 按键（字符或特殊键） | key |
| key_down | B004 | 按住按键（长按起点） | key |
| key_up | B005 | 松开按键（长按终点） | key |
| text | B001 | 输入文本 | text |
| hotkey | B003 | 组合键 | keys |
| wait | C001 | 等待（可选 duration） | - |

## 长按与拖动（key_down/key_up、mouse_down/mouse_up）

- 修饰键（Shift/Ctrl/Alt/Win）：
  - 单独按下并松开（期间无其他按键/动作参与）→ 记录为 `key` 动作（B002），
    例如按 Shift 切换输入法：回放时 `pyautogui.press("shift")` 还原 IME 中英文切换。
  - 按住跨其他动作（如多选文件按住 Ctrl 跨多次点击）或按得超过 `KEY_HOLD_THRESHOLD`（默认 0.3s）
    → 记录为 `key_down`（B004）+ `key_up`（B005），回放时按键保持按住状态。
  - 若修饰键参与字符大小写（Shift+字母 → 大写字符）或组合键（如 Ctrl+C），则不单独记录，
    避免回放时重复触发。
- 特殊键（Enter/退格/方向键等）：快速点按记录为 `key`（B002）；长按记录为 `key_down` + `key_up`。
- 鼠标：快速点击记录为 `click`/`double_click`；按住超过 `MOUSE_HOLD_THRESHOLD` 或位移超过
  `DRAG_MOVE_THRESHOLD`（默认 5px）→ 记录为 `mouse_down`（A006）+ 中间 `mouse_move` + `mouse_up`（A007），
  回放时还原拖动。

## 回放时间与关键点压缩

- **回放节奏**：`Player` 沿绝对时间轴调度动作。回放前将 `pyautogui.PAUSE` 置 0
  （`Player._prepare_replay()`），避免 pyautogui 每个注入动作默认停顿 0.1s 导致
  1x 回放明显长于录制时长。
- **移动关键点压缩**：录制完成后（`Recorder.build_task()`）对连续 `mouse_move`
  关键点抽稀——两次点击/按键之间的“自由移动段”保留首点、末点以及间隔
  ≥ `COMPRESS_MOVE_INTERVAL_FACTOR × 采样间隔 T` 的点（默认系数 2.0，即约保留一半）；
  拖动（`mouse_down` 与 `mouse_up` 之间）的移动点全部保留，保证拖动轨迹精度。
  见 `src/utils/compress.py`。

## 任务管理与回放选择

- 录制时输入任务名称（代号），默认保存为 `tasks/<名称>.json`（`src/utils/tasks.py` 的
  `default_output_for`），因此每个命名任务独立保存，历史任务不会互相覆盖。
- `smf list` 列出所有已保存任务（代号 = 任务 `name` 字段）。
- `smf play <代号>` / `info` / `validate` 支持任务代号或文件路径：
  1. 显式路径（存在、含路径分隔符或以 `.json` 结尾）→ 直接使用；
  2. 任务代号 → 优先 `tasks/<代号>.json`，其次按 JSON 的 `name` 字段匹配；
  3. 找不到或匹配多个 → 报错并列出可用任务。
- `smf play` 不带参数时交互选择（输入代号或序号）。

## 采样与倍速

录制开始时选择回放倍速 M，采样间隔 `T = M * K`（K = `MIN_POINT_SLOT`，默认 0.02s，可在
`src/utils/config.py` 调优）。效果：M 倍速回放时相邻点间隔 = K（时间不膨胀）；1x 原速回放总时长
≈ 录制时长（不会变长）。点击/滚轮/键盘事件全部精确记录，沿统一时间轴回放，事件前后顺序不变。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests -q
```

## Git 规范

- Phase 0 仅 `git init`，不提交。
- V1.0 验证通过后，经用户同意再在本地 Git 保存版本。
- Bug 记录见 `docs/BUGS.md`（编号 SMF-BUG-xxx）。
