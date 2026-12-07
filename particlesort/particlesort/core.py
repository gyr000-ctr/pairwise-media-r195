"""不透明和半透明不能混排：不透明由近到远，半透明必须由远到近，否则混合会错。add(pid, depth, opaque) 返回是否成功，depth 必须有限，opaque 为布尔。order() 返回先不透明（由近到远）后半透明（由远到近）的名字列表；counts() 返回 (不透明数, 半透明数)；index(pid) 返回在 order 中的位置。边界：pid 为空串、重复 add、depth 为 NaN、opaque 非布尔、空粒子取 order；其中前三类抛 ValueError，重复 add 返回 False，空粒子返回空列表。硬性能：十万粒子排序一次总耗时不超过 150 毫秒；朴素做法每次全量比较排序，必然超时。结构性要求：必须维护「不透明表 + 半透明表」两张结构，两组各自保持单调的深度游标。领域约束：两组必须分别按相反深度序输出（同深度保持提交顺序），且不透明段必须整体排在半透明段之前。 工作目录为仓库内的 particlesort/。 验收：cd particlesort && python -m pytest tests -q。 实现只允许使用 Python 标准库。"""


class ParticleSort:
    """不透明和半透明不能混排：不透明由近到远，半透明必须由远到近，否则混合会错。构造参数 无；add(pid, depth, opaque) 返回是否成功，depth 必须有限，opaque 为布尔。order() 返回先不透明（由近到远）后半透明（由远到近）的名字列表；counts() 返回 (不透明数, 半透明数)；index(pid) 返回在 order 中的位置。边界：pid 为空串、重复 add、depth 为 NaN、opaque 非布尔、空粒子取 order，都要给出确定行为；其中前三类抛 ValueError，重复 add 返回 False，空粒子返回空列表。硬性能：二十万粒子排序一次总耗时不超过 300 毫秒；朴素做法每次全量比较排序，必然超时。结构性要求：必须维护「不透明表 + 半透明表」两张结构，两组各自保持单调的深度游标。领域约束：两组必须分别按相反深度序输出（同深度保持提交顺序），且不透明段必须整体排在半透明段之前。"""

    def __init__(self):
        """构造"""
        raise NotImplementedError

    def add(self, pid, depth, opaque):
        """登记"""
        raise NotImplementedError

    def order(self):
        """输出顺序"""
        raise NotImplementedError

    def counts(self):
        """两组数量"""
        raise NotImplementedError

    def index(self, pid):
        """位置"""
        raise NotImplementedError
