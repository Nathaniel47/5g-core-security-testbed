"""Turn Open5GS log lines into events and count them. Parsing needs no Docker."""

import re
from dataclasses import dataclass

import pandas as pd

ANSI = re.compile(r"\x1b\[[0-9;]*m")
# `docker logs -t` prefix: RFC3339 timestamp with nanoseconds, then the Open5GS line.
LINE = re.compile(r"^(?P<ts>\d{4}-\d\d-\d\dT[\d:.]+Z)\s+(?P<body>.*)$")
ID = re.compile(r"\[((?:imsi|suci)-[\w-]+)\]")

# (kind, service, regex). First match wins.
RULES: list[tuple[str, str, re.Pattern]] = [
    ("reg_reject", "amf", re.compile(r"Registration reject \[(?P<cause>\d+)\]")),
    ("reg_complete", "amf", re.compile(r"Registration complete")),
    ("auth_fail", "amf", re.compile(r"Authentication failure \[(?P<cause>\d+)\]")),
    ("unknown_sub", "amf", re.compile(r"Cannot find SUCI|Cannot find SUPI")),
    ("unknown_sub", "udr", re.compile(r"Cannot find SUPI|Cannot find IMSI")),
    ("new_ue", "amf", re.compile(r"Unknown UE by SUCI")),
    ("dereg", "amf", re.compile(r"Deregistration request")),
    ("pdu_create", "smf", re.compile(r"UE SUPI\[(?P<id>imsi-\d+)\] DNN")),
    ("pdu_release", "smf", re.compile(r"Removed Session: UE IMSI:\[(?P<id>imsi-\d+)\]")),
]
SEVERITY = re.compile(r"\] (WARNING|ERROR|FATAL):")


@dataclass(frozen=True)
class Event:
    ts: pd.Timestamp
    service: str
    kind: str
    ident: str | None
    cause: str | None


def parse_line(service: str, raw: str) -> list[Event]:
    """Zero, one or two events for one log line (a warning also counts as a severity event)."""
    m = LINE.match(ANSI.sub("", raw).strip())
    if not m:
        return []
    ts = pd.Timestamp(m["ts"])
    body = m["body"]
    out: list[Event] = []
    ident = None
    idm = ID.search(body)
    if idm:
        ident = idm.group(1)
    for kind, svc, rx in RULES:
        if svc != service:
            continue
        hit = rx.search(body)
        if hit:
            groups = hit.groupdict()
            out.append(Event(ts, service, kind, groups.get("id") or ident, groups.get("cause")))
            break
    sev = SEVERITY.search(body)
    if sev:
        out.append(Event(ts, service, sev.group(1).lower(), ident, None))
    return out


def parse_log(service: str, text: str) -> list[Event]:
    events: list[Event] = []
    for line in text.splitlines():
        events.extend(parse_line(service, line))
    return events


def events_frame(events: list[Event]) -> pd.DataFrame:
    return pd.DataFrame(
        [(e.ts, e.service, e.kind, e.ident, e.cause) for e in events],
        columns=["ts", "service", "kind", "ident", "cause"],
    )
