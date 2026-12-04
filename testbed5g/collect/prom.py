"""Pull metric series out of the lab's Prometheus (loopback only) into one table."""

import pandas as pd
import requests

from testbed5g import config

# name -> (PromQL, kind). Counters become per-window increases; gauges become window means.
FEATURES: dict[str, tuple[str, str]] = {
    "reg_req": ("sum(fivegs_amffunction_rm_reginitreq)", "counter"),
    "reg_succ": ("sum(fivegs_amffunction_rm_reginitsucc)", "counter"),
    "reg_fail": ("sum(fivegs_amffunction_rm_reginitfail)", "counter"),
    "reg_periodic": ("sum(fivegs_amffunction_rm_regperiodreq)", "counter"),
    "reg_mobility": ("sum(fivegs_amffunction_rm_regmobreq)", "counter"),
    "auth_req": ("sum(fivegs_amffunction_amf_authreq)", "counter"),
    "auth_fail_resync": ('sum(fivegs_amffunction_amf_authfail{cause="21"})', "counter"),
    "auth_fail_mac": ('sum(fivegs_amffunction_amf_authfail{cause="20"})', "counter"),
    "auth_fail_other": ('sum(fivegs_amffunction_amf_authfail{cause!~"20|21"})', "counter"),
    "auth_reject": ("sum(fivegs_amffunction_amf_authreject)", "counter"),
    "conf_update": ("sum(fivegs_amffunction_mm_confupdate)", "counter"),
    "pdu_req": ("sum(fivegs_smffunction_sm_pdusessioncreationreq)", "counter"),
    "pdu_succ": ("sum(fivegs_smffunction_sm_pdusessioncreationsucc)", "counter"),
    "n4_est_req": ("sum(fivegs_smffunction_sm_n4sessionestabreq)", "counter"),
    "gtp_in_pkts": ("sum(fivegs_ep_n3_gtp_indatapktn3upf)", "counter"),
    "gtp_out_pkts": ("sum(fivegs_ep_n3_gtp_outdatapktn3upf)", "counter"),
    "ran_ue": ("sum(ran_ue)", "gauge"),
    "amf_sessions": ("sum(amf_session)", "gauge"),
    "gnb_count": ("sum(gnb)", "gauge"),
    "smf_sessions": ("sum(fivegs_smffunction_sm_sessionnbr)", "gauge"),
    "upf_sessions": ("sum(fivegs_upffunction_upf_sessionnbr)", "gauge"),
    "registered_subs": ("sum(fivegs_amffunction_rm_registeredsubnbr)", "gauge"),
}


def query_range(expr: str, start: float, end: float, step: int = 5) -> pd.Series:
    r = requests.get(
        f"{config.PROMETHEUS_URL}/api/v1/query_range",
        params={"query": expr, "start": start, "end": end, "step": step},
        timeout=30,
    )
    r.raise_for_status()
    result = r.json()["data"]["result"]
    if not result:
        return pd.Series(dtype=float)
    values = result[0]["values"]
    return pd.Series(
        [float(v) for _, v in values],
        index=pd.to_datetime([t for t, _ in values], unit="s", utc=True),
    )


def fetch_metrics(start: float, end: float, step: int = 5) -> pd.DataFrame:
    """One column per feature, sampled every `step` seconds; missing series become NaN."""
    cols = {name: query_range(expr, start, end, step) for name, (expr, _) in FEATURES.items()}
    return pd.DataFrame(cols).sort_index()
