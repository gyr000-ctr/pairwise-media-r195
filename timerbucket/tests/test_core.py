import math

import pytest

import timerbucket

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


def _t():
    return timerbucket.TimerBucket(100)

CASES = [
    ('record_bool', lambda: isinstance(_t().record(0, 1.0), bool)),
    ('samples_one', lambda: (_t().record(0, 1.0), _t().samples())[1] == 1),
    ('mean_value', lambda: (_t().record(0, 1.0), _t().record(1, 3.0), abs(_t().mean() - 2.0) < 1e-9)[2]),
    ('p95_small', lambda: (_t().record(0, 1.0), _t().p95())[1] == 1.0),
    ('p95_rank', lambda: ([_t().record(i, float(i)) for i in range(100)], _t().p95())[1] == 95.0),
    ('evict_counts', lambda: ([_t().record(i, 1.0) for i in range(5)], _t().evict(1000))[1] == 0),
    ('evict_old', lambda: ([_t().record(i, 1.0) for i in range(5)], _t().evict(3))[1] == 3),
    ('window_bounded', lambda: ([_t().record(i, 1.0) for i in range(200)], _t().samples())[1] <= 100),
    ('dup_frame', lambda: (_t().record(0, 1.0), _t().record(0, 2.0))[1] is False),
    ('bad_ms', lambda: (_t().record(0, 1.0), _raises(lambda: _t().record(1, -1.0)))[1]),
    ('nan_ms', lambda: (_t().record(0, 1.0), _raises(lambda: _t().record(1, float('nan'))))[1]),
    ('frame_regress', lambda: (_t().record(5, 1.0), _raises(lambda: _t().record(1, 1.0)))[1]),
    ('empty_p95', lambda: _t().p95() == 0.0),
    ('bad_buckets', lambda: (_t().samples(), _raises(lambda: timerbucket.TimerBucket(0)))[1]),
    ('perf_200k', lambda: _under(lambda: [(_t().record(i, float(i % 50)), _t().p95()) for i in range(100000)], 0.15)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
