"""SmartMouseFlow 全局配置与常量。"""
from pathlib import Path

APP_NAME = "SmartMouseFlow"
VERSION = "1.3"
SCHEMA_VERSION = "1.0"

# 紧急停止组合键（同时按下 s+d+f）
STOP_COMBO = ("s", "d", "f")

# 录制 / 回放流程
RECORD_COUNTDOWN_SECONDS = 3   # 录制开始倒计时（秒）
PLAY_START_DELAY_SECONDS = 2   # 回放开始前准备提示（秒）
WAIT_CHUNK_SECONDS = 0.05      # 等待期间检查停止键的粒度（秒）
MIN_REPLAY_SLOT = 0.01         # 动作之间最小间隔（秒）
MIN_MOVE_DURATION = 0.02       # 非连续移动时鼠标快速移动耗时（秒）

# 录制采样（倍速方案）
# 采样间隔 T = 回放倍速 M * 单点最小执行开销 K。
# 保证：M 倍速回放时相邻点间隔 = K（不低于单点开销，时间不膨胀）；
#       1x 原速回放总时长 ≈ 录制时长（不会变长）。
# 在此约束下取尽可能小的 T，即尽可能多的记录点。
MIN_POINT_SLOT = 0.02          # K：单个鼠标移动点在回放时的最小执行开销（秒），可按实测调优
MAX_SAMPLE_RATE = 200          # 采样上限（点/秒），防止 JSON 过大

# 移动关键点压缩：自由移动段（非拖动）中保留点的最小间隔 = 该系数 × 采样间隔 T
# （如 2.0 表示两次点击之间约保留一半的移动点，始终保留每段首末点）
COMPRESS_MOVE_INTERVAL_FACTOR = 2.0

# 键盘
HOTKEY_MODIFIERS = ("ctrl", "alt", "win")
ALL_MODIFIERS = ("ctrl", "alt", "shift", "win")
DOUBLE_CLICK_GAP = 0.3         # 两次左键点击判定为双击的最大间隔（秒）

# 长按 / 拖动判定
KEY_HOLD_THRESHOLD = 0.3       # 按键按下超过该时长（秒）记为长按（key_down/key_up）
MOUSE_HOLD_THRESHOLD = 0.3     # 鼠标按下超过该时长（秒）记为按住（mouse_down/mouse_up）
DRAG_MOVE_THRESHOLD = 5        # 按下到松开位移超过该像素记为拖动

# 回放倍速选项
SPEED_CHOICES = (1, 2, 5)
DEFAULT_SPEED = 1

# 默认路径
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
TASKS_DIR = ROOT_DIR / "tasks"
DEFAULT_OUTPUT = TASKS_DIR / "task.json"
