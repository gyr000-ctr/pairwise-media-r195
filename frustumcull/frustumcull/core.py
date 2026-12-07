"""视锥体三态剔除。

构造参数 ``matrix`` 为 4x4 有限数矩阵（行主序），否则抛 ``ValueError``。
矩阵按 OpenGL 约定把世界坐标映射到裁剪空间，六个归一化平面由矩阵行组合得到：

    左   = row3 + row0
    右   = row3 - row0
    下   = row3 + row1
    上   = row3 - row1
    近   = row3 + row2
    远   = row3 - row2

平面 ``(a, b, c, d)`` 满足 ``a*x + b*y + c*z + d >= 0`` 表示位于视锥体内侧。
``sphere`` / ``box`` 返回 ``'in'`` / ``'out'`` / ``'cross'`` 三态。

性能：平面集合在构造时一次性算出并按矩阵数值缓存，``box`` / ``sphere``
只做线性的平面判定，不对每个盒子重算平面或顶点集。
"""

import math

# 归一化平面集合按矩阵的 16 个浮点数值缓存。游戏循环中通常反复用同一个
# 视图投影矩阵构造实例，命中缓存可把构造开销降到一次字典查找。
_PLANE_CACHE = {}
_CACHE_LIMIT = 1024

_REAL_TYPES = frozenset((int, float))


def _det4(m0, m1, m2, m3):
    """4x4 行列式（行主序，按第一行余子式展开）。"""
    a0, a1, a2, a3 = m0
    b0, b1, b2, b3 = m1
    c0, c1, c2, c3 = m2
    d0, d1, d2, d3 = m3
    return (
        a0 * (b1 * (c2 * d3 - c3 * d2) - b2 * (c1 * d3 - c3 * d1) + b3 * (c1 * d2 - c2 * d1))
        - a1 * (b0 * (c2 * d3 - c3 * d2) - b2 * (c0 * d3 - c3 * d0) + b3 * (c0 * d2 - c2 * d0))
        + a2 * (b0 * (c1 * d3 - c3 * d1) - b1 * (c0 * d3 - c3 * d0) + b3 * (c0 * d1 - c1 * d0))
        - a3 * (b0 * (c1 * d2 - c2 * d1) - b1 * (c0 * d2 - c2 * d0) + b2 * (c0 * d1 - c1 * d0))
    )


def _as_float(value, label):
    """把测试参数中的单个分量转成有限 float，否则抛 ValueError。"""
    kind = type(value)
    if kind is float:
        result = value
    elif kind is int:
        result = float(value)
    else:
        # bool 是 int 的子类，但不算数值分量；字符串、None 等同样拒绝。
        raise ValueError("%s must be a finite number" % label)
    if not math.isfinite(result):
        raise ValueError("%s must be a finite number" % label)
    return result


def _normalized(a, b, c, d):
    """把平面 (a, b, c, d) 单位化；退化平面视为奇异矩阵。"""
    length = math.sqrt(a * a + b * b + c * c)
    if not (length > 0.0) or not math.isfinite(length):
        raise ValueError("matrix is singular: degenerate frustum plane")
    inv = 1.0 / length
    return (a * inv, b * inv, c * inv, d * inv)


def _build_planes(vals):
    """由 16 个 float 计算并归一化六个平面，同时校验不可逆矩阵。"""
    m0 = vals[0:4]
    m1 = vals[4:8]
    m2 = vals[8:12]
    m3 = vals[12:16]
    det = _det4(m0, m1, m2, m3)
    if not math.isfinite(det) or det == 0.0:
        raise ValueError("matrix is singular")
    r0, r1, r2, r3 = m0, m1, m2, m3
    return (
        _normalized(r3[0] + r0[0], r3[1] + r0[1], r3[2] + r0[2], r3[3] + r0[3]),
        _normalized(r3[0] - r0[0], r3[1] - r0[1], r3[2] - r0[2], r3[3] - r0[3]),
        _normalized(r3[0] + r1[0], r3[1] + r1[1], r3[2] + r1[2], r3[3] + r1[3]),
        _normalized(r3[0] - r1[0], r3[1] - r1[1], r3[2] - r1[2], r3[3] - r1[3]),
        _normalized(r3[0] + r2[0], r3[1] + r2[1], r3[2] + r2[2], r3[3] + r2[3]),
        _normalized(r3[0] - r2[0], r3[1] - r2[1], r3[2] - r2[2], r3[3] - r2[3]),
    )


