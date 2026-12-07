import math

import pytest

import bonemix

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


def _b():
    return bonemix.BoneMix(0.5)

CASES = [
    ('add_bool', lambda: isinstance(_b().add('hip', '', 0.0, 4.0, 1.0, 1.0), bool)),
    ('pose_even', lambda: (_b().add('hip', '', 0.0, 4.0, 1.0, 1.0), abs(_b().pose('hip') - 2.0) < 1e-9)[1]),
    ('pose_weighted', lambda: (_b().add('hip', '', 0.0, 4.0, 3.0, 1.0), abs(_b().pose('hip') - 1.0) < 1e-9)[1]),
    ('pose_extreme', lambda: (_b().add('hip', '', 0.0, 4.0, 1.0, 3.0), abs(_b().pose('hip') - 3.0) < 1e-9)[1]),
    ('weight_root', lambda: (_b().add('hip', '', 0.0, 4.0, 1.0, 1.0), _b().weight('hip'))[1] == 0.5),
    ('missing_left', lambda: (_b().add('b', '', None, 4.0, None, 2.0), _b().pose('b'))[1] == 4.0),
    ('missing_right', lambda: (_b().add('b', '', 2.0, None, 2.0, None), _b().pose('b'))[1] == 2.0),
    ('clamp_child', lambda: (lambda x: (x.add('a', '', 0.0, 4.0, 1.0, 1.0), x.add('b', 'a', 0.0, 4.0, 1.0, 1.0), x.weight('b'))[2])(bonemix.BoneMix(0.3)) == 0.3),
    ('clamped_zero', lambda: (lambda x: (x.add('a', '', 0.0, 1.0, 1.0, 1.0), x.clamped())[1])(bonemix.BoneMix(0.5)) == 0),
    ('dup_add', lambda: (_b().add('a', '', 1.0, 2.0, 1.0, 1.0), _b().add('a', '', 1.0, 2.0, 1.0, 1.0))[1] is False),
    ('empty_bone', lambda: (_b().add('a', '', 1.0, 2.0, 1.0, 1.0), _raises(lambda: _b().add('', '', 1.0, 2.0, 1.0, 1.0)))[1]),
    ('unknown_parent', lambda: (_b().add('a', '', 1.0, 2.0, 1.0, 1.0), _raises(lambda: _b().add('b', 'zz', 1.0, 2.0, 1.0, 1.0)))[1]),
    ('both_none', lambda: (_b().add('a', '', 1.0, 2.0, 1.0, 1.0), _raises(lambda: _b().add('b', '', None, None, 1.0, 1.0)))[1]),
    ('bad_weight', lambda: (_b().add('a', '', 1.0, 2.0, 1.0, 1.0), _raises(lambda: _b().add('b', '', 1.0, 2.0, 0.0, 1.0)))[1]),
    ('perf_200k', lambda: _under(lambda: ([_b().add('b%d' % i, '' if i == 0 else 'b%d' % (i - 1), float(i), float(i + 1), 1.0, 1.0) for i in range(200)] and [_b().pose('b%d' % (i % 200)) for i in range(100000)] and 1), 0.075)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
