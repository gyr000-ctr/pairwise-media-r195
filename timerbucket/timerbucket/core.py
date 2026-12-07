"""GPU 计时要滚动统计：只算最近若干帧，过老的样本必须淘汰，否则性能回归会被平均掉。构造参数 buckets 为正整数窗口帧数，非法抛 ValueError。record(frame, ms) 返回是否成功，ms 为非负有限数；p95() 返回窗口 95 分位；mean() 返回均值；evict(frame) 丢弃早于 frame 减 buckets 的样本并返回丢弃数；samples() 返回窗口内样本数。边界：ms 为负或 NaN、frame 倒退、重复 record 同帧、窗口为空取 p95；其中前三类抛 ValueError，窗口为空返回 0.0。硬性能：十万次 record 与 p95 交替执行总耗时不超过 150 毫秒；朴素做法每次重排全部样本，必然超时。结构性要求：必须维护「帧号→耗时」环形窗口 + 有序索引，p95 只做一次定位。领域约束：p95 必须等于窗口内按耗时升序取第 ceil(0.95 乘 n) 个（秩法，不插值），且窗口大小不得超过 buckets。 工作目录为仓库内的 timerbucket/。 验收：cd timerbucket && python -m pytest tests -q。 实现只允许使用 Python 标准库。"""


class TimerBucket:
    """GPU 计时要滚动统计：只算最近若干帧，过老的样本必须淘汰，否则性能回归会被平均掉。构造参数 buckets 为正整数窗口帧数，否则抛 ValueError。record(frame, ms) 返回是否成功，ms 为非负有限数；p95() 返回窗口 95 分位；mean() 返回均值；evict(frame) 丢弃早于 frame 减 buckets 的样本并返回丢弃数；samples() 返回窗口内样本数。边界：ms 为负或 NaN、frame 倒退、重复 record 同帧、窗口为空取 p95，都要给出确定行为；其中前三类抛 ValueError，窗口为空返回 0.0。硬性能：二十万次 record 与 p95 交替执行总耗时不超过 300 毫秒；朴素做法每次重排全部样本，必然超时。结构性要求：必须维护「帧号→耗时」环形窗口 + 有序索引，p95 只做一次定位。领域约束：p95 必须等于窗口内按耗时升序取第 ceil(0.95 乘 n) 个（秩法，不插值），且窗口大小不得超过 buckets。"""

    def __init__(self, buckets):
        """构造"""
        raise NotImplementedError

    def record(self, frame, ms):
        """记录"""
        raise NotImplementedError

    def p95(self):
        """95 分位"""
        raise NotImplementedError

    def mean(self):
        """均值"""
        raise NotImplementedError

    def evict(self, frame):
        """淘汰"""
        raise NotImplementedError

    def samples(self):
        """样本数"""
        raise NotImplementedError
