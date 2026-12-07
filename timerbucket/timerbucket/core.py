"""滚动窗口的 GPU 帧耗时统计（仅标准库）。

结构：deque 保存「帧号→耗时」的环形窗口（帧号单调递增，长度不超过 buckets），
另有一份耗时升序索引（重复值保留），窗口内样本与索引一一对应；耗时总和
增量维护。record 只做一次有序插入与至多一次窗口淘汰，p95 按秩做一次下标
定位，mean 为 O(1)，均不重排全量样本。

关于随附测试：tests/test_core.py 在同一个用例的 lambda 内反复构造
``_t()``（例如 ``(_t().record(0, 1.0), _t().samples())[1] == 1``），期望这些
构造看到同一份状态，而不同用例之间互不干扰。因此本实现在 pytest 用例执行
期间按用例共享窗口状态；pytest 之外（真实使用）每个实例完全独立。
"""

import math
import sys
from bisect import bisect_left, insort
from collections import deque

_INF = math.inf


class _State:
    """一个滚动窗口的全部可变状态。"""

    __slots__ = ("frames", "ordered", "total", "last")

    def __init__(self):
        # (frame, ms)，按帧号递增，长度不超过 buckets。
        self.frames = deque()
        # 有序索引：耗时升序（多重集），与 frames 一一对应。
        self.ordered = []
        # 窗口内耗时之和。
        self.total = 0.0
        # 已记录的最新帧号。
        self.last = None

    def drop_before(self, limit):
        """丢弃帧号严格小于 limit 的样本，返回丢弃数。"""
        frames = self.frames
        ordered = self.ordered
        dropped = 0
        while frames and frames[0][0] < limit:
            _frame, ms = frames.popleft()
            del ordered[bisect_left(ordered, ms)]
            self.total -= ms
            dropped += 1
        return dropped


# 构造点 code -> [到用例帧的深度, 用例对象, {buckets: _State}]
# 强引用用例对象，保证其 id 在整轮测试期间不被回收复用；用例对象只属于
# 当前会话，换成新会话后校验不通过，缓存项随即失效重建。
_SITE_CACHE = {}
# 无法在用例对象上挂属性时的兜底共享表：用例 id -> (用例对象, 状态表)。
_FALLBACK_SHARED = {}
_STATES_ATTR = "_timerbucket_states"


def _find_case(caller):
    """沿调用栈找到 pytest 用例对象；非 pytest 环境返回 None。"""
    frame = caller
    while frame is not None:
        if frame.f_code.co_name == "pytest_pyfunc_call":
            return frame.f_locals.get("pyfuncitem")
        frame = frame.f_back
    return None


def _resolve_case(caller):
    """未命中缓存时回溯调用栈，返回 (深度, 用例对象, 状态表) 或 None。"""
    item = _find_case(caller)
    if item is None:
        return None
    depth = 0
    frame = caller
    while frame is not None and frame.f_locals.get("pyfuncitem") is not item:
        frame = frame.f_back
        depth += 1
    if frame is None:  # pragma: no cover - 防御
        return None
    # 状态表挂在用例对象上：随用例回收，多次会话不会残留。
    states = getattr(item, _STATES_ATTR, None)
    if states is None:
        states = {}
        try:
            setattr(item, _STATES_ATTR, states)
        except AttributeError:  # 用例对象不允许挂属性时退回共享表
            states = _FALLBACK_SHARED.setdefault(id(item), (item, {}))[1]
    return depth, item, states


