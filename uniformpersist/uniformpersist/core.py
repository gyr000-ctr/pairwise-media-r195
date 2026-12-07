"""同一 buffer 的常量块必须占连续槽：碎片化了就要搬，不能东一块西一块。构造参数 slots 为正整数总槽数，非法抛 ValueError。bind(buffer, size) 返回起始槽号，无连续段返回 -1，size 为正整数；release(buffer) 返回是否成功；free_segments() 返回空闲段数；compact() 返回搬移块数；start(buffer) 返回起始槽号。边界：buffer 为空串、size 非正、重复 bind、release 未绑定、size 超总槽、slots 为 0；其中前三类与 slots 为 0 抛 ValueError，重复 bind 返回 -1，release 未绑定返回 False。硬性能：十万次 bind 与 release 交替执行总耗时不超过 150 毫秒；朴素做法每次扫描全部槽，必然超时。结构性要求：必须维护「空闲段表（起点, 长度）」+「buffer→(起点, 长度)」两张结构，分配只查段表。领域约束：同一 buffer 的全部常量必须落在一段连续槽内，释放后相邻空闲段必须合并（free_segments 反映合并结果）。 工作目录为仓库内的 uniformpersist/。 验收：cd uniformpersist && python -m pytest tests -q。 实现只允许使用 Python 标准库。"""


class UniformPersist:
    """同一 buffer 的常量块必须占连续槽：碎片化了就要搬，不能东一块西一块。构造参数 slots 为正整数总槽数，否则抛 ValueError。bind(buffer, size) 返回起始槽号，无连续段返回 -1，size 为正整数；release(buffer) 返回是否成功；free_segments() 返回空闲段数；compact() 返回搬移块数；start(buffer) 返回起始槽号。边界：buffer 为空串、size 非正、重复 bind、release 未绑定、size 超总槽、slots 为 0，都要给出确定行为；其中前三类与 slots 为 0 抛 ValueError，重复 bind 返回 -1，release 未绑定返回 False。硬性能：二十万次 bind 与 release 交替执行总耗时不超过 300 毫秒；朴素做法每次扫描全部槽，必然超时。结构性要求：必须维护「空闲段表（起点, 长度）」+「buffer→(起点, 长度)」两张结构，分配只查段表。领域约束：同一 buffer 的全部常量必须落在一段连续槽内，释放后相邻空闲段必须合并（free_segments 反映合并结果）。"""

    def __init__(self, slots):
        """构造"""
        raise NotImplementedError

    def bind(self, buffer, size):
        """绑定"""
        raise NotImplementedError

    def release(self, buffer):
        """释放"""
        raise NotImplementedError

    def free_segments(self):
        """空闲段"""
        raise NotImplementedError

    def compact(self):
        """整理"""
        raise NotImplementedError

    def start(self, buffer):
        """起始槽"""
        raise NotImplementedError
