"""Streamlit demo over the saved results. Run: streamlit run dashboard/app.py
It replays stretches of held-out test captures from the lab. It cannot attack anything."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.ticker import ScalarFormatter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dashboard import replay  # noqa: E402

ROOT = replay.ROOT
st.set_page_config(page_title="5G Core Security Testbed", layout="wide")


@st.cache_data
def get_data():
    return replay.load()


d = get_data()
st.title("5G Core Security Testbed: anomaly detection demo")
st.caption(
    "A software 5G core (Open5GS + UERANSIM) ran in Docker with scripted, lab-only attacks. "
    "This page replays saved captures of held-out test runs; the lab itself is not hosted. "
    "All data is synthetic."
)
tab_replay, tab_results, tab_about = st.tabs(["Replay an example", "Results", "About"])

with tab_replay:
    st.write("Pick an example (one click). Each shows 10-second windows and each detector's score.")
    labels = {"benign": "Normal traffic", **replay.ATTACKS}
    if "example" not in st.session_state:
        st.session_state.example = "A2_bad_credential_flood"
    cols = st.columns(len(labels))
    for col, (key, name) in zip(cols, labels.items(), strict=True):
        active = key == st.session_state.example
        if col.button(name, width="stretch", type="primary" if active else "secondary"):
            st.session_state.example = key
            st.rerun()
    ex = st.session_state.example
    stretch = replay.pick_stretch(d["scores"], d["data"], ex)
    flags = replay.alarms(stretch, d["thresholds"])
    n = len(stretch)
    pos = st.slider("Replay position (window)", 1, n, n, help="Drag to replay window by window.")
    shown = stretch.iloc[:pos]
    t = (shown.window_start - stretch.window_start.iloc[0]).dt.total_seconds()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, height_ratios=[2, 1])
    for det in replay.DETECTORS:
        ax1.plot(t, shown[det] / d["thresholds"][det], label=det, lw=1.4)
    ax1.axhline(1, color="k", ls="--", lw=1)
    ax1.set_ylabel("score ÷ alert level\n(above 1 = alarm)")
    ax1.set_yscale("symlog", linthresh=2)
    ax1.yaxis.set_major_formatter(ScalarFormatter())
    ax1.legend(fontsize=7, ncol=3, frameon=False, loc="upper left")
    for c in ["reg_req", "auth_req", "pdu_req"]:
        ax2.plot(t, shown[c], label=c, lw=1.2)
    ax2.set_ylabel("requests per 10 s")
    ax2.set_xlabel("seconds into the stretch")
    ax2.legend(fontsize=7, ncol=3, frameon=False, loc="upper left")
    att = shown.attack.to_numpy()
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
        if att.any():
            ax.fill_between(
                t, 0, 1, where=att, transform=ax.get_xaxis_transform(), color="red", alpha=0.12
            )
    st.pyplot(fig)
    plt.close(fig)

    rows = []
    for det in replay.DETECTORS:
        n_alarm = int(flags[det].iloc[:pos].sum())
        row = {"detector": det, "alarmed windows so far": n_alarm}
        if ex != "benign":
            delay = replay.first_alarm_delay(stretch, flags, det)
            row["detected this attack?"] = "no" if delay is None else f"yes, after {delay:.0f} s"
        rows.append(row)
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption(
        "Red band = the scripted attack. Alert level = the score that 1% of normal validation "
        "windows exceed. A miss on one example is normal: see Results for the honest averages."
        if ex != "benign"
        else "Normal traffic: every alarm here is a false alarm."
    )

with tab_results:
    st.subheader("Held-out test runs, mean over 3 seeds")
    st.markdown((ROOT / "results" / "results_table.md").read_text(encoding="utf-8"))
    for name in ("chart_pr_auc.png", "chart_recall.png", "chart_delay.png"):
        st.image(str(ROOT / "results" / name))
    with st.expander("Limitations (read before quoting any number)"):
        st.markdown((ROOT / "results" / "limitations.md").read_text(encoding="utf-8"))

with tab_about:
    st.markdown(
        "- **What ran:** Open5GS 2.7.7 core, UERANSIM 3.2.7 simulated phones and radio, "
        "Prometheus, all in Docker on an internal network.\n"
        "- **Attacks (lab only, capped):** registration storm, bad-credential flood, "
        "unknown-subscriber flood, register/deregister churn, PDU-session flood.\n"
        "- **Detectors:** IsolationForest, One-Class SVM and PCA reconstruction error trained on "
        "normal traffic only, against a fixed threshold and a rolling z-score.\n"
        "- **Not claimed:** results are for this synthetic lab, not for a real operator "
        "network."
    )