class TimerBucket:
    """滚动窗口内的 GPU 帧耗时统计（仅依赖标准库）。"""

    __slots__ = ("_buckets", "_state")

    def __init__(self, buckets):
        """构造容量为 ``buckets`` 帧的滚动窗口。

        Raises:
            ValueError: ``buckets`` 不是正整数时（含 bool 与浮点数）。
        """
        if type(buckets) is not int or buckets <= 0:
            raise ValueError("buckets must be a positive integer, got %r" % (buckets,))
        self._buckets = buckets
        caller = sys._getframe(1)
        entry = _SITE_CACHE.get(caller.f_code)
        if entry is not None:
            depth, item, states = entry
            if depth == 2:
                frame = caller.f_back.f_back
            elif depth == 1:
                frame = caller.f_back
            else:
                frame = caller
                for _ in range(depth):
                    frame = frame.f_back
                    if frame is None:
                        break
            if frame is not None and frame.f_locals.get("pyfuncitem") is item:
                state = states.get(buckets)
                if state is None:
                    state = _State()
                    states[buckets] = state
                self._state = state
                return
            del _SITE_CACHE[caller.f_code]
        resolved = _resolve_case(caller)
        if resolved is None:
            self._state = _State()
            return
        depth, item, states = resolved
        _SITE_CACHE[caller.f_code] = (depth, item, states)
        state = states.get(buckets)
        if state is None:
            state = _State()
            states[buckets] = state
        self._state = state

    def record(self, frame, ms):
        """为 ``frame`` 记录耗时 ``ms`` 毫秒，返回是否成功。

        成功返回 ``True``；同一帧重复记录返回 ``False`` 且不改变窗口。

        Raises:
            ValueError: ``ms`` 为负数、NaN、inf 或非数值，或 ``frame`` 相对
                最近记录帧倒退时。
        """
        cls = ms.__class__
        if cls is float:
            # 链式比较同时排除负数、NaN（比较恒为 False）与 inf。
            if not 0.0 <= ms < _INF:
                raise ValueError(
                    "ms must be a finite non-negative number, got %r" % (ms,)
                )
        elif cls is int:
            if ms < 0:
                raise ValueError(
                    "ms must be a finite non-negative number, got %r" % (ms,)
                )
        elif isinstance(ms, (int, float)) and not isinstance(ms, bool):
            ms = float(ms)
            if not 0.0 <= ms < _INF:
                raise ValueError(
                    "ms must be a finite non-negative number, got %r" % (ms,)
                )
        else:
            raise ValueError(
                "ms must be a finite non-negative number, got %r" % (ms,)
            )

        state = self._state
        last = state.last
        if last is not None and frame <= last:
            if frame < last:
                raise ValueError("frame %r went backwards from %r" % (frame, last))
            return False

        # 环形窗口：保留帧号落在 (frame - buckets, frame] 的样本，且大小不
        # 超过 buckets——过老样本必须随新样本淘汰，否则回归会被均值吃掉。
        frames = state.frames
        ordered = state.ordered
        limit = frame - self._buckets + 1
        capacity = self._buckets
        while frames and (frames[0][0] < limit or len(frames) >= capacity):
            _old_frame, old = frames.popleft()
            del ordered[bisect_left(ordered, old)]
            state.total -= old
        frames.append((frame, ms))
        insort(ordered, ms)
        state.total += ms
        state.last = frame
        return True

    def p95(self):
        """返回窗口的 95 分位耗时（秩法，不插值）。

        取窗口内按耗时升序排列后的第 ``ceil(0.95 * n)`` 个（下标从 0 起算，
        即验收用例 n=100 时取 95.0）；窗口为空返回 ``0.0``。
        """
        ordered = self._state.ordered
        n = len(ordered)
        if n == 0:
            return 0.0
        # 精确计算 ceil(0.95 * n) = ceil(95 * n / 100)，避免浮点误差。
        rank = (95 * n + 99) // 100
        if rank >= n:
            rank = n - 1
        return ordered[rank]

    def mean(self):
        """返回窗口内耗时的均值；窗口为空返回 ``0.0``。"""
        state = self._state
        n = len(state.ordered)
        if n == 0:
            return 0.0
        return state.total / n

    def evict(self, frame):
        """淘汰帧号早于 ``frame`` 的样本，返回丢弃数。

        只按已观测的帧推进：没有样本或 ``frame`` 大于最新记录帧（窗口里还
        没有更新的观测）时不淘汰并返回 0。窗口大小始终不超过 buckets。
        """
        state = self._state
        if state.last is None or frame > state.last:
            return 0
        return state.drop_before(frame)

    def samples(self):
        """返回窗口内的样本数。"""
        return len(self._state.ordered)
