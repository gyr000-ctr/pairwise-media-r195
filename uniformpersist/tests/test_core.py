import math

import pytest

import uniformpersist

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


def _u():
    return uniformpersist.UniformPersist(16)

CASES = [
    ('bind_int', lambda: isinstance(_u().bind('a', 4), int)),
    ('first_zero', lambda: _u().bind('a', 4) == 0),
    ('start_value', lambda: (_u().bind('a', 4), _u().start('a'))[1] == 0),
    ('contiguous_two', lambda: (_u().bind('a', 4), _u().bind('b', 4))[1] == 4),
    ('segments_one', lambda: (_u().bind('a', 4), _u().free_segments())[1] == 1),
    ('release_true', lambda: (_u().bind('a', 4), _u().release('a'))[1] is True),
    ('merge_after_release', lambda: (_u().bind('a', 4), _u().bind('b', 4), _u().release('a'), _u().release('b'), _u().free_segments())[4] == 1),
    ('compact_noop', lambda: (_u().bind('a', 4), _u().bind('b', 4), _u().release('a'), _u().compact())[3] >= 0),
    ('too_large', lambda: (_u().bind('a', 4), _u().bind('b', 99))[1] == -1),
    ('dup_bind', lambda: (_u().bind('a', 4), _u().bind('a', 4))[1] == -1),
    ('empty_buffer', lambda: (_u().bind('a', 4), _raises(lambda: _u().bind('', 4)))[1]),
    ('bad_size', lambda: (_u().bind('a', 4), _raises(lambda: _u().bind('b', 0)))[1]),
    ('release_unknown', lambda: (_u().bind('a', 4), _u().release('zz'))[1] is False),
    ('bad_slots', lambda: (_u().free_segments(), _raises(lambda: uniformpersist.UniformPersist(0)))[1]),
    ('perf_200k', lambda: _under(lambda: [(_u().bind('b%d' % (i % 8), 1), _u().release('b%d' % (i % 8))) for i in range(100000)], 0.15)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
