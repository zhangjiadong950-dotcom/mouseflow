# Bug 记录

| 编号 | 内容 | 环境 | 原因 | 解决 | 状态 |
|---|---|---|---|---|---|
| SMF-BUG-001 | 示例 | Windows11 / Python3.12 | 分析 | 方案 | 已解决 |
| SMF-BUG-002 | 录制时单独按 Shift（切换输入法）未被记录，回放时输入错误格式（如 deepseek。com） | Windows11 / Python3.12 | 修饰键（ctrl/alt/shift/win）在 _on_key_press 中被直接忽略，只参与组合键 | Recorder 缓冲修饰键：松开时若期间无其他按键参与则记录为独立 B002 key 动作，回放用 pyautogui.press() 还原（触发 IME 切换） | 已解决 |

模板：

```
编号：SMF-BUG-xxx
内容：问题描述
环境：Windows11 / Python3.12
原因：分析
解决：修改方案
状态：已解决 / 未解决
```
