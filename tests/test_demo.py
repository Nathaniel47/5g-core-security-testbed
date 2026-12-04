import pytest
from streamlit.testing.v1 import AppTest

from dashboard import replay


@pytest.fixture(scope="module")
def d():
    return replay.load()


@pytest.mark.parametrize("example", ["benign", *replay.ATTACKS])
def test_every_example_has_scores_and_alarm_flags(d, example):
    s = replay.pick_stretch(d["scores"], d["data"], example)
    assert len(s) > 10 and not s[replay.DETECTORS].isna().any().any()
    assert (example == "benign") == (not s.attack.any())
    assert replay.alarms(s, d["thresholds"]).shape == (len(s), len(replay.DETECTORS))


def test_stretch_only_uses_held_out_test_runs(d):
    for ex in replay.ATTACKS:
        s = replay.pick_stretch(d["scores"], d["data"], ex)
        assert set(s.run_id) <= set(d["data"][d["data"].split == "test"].run_id)


def test_missed_attack_has_no_delay(d):
    s = replay.pick_stretch(d["scores"], d["data"], "A5_pdu_session_flood")
    f = replay.alarms(s, d["thresholds"])
    assert replay.first_alarm_delay(s, f, "static_threshold") is None
    assert replay.first_alarm_delay(s, f, "pca_reconstruction") == 0.0


def test_app_runs_and_switches_example():
    at = AppTest.from_file(str(replay.ROOT / "dashboard" / "app.py"), default_timeout=30).run()
    assert not at.exception
    next(b for b in at.button if b.label == "A3 unknown-subscriber flood").click().run()
    assert not at.exception and at.session_state.example == "A3_unknown_subscriber_flood"
