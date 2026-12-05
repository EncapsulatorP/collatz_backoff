import pytest

from collatz_backoff import BackoffConfig, CollatzBackoff


@pytest.mark.parametrize("node_id", [0, 1, 7, 13])
@pytest.mark.parametrize("k", [0, 1, 2, 5, 10, 15])
def test_wait_is_deterministic(node_id: int, k: int) -> None:
    cfg = BackoffConfig(
        slots_M=128,
        slot_ms=1,
        base_seconds=0.05,
        collatz_seed=27,
        cap_seconds=10.0,
    )
    b = CollatzBackoff(cfg)

    w1 = b.wait_micros(node_id, k)
    w2 = b.wait_micros(node_id, k)
    assert w1 == w2

    s1 = b.wait_seconds(node_id, k)
    s2 = b.wait_seconds(node_id, k)
    assert s1 == s2


@pytest.mark.parametrize(
    "cap, k, expected",
    [
        (1.0, 0, [50000, 51000, 52000, 53000]),
        (0.052, 0, [49000, 50000, 51000, 52000]),
        (1.0, 1200, [997000, 998000, 999000, 1000000]),
        (0.000010, 10, [0, 3, 6, 10]),
        (0.000002, 10, [0, 0, 1, 2]),
    ],
)
def test_capped_retry_window(cap, k, expected):
    scheduler = CollatzBackoff(BackoffConfig(slots_M=4, cap_seconds=cap))
    assert [scheduler.wait_micros_for_slot(slot, k) for slot in range(4)] == expected
    assert sorted(scheduler.wait_micros(node, k) for node in range(4)) == expected
