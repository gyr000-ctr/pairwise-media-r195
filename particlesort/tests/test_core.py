import math

import pytest

import particlesort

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


def _p():
    return particlesort.ParticleSort()

CASES = [
    ('add_bool', lambda: isinstance(_p().add('a', 0.5, True), bool)),
    ('order_one', lambda: (_p().add('a', 0.5, True), _p().order())[1] == ['a']),
    ('opaque_near_first', lambda: (_p().add('far', 0.9, True), _p().add('near', 0.1, True), _p().order())[2] == ['near', 'far']),
    ('alpha_far_first', lambda: (_p().add('near', 0.1, False), _p().add('far', 0.9, False), _p().order())[2] == ['far', 'near']),
    ('opaque_before_alpha', lambda: (_p().add('t', 0.9, False), _p().add('o', 0.1, True), _p().order())[2] == ['o', 't']),
    ('counts_tuple', lambda: (_p().add('a', 0.5, True), _p().add('b', 0.6, False), _p().counts())[2] == (1, 1)),
    ('stable_same_depth', lambda: (_p().add('x', 0.5, True), _p().add('y', 0.5, True), _p().order())[2] == ['x', 'y']),
    ('index_value', lambda: (_p().add('a', 0.5, True), _p().index('a'))[1] == 0),
    ('index_unknown', lambda: _p().index('zz') == -1),
    ('dup_pid', lambda: (_p().add('a', 0.5, True), _p().add('a', 0.6, True))[1] is False),
    ('empty_pid', lambda: (_p().add('a', 0.5, True), _raises(lambda: _p().add('', 0.5, True)))[1]),
    ('nan_depth', lambda: (_p().add('a', 0.5, True), _raises(lambda: _p().add('b', float('nan'), True)))[1]),
    ('bad_opaque', lambda: (_p().add('a', 0.5, True), _raises(lambda: _p().add('b', 0.5, 1)))[1]),
    ('empty_order', lambda: _p().order() == []),
    ('perf_200k', lambda: _under(lambda: ([_p().add('p%d' % i, (i % 997) / 997.0, i % 2 == 0) for i in range(100000)] and [_p().order()] and 1), 0.15)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
