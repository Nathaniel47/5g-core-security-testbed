from pathlib import Path

from testbed5g.health import EXPECTED, evaluate, parse_inspect, parse_scalar, parse_up

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "samples"


def _ok():
    return (
        parse_inspect((SAMPLES / "inspect_ok.txt").read_text()),
        parse_scalar((SAMPLES / "prom_gnb.json").read_text()),
        parse_up((SAMPLES / "prom_up.json").read_text()),
    )


def test_recorded_healthy_lab_is_healthy():
    containers, gnb, up = _ok()
    assert set(EXPECTED) <= set(containers)
    healthy, lines = evaluate(containers, gnb, up)
    assert healthy, lines


def test_crashed_gnb_is_reported():
    containers, gnb, up = _ok()
    containers["gnb"].state, containers["gnb"].exit_code = "exited", 139
    healthy, lines = evaluate(containers, None, up)
    assert not healthy
    assert any("gnb: exited (exit code 139" in x for x in lines)
    assert any("gNB is not attached" in x for x in lines)


def test_missing_container_and_failed_scrape():
    containers, gnb, up = _ok()
    del containers["upf"]
    up["amf"] = False
    healthy, lines = evaluate(containers, gnb, up)
    assert not healthy
    assert "FAIL upf: container missing" in lines
    assert "FAIL prometheus is not scraping amf" in lines


def test_restarts_are_shown_but_not_a_failure():
    containers, gnb, up = _ok()
    containers["smf"].restarts = 2
    healthy, lines = evaluate(containers, gnb, up)
    assert healthy
    assert "ok   smf (restarted 2x)" in lines


def test_parse_inspect_ignores_other_containers_and_blank_lines():
    text = "mosquito_dashboard_be-api-1|running|0|false|0\n\nfivegtb-nrf-1|running|1|false|0\n"
    assert list(parse_inspect(text)) == ["nrf"]
    assert parse_inspect(text)["nrf"].restarts == 1


def test_parse_scalar_empty_result_is_none():
    assert parse_scalar('{"status":"success","data":{"resultType":"vector","result":[]}}') is None
