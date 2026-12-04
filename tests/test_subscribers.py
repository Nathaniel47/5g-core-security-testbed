from testbed5g import config
from testbed5g.subscribers import make_subscribers, to_open5gs_document, ue_config


def test_count_and_unique_imsis():
    subs = make_subscribers()
    assert len(subs) == config.N_SUBSCRIBERS
    assert len({s["imsi"] for s in subs}) == len(subs)


def test_imsi_in_test_plmn_and_15_digits():
    for s in make_subscribers(10):
        assert s["imsi"].startswith(config.MCC + config.MNC)
        assert len(s["imsi"]) == 15 and s["imsi"].isdigit()


def test_seeded_and_keys_well_formed():
    assert make_subscribers(5) == make_subscribers(5)
    assert make_subscribers(5, seed=1) != make_subscribers(5, seed=2)
    assert len({s["k"] for s in make_subscribers(5)}) == 1  # one shared key pair, by design
    for s in make_subscribers(5):
        assert len(s["k"]) == 32 and len(s["opc"]) == 32
        int(s["k"], 16)


def test_document_carries_keys():
    s = make_subscribers(1)[0]
    d = to_open5gs_document(s)
    assert d["imsi"] == s["imsi"] and d["security"]["opc"] == s["opc"]


def test_ue_config_and_bad_key():
    import yaml

    s = make_subscribers(1)[0]
    good = yaml.safe_load(ue_config(s))
    bad = yaml.safe_load(ue_config(s, bad_key=True))
    assert good["supi"] == f"imsi-{s['imsi']}" and good["key"] == s["k"]
    assert bad["key"] != good["key"] and bad["op"] == good["op"] and len(bad["key"]) == 32
    assert good["gnbSearchList"] == [config.LAB_HOSTS["gnb"]]
