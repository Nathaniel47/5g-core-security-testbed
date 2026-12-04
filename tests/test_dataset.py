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


def test_campaign_covers_every_attack_once_per_role():
    from testbed5g.attacks.scenarios import ATTACKS
    from testbed5g.collect.campaign import mixed_runs, role_of

    runs = mixed_runs()
    for role in ("val", "test"):
        combos = [(a[0], a[1]) for r in runs if r["role"] == role for a in r["attacks"]]
        assert sorted(combos) == sorted(ATTACKS)
    assert role_of("mix_01") == "val" and role_of("mix_10") == "test"
    assert role_of("benign_01") is None
    assert len({r["run_id"] for r in runs}) == 10 and len({r["seed"] for r in runs}) == 10


def test_campaign_attacks_do_not_overlap_within_a_run():
    from testbed5g.collect.campaign import MIX_MINUTES, mixed_runs

    for r in mixed_runs():
        ats = sorted(a[2] for a in r["attacks"])
        assert ats[1] - ats[0] >= 300  # an attack lasts at most about 100 s
        assert ats[-1] + 150 < MIX_MINUTES * 60


def test_manifest_hash_and_counts(tmp_path):
    from testbed5g.collect.dataset import manifest

    ds = pd.DataFrame({"run_id": ["a", "a", "b"], "split": ["train", "val", "test"],
                       "label": ["benign", "benign", "A1"]})  # fmt: skip
    p = tmp_path / "d.parquet"
    ds.to_parquet(p)
    m = manifest(ds, p)
    assert m["version"] == "v1" and m["n_windows"] == 3 and len(m["sha256"]) == 64
    assert m["split_counts"] == {"test": 1, "train": 1, "val": 1}
