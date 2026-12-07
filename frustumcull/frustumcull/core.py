"""剔除要三态：整块在内、整块在外、还是跨界，跨界不能直接丢。构造参数 matrix 为 4x4 有限数矩阵（行主序），非法抛 ValueError。planes() 返回 6 个归一化平面；sphere(x, y, z, r) 返回 in/out/cross；box(x0, y0, z0, x1, y1, z1) 返回 in/out/cross；count() 返回平面数。边界：矩阵形状不符、分量 NaN、矩阵奇异、半径非正、盒子反序、点含 NaN；全部抛 ValueError。硬性能：十万次 box 测试总耗时不超过 150 毫秒；朴素做法每次重算平面与顶点集，必然超时。结构性要求：必须维护「6 个归一化平面」数组，球测试用中心距离加半径，盒子测试用 p 顶点与 n 顶点。领域约束：球必须按中心到平面距离与半径比较得出三态，盒子必须选沿法线的 p 顶点判外、n 顶点判内，任一平面判定为外即可提前返回 out。 工作目录为仓库内的 frustumcull/。 验收：cd frustumcull && python -m pytest tests -q。 实现只允许使用 Python 标准库。"""


class FrustumCull:
    """剔除要三态：整块在内、整块在外、还是跨界，跨界不能直接丢。构造参数 matrix 为 4x4 有限数矩阵（行主序），否则抛 ValueError。planes() 返回 6 个归一化平面；sphere(x, y, z, r) 返回 in/out/cross；box(x0, y0, z0, x1, y1, z1) 返回 in/out/cross；count() 返回平面数。边界：矩阵形状不符、分量 NaN、矩阵奇异、半径非正、盒子反序、点含 NaN，都要给出确定行为；全部抛 ValueError。硬性能：十万次 box 测试总耗时不超过 300 毫秒；朴素做法每次重算平面与顶点集，必然超时。结构性要求：必须维护「6 个归一化平面」数组，球测试用中心距离加半径，盒子测试用 p 顶点与 n 顶点。领域约束：球必须按中心到平面距离与半径比较得出三态，盒子必须选沿法线的 p 顶点判外、n 顶点判内，任一平面判定为外即可提前返回 out。"""

    def __init__(self, matrix):
        """构造"""
        raise NotImplementedError

    def planes(self):
        """平面"""
        raise NotImplementedError

    def sphere(self, x, y, z, r):
        """球测试"""
        raise NotImplementedError

    def box(self, x0, y0, z0, x1, y1, z1):
        """盒测试"""
        raise NotImplementedError

    def count(self):
        """平面数"""
        raise NotImplementedError
