import pandas as pd

from testbed5g.collect.dataset import EMBARGO_WINDOWS, assign_split


def test_blocked_split_is_ordered_with_embargo():
    s = assign_split(500)
    first = {k: s.index(k) for k in ("train", "val", "test")}
    assert first["train"] < first["val"] < first["test"]
    # no val/test window appears before a train window, and embargo sits between blocks
    last_train = max(i for i, x in enumerate(s) if x == "train")
    first_val = min(i for i, x in enumerate(s) if x == "val")
    assert first_val - last_train == EMBARGO_WINDOWS + 1
    assert s.count("embargo") == 2 * EMBARGO_WINDOWS
    assert 0.5 < s.count("train") / 500 < 0.62


def test_small_inputs_do_not_crash():
    assert len(assign_split(0)) == 0
    assert len(assign_split(5)) == 5


def test_drop_lab_down_removes_windows_without_gnb():
    from testbed5g.collect.dataset import drop_lab_down

    w = pd.DataFrame({"gnb_count": [1.0, 1.0, 0.0, 0.0], "reg_req": [1, 0, 0, 0]})
    assert len(drop_lab_down(w)) == 2
