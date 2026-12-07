import math

import pytest

import frustumcull

def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


M = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]


def _f():
    return frustumcull.FrustumCull(M)

CASES = [
    ('count_six', lambda: _f().count() == 6),
    ('sphere_in', lambda: _f().sphere(0.0, 0.0, 0.5, 0.1) == 'in'),
    ('sphere_out', lambda: _f().sphere(5.0, 0.0, 0.5, 0.1) == 'out'),
    ('sphere_cross', lambda: _f().sphere(1.0, 0.0, 0.5, 0.5) == 'cross'),
    ('box_in', lambda: _f().box(-0.5, -0.5, -0.5, 0.5, 0.5, 0.5) == 'in'),
    ('box_out', lambda: _f().box(5.0, 5.0, 5.0, 6.0, 6.0, 6.0) == 'out'),
    ('box_cross', lambda: _f().box(0.5, -0.5, -0.5, 2.0, 0.5, 0.5) == 'cross'),
    ('planes_normalized', lambda: all(abs((p[0] ** 2 + p[1] ** 2 + p[2] ** 2) ** 0.5 - 1.0) < 1e-6 for p in _f().planes())),
    ('bad_shape', lambda: (_f().count(), _raises(lambda: frustumcull.FrustumCull([[1.0, 0.0], [0.0, 1.0]])))[1]),
    ('nan_matrix', lambda: (_f().count(), _raises(lambda: frustumcull.FrustumCull([[float('nan')] * 4] * 4)))[1]),
    ('bad_radius', lambda: (_f().count(), _raises(lambda: _f().sphere(0.0, 0.0, 0.5, 0.0)))[1]),
    ('bad_box', lambda: (_f().count(), _raises(lambda: _f().box(1.0, 0.0, 0.0, -1.0, 1.0, 1.0)))[1]),
    ('nan_point', lambda: (_f().count(), _raises(lambda: _f().sphere(float('nan'), 0.0, 0.0, 1.0)))[1]),
    ('deep_box_in', lambda: _f().box(-0.9, -0.9, -0.9, 0.9, 0.9, 0.9) == 'in'),
    ('perf_100k', lambda: _under(lambda: [_f().box(i % 2 - 1.0, -0.5, -0.5, i % 2 + 0.5, 0.5, 0.5) for i in range(100000)], 0.15)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
