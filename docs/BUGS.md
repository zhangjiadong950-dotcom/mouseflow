# Bug 记录

| 编号 | 内容 | 环境 | 原因 | 解决 | 状态 |
|---|---|---|---|---|---|
| SMF-BUG-001 | 示例 | Windows11 / Python3.12 | 分析 | 方案 | 已解决 |
| SMF-BUG-002 | 录制时单独按 Shift（切换输入法）未被记录，回放时输入错误格式（如 deepseek。com） | Windows11 / Python3.12 | 修饰键（ctrl/alt/shift/win）在 _on_key_press 中被直接忽略，只参与组合键 | Recorder 缓冲修饰键：松开时若期间无其他按键参与则记录为独立 B002 key 动作，回放用 pyautogui.press() 还原（触发 IME 切换） | 已解决 |
| SMF-BUG-003 | 长按无法记录：多选文件时按住 Ctrl 未被记录、按住鼠标拖动未被记录 | Windows11 / Python3.12 | 录制只记录“点按”（按下即松开），修饰键按住跨多个动作、鼠标按下后拖动均丢失 | 新增 key_down/key_up（B004/B005）与 mouse_down/mouse_up（A006/A007）动作：按住 Ctrl 跨点击记录为 key_down+clicks+key_up；鼠标长按/拖动记录为 mouse_down+moves+mouse_up；快速点击仍为 click | 已解决 |
| SMF-BUG-004 | 1x 回放时长明显长于录制时长 | Windows11 / Python3.12 | pyautogui 默认 PAUSE=0.1，每个注入动作后额外停顿 0.1s；调度只能压缩等待无法消除动作自带停顿 | 回放前将 pyautogui.PAUSE 置 0，节奏完全由时间轴调度控制；并在录制后压缩两次点击之间的鼠标移动关键点（保留每段首末点，间隔 ≥ 2×采样间隔），降低动作数与回放开销 | 已解决 |

模板：

```
编号：SMF-BUG-xxx
内容：问题描述
环境：Windows11 / Python3.12
原因：分析
解决：修改方案
状态：已解决 / 未解决
```
