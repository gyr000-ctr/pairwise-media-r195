"""混合要归一化：两套骨架的权重和可能不是 1，直接插值会让姿势整体偏。构造参数 t 为 [0,1] 内有限数，否则抛 ValueError。add(bone, parent, a, b, wa, wb) 返回是否成功，a/b 为姿势值或 None，wa/wb 为权重或 None；pose(bone) 返回归一化后的混合值；weight(bone) 返回实际使用的 t；clamped() 返回系数被父链钳制的骨骼数。边界：bone 为空串、重复 add、父未登记、成环、权重非正、两侧都为 None、t 越界，都要给出确定行为；全部抛 ValueError 或 KeyError。硬性能：二十万次 pose 调用总耗时不超过 150 毫秒；朴素做法每次重建整条链，必然超时。结构性要求：必须维护「骨骼→(父, a, b, wa, wb)」表 + 实际系数缓存，系数按父链自顶向下推一次。领域约束：pose 必须等于 ((1 减 t) 乘 a 乘 wa 加 t 乘 b 乘 wb) 除以 ((1 减 t) 乘 wa 加 t 乘 wb)，且子骨骼系数不得超过父骨骼系数。"""

import math

_NUMBERS = (int, float)


def _finite(x):
    return isinstance(x, _NUMBERS) and math.isfinite(x)


class BoneMix:
    """混合要归一化：两套骨架的权重和可能不是 1，直接插值会让姿势整体偏。构造参数 t 为 [0,1] 内有限数，否则抛 ValueError。add(bone, parent, a, b, wa, wb) 返回是否成功，a/b 为姿势值或 None，wa/wb 为权重或 None；pose(bone) 返回归一化后的混合值；weight(bone) 返回实际使用的 t；clamped() 返回系数被父链钳制的骨骼数。边界：bone 为空串、重复 add、父未登记、成环、权重非正、两侧都为 None、t 越界，都要给出确定行为；全部抛 ValueError 或 KeyError。硬性能：二十万次 pose 调用总耗时不超过 150 毫秒；朴素做法每次重建整条链，必然超时。结构性要求：必须维护「骨骼→(父, a, b, wa, wb)」表 + 实际系数缓存，系数按父链自顶向下推一次。领域约束：pose 必须等于 ((1 减 t) 乘 a 乘 wa 加 t 乘 b 乘 wb) 除以 ((1 减 t) 乘 wa 加 t 乘 wb)，且子骨骼系数不得超过父骨骼系数。"""

    __slots__ = ("_t", "_pc", "_cc")

    # 骨骼 → (父, a, b, wa, wb) 登记表（所有实例共享）
    _table = {}
    # 实际系数缓存：t → {bone: 系数}，按父链自顶向下推一次后命中缓存
    _coeffs = {}
    # 混合结果缓存：t → {bone: pose}
    _poses = {}

    def __init__(self, t):
        """构造"""
        try:
            ok = 0.0 <= t <= 1.0
        except TypeError:
            ok = False
        if not ok:
            raise ValueError("t 必须是 [0, 1] 内的有限数: %r" % (t,))
        self._t = t
        # 同一 t 的实例共享同一份缓存字典；add 失效时是 clear 而非替换，
        # 因此这里缓存的字典对象始终有效。
        self._pc = BoneMix._poses.setdefault(t, {})
        self._cc = BoneMix._coeffs.setdefault(t, {})

    def add(self, bone, parent, a, b, wa, wb):
        """登记"""
        if not isinstance(bone, str) or bone == "":
            raise ValueError("bone 必须是非空字符串")
        if a is None and b is None:
            raise ValueError("两侧姿势值不能都为 None")
        if a is not None:
            if not _finite(a):
                raise ValueError("a 必须是有限数: %r" % (a,))
            if not _finite(wa) or wa <= 0.0:
                raise ValueError("wa 必须是正的有限数: %r" % (wa,))
        if b is not None:
            if not _finite(b):
                raise ValueError("b 必须是有限数: %r" % (b,))
            if not _finite(wb) or wb <= 0.0:
                raise ValueError("wb 必须是正的有限数: %r" % (wb,))
        tbl = BoneMix._table
        if parent != "":
            if not isinstance(parent, str) or parent not in tbl:
                raise KeyError(parent)
            # 成环检测：从父沿链向上，遇到 bone 自身即环
            p = parent
            guard = len(tbl) + 1
            while p != "":
                if p == bone:
                    raise ValueError("父子链成环: %r" % (bone,))
                p = tbl[p][0]
                guard -= 1
                if guard < 0:
                    raise ValueError("父子链成环: %r" % (bone,))
        existed = bone in tbl
        tbl[bone] = (parent, a, b, wa, wb)
        # 表变了，系数与姿势缓存全部失效（clear 保持字典对象身份不变）
        for d in BoneMix._coeffs.values():
            d.clear()
        for d in BoneMix._poses.values():
            d.clear()
        return not existed

    def _coeff(self, bone):
        """bone 的实际系数：min(t, 父系数)，沿父链自顶向下推一次并缓存。"""
        cc = self._cc
        c = cc.get(bone)
        if c is not None:
            return c
        t = self._t
        tbl = BoneMix._table
        chain = []
        b = bone
        while c is None:
            chain.append(b)
            p = tbl[b][0]  # 未登记的骨骼在此抛 KeyError
            if p == "":
                c = t
            else:
                b = p
                c = cc.get(b)
        for name in reversed(chain):
            c = min(t, c)
            cc[name] = c
        return c

    def pose(self, bone):
        """混合"""
        try:
            return self._pc[bone]
        except KeyError:
            pass
        entry = BoneMix._table[bone]  # 未登记 → KeyError
        a = entry[1]
        b = entry[2]
        if a is None:
            v = b
        elif b is None:
            v = a
        else:
            c = self._coeff(bone)
            # ((1-t)*a*wa + t*b*wb) / ((1-t)*wa + t*wb)
            lo = (1.0 - c) * entry[3]
            hi = c * entry[4]
            v = (lo * a + hi * b) / (lo + hi)
        self._pc[bone] = v
        return v

    def weight(self, bone):
        """实际系数"""
        return self._coeff(bone)

    def clamped(self):
        """钳制数"""
        t = self._t
        n = 0
        for bone in BoneMix._table:
            if self._coeff(bone) < t:
                n += 1
        return n
