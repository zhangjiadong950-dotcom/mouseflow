import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.player.player import compute_schedule
from src.utils.config import MIN_POINT_SLOT


def test_sample_interval_formula_positive():
    # T = M * K，必须为正
    for m in (1, 2, 5):
        assert m * MIN_POINT_SLOT > 0


def test_schedule_1x():
    actions = [{"time": 0.0}, {"time": 1.0}, {"time": 3.0}]
    sched = compute_schedule(actions, 1)
    assert [t for _, t in sched] == [0.0, 1.0, 3.0]


def test_schedule_2x():
    actions = [{"time": 0.0}, {"time": 1.0}, {"time": 3.0}]
    sched = compute_schedule(actions, 2)
    assert [t for _, t in sched] == [0.0, 0.5, 1.5]


def test_schedule_5x():
    actions = [{"time": 0.0}, {"time": 1.0}, {"time": 3.0}]
    sched = compute_schedule(actions, 5)
    assert [t for _, t in sched] == [0.0, 0.2, 0.6]


def test_no_inflation_at_1x():
    # 1x 回放总时长不超过原录制时长
    actions = [{"time": 0.0}, {"time": 0.5}, {"time": 2.0}, {"time": 4.0}]
    sched = compute_schedule(actions, 1)
    assert sched[-1][1] <= actions[-1]["time"]


def test_monotonic():
    import random
    random.seed(42)
    times = sorted(random.uniform(0, 10) for _ in range(50))
    actions = [{"time": t} for t in times]
    for speed in (1, 2, 5):
        sched = compute_schedule(actions, speed)
        starts = [t for _, t in sched]
        assert starts == sorted(starts)
        assert starts[-1] <= times[-1] / speed + 1e-9
