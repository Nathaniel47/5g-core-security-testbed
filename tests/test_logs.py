from pathlib import Path

from testbed5g.collect.logs import events_frame, parse_line, parse_log

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "samples"


def test_parse_registration_events_from_recorded_logs():
    ev = parse_log("amf", (SAMPLES / "amf.log").read_text(encoding="utf-8"))
    kinds = [e.kind for e in ev]
    assert kinds.count("reg_complete") == 3
    assert kinds.count("dereg") == 3
    assert kinds.count("auth_fail") == 3
    assert {e.cause for e in ev if e.kind == "auth_fail"} == {"21"}  # SQN resync, benign


def test_parse_smf_sessions():
    ev = parse_log("smf", (SAMPLES / "smf.log").read_text(encoding="utf-8"))
    assert [e.kind for e in ev].count("pdu_create") == 3
    assert [e.kind for e in ev].count("pdu_release") == 3
    assert all(e.ident and e.ident.startswith("imsi-") for e in ev if e.kind == "pdu_create")


def test_reject_with_cause_and_unknown_subscriber():
    line = (
        "2026-12-04T05:44:13.098595722Z 12/04 05:44:13.098: [gmm] WARNING: "
        "[suci-0-999-70-0000-0-0-0000000099] Registration reject [7] (../src/amf/nas-path.c:213)"
    )
    ev = parse_line("amf", line)
    assert [(e.kind, e.cause) for e in ev] == [("reg_reject", "7"), ("warning", None)]
    udr = (
        "2026-12-04T05:44:13.1Z 12/04 05:44:13.098: [udr] WARNING: "
        "[imsi-999700000000001] Cannot find SUPI in DB (../src/udr/nudr-handler.c:68)"
    )
    assert parse_line("udr", udr)[0].kind == "unknown_sub"


def test_ansi_codes_and_junk_are_ignored():
    assert parse_line("amf", "not a log line") == []
    colored = "2026-12-04T05:44:13.1Z \x1b[32m12/04 05:44:13.437\x1b[0m: Registration complete"
    assert parse_line("amf", colored)[0].kind == "reg_complete"


def test_events_frame_columns():
    df = events_frame(parse_log("amf", (SAMPLES / "amf.log").read_text(encoding="utf-8")))
    assert list(df.columns) == ["ts", "service", "kind", "ident", "cause"]
    assert df.ts.is_monotonic_increasing
