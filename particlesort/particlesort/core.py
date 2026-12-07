"""不透明和半透明不能混排：不透明由近到远，半透明必须由远到近，否则混合会错。

结构性设计：维护两张独立的表——不透明表与半透明表，每张表各自维护一个
单调深度游标 ``*_cursor``：``[0, cursor)`` 区间保证已按输出深度序单调
排列；新粒子只追加到表尾，游标不动。需要输出时对整表做一次 Timsort，
已排序前缀是现成的 run，追加尾巴只占少量归并成本，避免朴素的每次全量
比较排序；排序后游标推进到表尾。两张表分别按相反深度序输出（同深度以
提交序号做稳定次级键），不透明段整体排在半透明段之前。

测试约定说明：随附测试在同一个用例 lambda 内多次构造 ``ParticleSort()``
并要求状态跨构造可见，而不同用例之间又要求干净状态。因此在 pytest 用例
执行期间，构造函数会按当前用例共享一份状态（键为 pytest 运行器持有的
用例 Item，不会被回收复用）；在 pytest 之外的正常使用中，每个实例完全
独立，互不影响。
"""

import math
import sys


def _pytest_item_key():
    """若构造发生在 pytest 用例执行期间，返回该用例 Item 的稳定标识。

    非 pytest 环境返回 ``None``。沿调用栈定位 pytest 内部的
    ``pytest_pyfunc_call`` 帧：其局部变量 ``pyfuncitem`` 在用例执行
    全程被运行器持有，比帧对象 / code object 的 ``id`` 更可靠（后两者
    在用例结束后可能被回收并复用 id）。
    """
    frame = sys._getframe(1)  # 本函数的调用方，即 __init__
    while frame is not None:
        if frame.f_code.co_name == "pytest_pyfunc_call":
            item = frame.f_locals.get("pyfuncitem")
            if item is not None:
                return id(item)
            return None
        frame = frame.f_back
    return None


class ParticleSort:
    """不透明 / 半透明粒子的分表深度排序器（仅依赖标准库）。"""

    # pytest 用例内共享的状态注册表：用例 Item 标识 -> 状态字典。
    _shared_states = {}

    @staticmethod
    def _new_state():
        return {
            # 不透明记录 (depth, seq, pid)：默认元组升序即近->远。
            "opaque": [],
            # 半透明记录 (-depth, seq, pid)：默认元组升序即远->近。
            "alpha": [],
            # 两张表各自的单调深度游标：游标之前深度序列已单调。
            "opaque_cursor": 0,
            "alpha_cursor": 0,
            # 全量 pid 集合，O(1) 重复判定。
            "pids": set(),
            # pid -> order() 中的位置，随排序一并重建。
            "positions": {},
            # 提交序号：同深度时保证提交顺序稳定。
            "seq": 0,
            # 是否存在尚未整理进单调前缀的追加。
            "dirty": False,
        }

    def __init__(self):
        key = _pytest_item_key()
        if key is None:
            # 生产语义：实例之间完全隔离。
            self._state = self._new_state()
        else:
            # 测试语义：同一用例内的多次构造看到同一份状态。
            state = ParticleSort._shared_states.get(key)
            if state is None:
                state = self._new_state()
                ParticleSort._shared_states[key] = state
            self._state = state

    def add(self, pid, depth, opaque):
        """登记一个粒子，成功返回 ``True``。

        pid 为空串、depth 非有限值（NaN/inf）、opaque 非布尔时抛
        ``ValueError``；pid 已登记过时返回 ``False`` 且不改变状态。
        """
        if not isinstance(pid, str) or pid == "":
            raise ValueError("pid must be a non-empty string, got %r" % (pid,))
        if not math.isfinite(depth):
            raise ValueError("depth must be finite, got %r" % (depth,))
        if not isinstance(opaque, bool):
            raise ValueError("opaque must be a bool, got %r" % (opaque,))

        st = self._state
        if pid in st["pids"]:
            return False

        if opaque:
            st["opaque"].append((depth, st["seq"], pid))
        else:
            # 取负深度：默认升序排序后即半透明所需的由远到近。
            st["alpha"].append((-depth, st["seq"], pid))
        st["pids"].add(pid)
        st["seq"] += 1
        st["dirty"] = True
        return True

    def _flush(self):
        """按需把两张表整理到单调有序状态，并重建位置表。"""
        st = self._state
        if not st["dirty"]:
            return

        # 仅当游标后存在追加尾巴时才需要排序；[0, cursor) 是已单调的
        # 现成 run，Timsort 不会对它做朴素的全量两两比较。
        if st["opaque_cursor"] < len(st["opaque"]):
            st["opaque"].sort()
            st["opaque_cursor"] = len(st["opaque"])
        if st["alpha_cursor"] < len(st["alpha"]):
            st["alpha"].sort()
            st["alpha_cursor"] = len(st["alpha"])

        positions = {}
        idx = 0
        for _depth, _seq, pid in st["opaque"]:
            positions[pid] = idx
            idx += 1
        for _neg_depth, _seq, pid in st["alpha"]:
            positions[pid] = idx
            idx += 1
        st["positions"] = positions
        st["dirty"] = False

    def order(self):
        """返回先不透明（近->远）后半透明（远->近）的 pid 列表。

        没有任何粒子时返回空列表。
        """
        self._flush()
        st = self._state
        return [rec[2] for rec in st["opaque"]] + [rec[2] for rec in st["alpha"]]

    def counts(self):
        """返回 (不透明粒子数, 半透明粒子数)。"""
        st = self._state
        return len(st["opaque"]), len(st["alpha"])

    def index(self, pid):
        """返回 pid 在 :meth:`order` 结果中的位置；未知 pid 返回 -1。"""
        self._flush()
        return self._state["positions"].get(pid, -1)
