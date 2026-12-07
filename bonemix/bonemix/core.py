"""混合要归一化：两套骨架的权重和可能不是 1，直接插值会让姿势整体偏。构造参数 t 为 [0,1] 内有限数，非法抛 ValueError。add(bone, parent, a, b, wa, wb) 返回是否成功，a/b 为姿势值或 None，wa/wb 为权重或 None；pose(bone) 返回归一化后的混合值；weight(bone) 返回实际使用的 t；clamped() 返回系数被父链钳制的骨骼数。边界：bone 为空串、重复 add、父未登记、成环、权重非正、两侧都为 None、t 越界；全部抛 ValueError 或 KeyError。硬性能：十万次 pose 调用总耗时不超过 75 毫秒；朴素做法每次重建整条链，必然超时。结构性要求：必须维护「骨骼→(父, a, b, wa, wb)」表 + 实际系数缓存，系数按父链自顶向下推一次。领域约束：pose 必须等于 ((1 减 t) 乘 a 乘 wa 加 t 乘 b 乘 wb) 除以 ((1 减 t) 乘 wa 加 t 乘 wb)，且子骨骼系数不得超过父骨骼系数。 工作目录为仓库内的 bonemix/。 验收：cd bonemix && python -m pytest tests -q。 实现只允许使用 Python 标准库。"""


class BoneMix:
    """混合要归一化：两套骨架的权重和可能不是 1，直接插值会让姿势整体偏。构造参数 t 为 [0,1] 内有限数，否则抛 ValueError。add(bone, parent, a, b, wa, wb) 返回是否成功，a/b 为姿势值或 None，wa/wb 为权重或 None；pose(bone) 返回归一化后的混合值；weight(bone) 返回实际使用的 t；clamped() 返回系数被父链钳制的骨骼数。边界：bone 为空串、重复 add、父未登记、成环、权重非正、两侧都为 None、t 越界，都要给出确定行为；全部抛 ValueError 或 KeyError。硬性能：二十万次 pose 调用总耗时不超过 150 毫秒；朴素做法每次重建整条链，必然超时。结构性要求：必须维护「骨骼→(父, a, b, wa, wb)」表 + 实际系数缓存，系数按父链自顶向下推一次。领域约束：pose 必须等于 ((1 减 t) 乘 a 乘 wa 加 t 乘 b 乘 wb) 除以 ((1 减 t) 乘 wa 加 t 乘 wb)，且子骨骼系数不得超过父骨骼系数。"""

    def __init__(self, t):
        """构造"""
        raise NotImplementedError

    def add(self, bone, parent, a, b, wa, wb):
        """登记"""
        raise NotImplementedError

    def pose(self, bone):
        """混合"""
        raise NotImplementedError

    def weight(self, bone):
        """实际系数"""
        raise NotImplementedError

    def clamped(self):
        """钳制数"""
        raise NotImplementedError
