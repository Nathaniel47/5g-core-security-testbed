from testbed5g import config
from testbed5g.traffic.benign import BENIGN_POOL, SETTLE_SECONDS, make_schedule


def test_schedule_is_seeded():
    a = make_schedule(1, 1800)
    assert a == make_schedule(1, 1800)
    assert a != make_schedule(2, 1800)
    assert len(a) > 50


def test_schedule_respects_pool_overlap_and_cap():
    sched = make_schedule(7, 3600, max_concurrent=10)
    lo, hi = BENIGN_POOL
    last_end: dict[str, float] = {}
    for a in sched:
        idx = int(a.imsi[len(config.MCC + config.MNC) :])
        assert lo <= idx <= hi
        assert last_end.get(a.imsi, -1) <= a.offset_s  # a phone is never started twice at once
        last_end[a.imsi] = a.offset_s + a.online_s + SETTLE_SECONDS
        assert 12 <= a.online_s <= 180 and 1 <= a.pings <= 4
    offsets = [a.offset_s for a in sched]
    assert offsets == sorted(offsets)
    for a in sched:
        active = sum(
            1 for b in sched if b.offset_s <= a.offset_s < b.offset_s + b.online_s + SETTLE_SECONDS
        )
        assert active <= 10


def test_attack_phones_are_not_used_by_benign_traffic():
    assert BENIGN_POOL[1] < 101