def _read_matrix(matrix):
    """校验 4x4 形状并返回按行展开的 16 个数值，该元组同时用作缓存键。"""
    try:
        if len(matrix) != 4:
            raise ValueError("matrix must be a 4x4 finite matrix")
    except TypeError:
        try:
            matrix = tuple(matrix)
        except TypeError:
            raise ValueError("matrix must be a 4x4 finite matrix") from None
        if len(matrix) != 4:
            raise ValueError("matrix must be a 4x4 finite matrix")

    m0, m1, m2, m3 = matrix
    try:
        values = (
            m0[0], m0[1], m0[2], m0[3],
            m1[0], m1[1], m1[2], m1[3],
            m2[0], m2[1], m2[2], m2[3],
            m3[0], m3[1], m3[2], m3[3],
        )
    except TypeError:
        raise ValueError("matrix must be a 4x4 finite matrix") from None
    except (IndexError, KeyError):
        raise ValueError("matrix must be a 4x4 finite matrix") from None
    except ValueError:
        raise ValueError("matrix must be a 4x4 finite matrix") from None
    if len(m0) != 4 or len(m1) != 4 or len(m2) != 4 or len(m3) != 4:
        raise ValueError("matrix must be a 4x4 finite matrix")

    if not (set(map(type, values)) <= _REAL_TYPES):
        raise ValueError("matrix components must be finite numbers")
    try:
        if not all(map(math.isfinite, values)):
            raise ValueError("matrix components must be finite numbers")
    except TypeError:
        raise ValueError("matrix components must be finite numbers") from None
    return values


class FrustumCull:
    """维护六个归一化平面的三态视锥剔除器。"""

    __slots__ = ("_planes",)

    def __init__(self, matrix):
        key = _read_matrix(matrix)
        planes = _PLANE_CACHE.get(key)
        if planes is None:
            # int 分量转为 float 后再计算平面。
            planes = _build_planes([float(v) for v in key])
            if len(_PLANE_CACHE) >= _CACHE_LIMIT:
                _PLANE_CACHE.clear()
            _PLANE_CACHE[key] = planes
        self._planes = planes

    def count(self):
        """返回平面数量（恒为 6）。"""
        return len(self._planes)

    def planes(self):
        """返回六个归一化平面 (a, b, c, d) 的列表。"""
        return list(self._planes)

    def sphere(self, x, y, z, r):
        """球的三态测试：按中心到各平面的距离与半径比较。"""
        if type(x) is not float:
            x = _as_float(x, "sphere x")
        if type(y) is not float:
            y = _as_float(y, "sphere y")
        if type(z) is not float:
            z = _as_float(z, "sphere z")
        if type(r) is not float:
            r = _as_float(r, "sphere radius")
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)
                and math.isfinite(r)) or not r > 0.0:
            raise ValueError("sphere requires a finite centre and a positive radius")

        inside = True
        for a, b, c, d in self._planes:
            # 中心到平面的有符号距离：dist < -r 整球在外，|dist| < r 跨界。
            dist = a * x + b * y + c * z + d
            if dist < -r:
                return "out"
            if dist < r:
                inside = False
        return "in" if inside else "cross"

    def box(self, x0, y0, z0, x1, y1, z1):
        """轴对齐盒的三态测试：p 顶点判外，n 顶点判内，任一平面为外即返回。"""
        if type(x0) is not float:
            x0 = _as_float(x0, "box x0")
        if type(y0) is not float:
            y0 = _as_float(y0, "box y0")
        if type(z0) is not float:
            z0 = _as_float(z0, "box z0")
        if type(x1) is not float:
            x1 = _as_float(x1, "box x1")
        if type(y1) is not float:
            y1 = _as_float(y1, "box y1")
        if type(z1) is not float:
            z1 = _as_float(z1, "box z1")
        if (not (math.isfinite(x0) and math.isfinite(y0) and math.isfinite(z0)
                 and math.isfinite(x1) and math.isfinite(y1) and math.isfinite(z1))
                or x0 > x1 or y0 > y1 or z0 > z1):
            raise ValueError("box requires finite, ordered bounds")

        inside = True
        for a, b, c, d in self._planes:
            # 沿法线方向最远的“正顶点” p 用于判外：任一分量为正则取大端。
            if a > 0.0:
                px = x1
                nx = x0
            else:
                px = x0
                nx = x1
            if b > 0.0:
                py = y1
                ny = y0
            else:
                py = y0
                ny = y1
            if c > 0.0:
                pz = z1
                nz = z0
            else:
                pz = z0
                nz = z1
            if a * px + b * py + c * pz + d < 0.0:
                return "out"
            # p 在内侧而 n 顶点在外侧 => 该平面穿过盒子，整体为跨界。
            if a * nx + b * ny + c * nz + d < 0.0:
                inside = False
        return "in" if inside else "cross"
