"""移动关键点压缩：减少连续鼠标移动的关键点，控制任务体积与回放开销。

回放节奏由 Player 的时间轴调度控制；但每个移动点仍是一次 pyautogui 调用，
存在程序本身的执行开销。因此录制后对“自由移动段”（两次点击/按键等之间）
的移动点做适度抽稀：保留每段首点、末点（末点即下一个动作的位置），中间
按最小时间间隔保留；拖动（mouse_down 与 mouse_up 之间）的移动点全部保留，
以保证拖动轨迹精度。
"""


def compress_move_points(actions, min_interval):
    """压缩连续 mouse_move 关键点，返回新动作列表。

    min_interval：自由移动段中保留点之间的最小时间间隔（录制时间秒，>0）。
    """
    if min_interval is None or min_interval <= 0:
        return list(actions)
    result = []
    free_run = []  # 当前自由移动段（非拖动）
    in_drag = False
    for a in actions:
        atype = a.get("type")
        if atype == "mouse_down":
            in_drag = True
        elif atype == "mouse_up":
            in_drag = False
        if atype != "mouse_move":
            result.extend(_pick_moves(free_run, min_interval))
            free_run = []
            result.append(a)
        elif in_drag:
            # 拖动轨迹：保留全部移动点
            result.extend(_pick_moves(free_run, min_interval))
            free_run = []
            result.append(a)
        else:
            free_run.append(a)
    result.extend(_pick_moves(free_run, min_interval))
    return result


def _pick_moves(moves, min_interval):
    """从连续移动段中挑选关键点：首点 + 间隔 >= min_interval 的点 + 末点。"""
    if len(moves) <= 2:
        return list(moves)
    picked = [moves[0]]
    last_t = moves[0].get("time", 0.0)
    for m in moves[1:-1]:
        if m.get("time", 0.0) - last_t >= min_interval:
            picked.append(m)
            last_t = m.get("time", 0.0)
    picked.append(moves[-1])
    return picked
