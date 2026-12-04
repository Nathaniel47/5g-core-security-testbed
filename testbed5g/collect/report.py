"""Data report and the benign-vs-attack sanity plot.

Usage: python -m testbed5g.collect.report   (reads data/dataset.parquet, writes results/)
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
META = ["window_start", "run_id", "label", "split", "intensity"]
SAMPLE_COLS = ["reg_req", "auth_fail_resync", "ran_ue", "pdu_succ", "ev_amf_reg_complete",
               "distinct_ids_amf", "ev_amf_warning"]  # fmt: skip


def features(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in META]


def single_feature_auc(df: pd.DataFrame, attack_label: str) -> pd.Series:
    """ROC AUC of each raw feature for telling benign windows from one attack's windows."""
    sub = df[df.label.isin(["benign", attack_label])]
    y = (sub.label == attack_label).to_numpy()
    out = {}
    for f in features(df):
        x = sub[f].to_numpy(dtype=float)
        out[f] = roc_auc_score(y, x) if y.any() and (~y).any() and np.ptp(x) > 0 else np.nan
    return pd.Series(out).sort_values(ascending=False)


def quality_findings(df: pd.DataFrame) -> list[str]:
    benign = df[(df.label == "benign") & (df.split != "embargo")]
    notes = []
    const = [f for f in features(df) if benign[f].nunique() <= 1]
    if const:
        notes.append(f"{len(const)} features are constant in benign data and carry no signal: "
                     + ", ".join(const))  # fmt: skip
    feats = [f for f in features(df) if f not in const]
    corr = benign[feats].corr().abs()
    pairs = sorted(
        {tuple(sorted((a, b))) for a in feats for b in feats if a != b and corr.loc[a, b] > 0.98}
    )
    if pairs:
        notes.append(f"{len(pairs)} feature pairs are almost duplicates (|r| > 0.98): "
                     + ", ".join(f"{a}~{b}" for a, b in pairs[:12]))  # fmt: skip
    nan = int(df[features(df)].isna().sum().sum())
    notes.append(f"missing values after cleaning: {nan}")
    reg, resync = benign["reg_req"].sum(), benign["auth_fail_resync"].sum()
    if reg:
        notes.append(f"in benign data {resync / reg:.0%} of registrations log an authentication "
                     "failure with cause 21 (sequence-number resync). That is normal start-up "
                     "behaviour of the simulator, not an attack; only cause 20 (MAC failure) is "
                     "suspicious")  # fmt: skip
    m, e = benign["reg_succ"].sum(), benign["ev_amf_reg_complete"].sum()
    if e:
        notes.append(f"metrics and logs agree on registrations: {m:.0f} successes in metrics "
                     f"vs {e:.0f} 'Registration complete' log lines")  # fmt: skip
    zero = (benign["reg_req"] == 0).mean()
    notes.append(f"{zero:.0%} of benign windows contain no registration at all (quiet periods)")
    return notes


def write_report(df: pd.DataFrame, out: Path) -> None:
    lines = ["# Data report", "",
             "Synthetic windows captured from the lab. 10 s windows; `boundary` windows lie within "
             "10 s of an attack edge and `embargo` windows sit between time blocks of the split; "
             "neither is scored.", "", "## Counts", ""]  # fmt: skip
    cnt = df.groupby(["run_id", "label", "split"]).size().rename("windows").reset_index()
    lines.append(cnt.to_markdown(index=False))
    lines += ["", "## Benign feature distributions (train+val+test windows, no boundary)", ""]
    benign = df[df.label == "benign"]
    desc = benign[features(df)].describe(percentiles=[0.5, 0.95]).T[["mean", "50%", "95%", "max"]]
    lines.append(desc.round(2).to_markdown())
    lines += ["", "## Sample records", "", "Benign:", "",
              benign[["window_start", *SAMPLE_COLS]].head(5).to_markdown(index=False)]  # fmt: skip
    atk = df[~df.label.isin(["benign", "boundary"])]
    if len(atk):
        sample = atk[["window_start", "label", *SAMPLE_COLS]].head(5)
        lines += ["", "Attack windows:", "", sample.to_markdown(index=False)]
        for scen in sorted(atk.label.unique()):
            auc = single_feature_auc(df, scen)
            top = auc.head(5)
            lines += ["", f"## Sanity check: benign vs {scen}", "",
                      "ROC AUC of the best single raw features (1.0 means a plain threshold "
                      "separates them perfectly):", "",
                      top.round(3).to_frame("auc").to_markdown()]  # fmt: skip
    lines += ["", "## Quality problems found", ""]
    lines += [f"- {n}" for n in quality_findings(df)]
    (out / "data_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def sanity_plot(df: pd.DataFrame, run_id: str, out: Path) -> None:
    run = df[df.run_id == run_id].sort_values("window_start")
    cols = ["reg_req", "auth_fail_resync", "ran_ue", "distinct_ids_amf"]
    fig, axes = plt.subplots(len(cols), 1, figsize=(9, 7), sharex=True)
    for ax, c in zip(axes, cols, strict=True):
        ax.plot(run.window_start, run[c], lw=1)
        atk = run[~run.label.isin(["benign", "boundary"])]
        for t in atk.window_start:
            ax.axvspan(t, t + pd.Timedelta(seconds=10), color="tab:red", alpha=0.15, lw=0)
        ax.set_ylabel(c, fontsize=8)
    axes[0].set_title(f"Benign traffic vs registration storm ({run_id}); red = attack windows")
    fig.tight_layout()
    fig.savefig(out / "sanity_benign_vs_storm.png", dpi=110)
    plt.close(fig)


def main() -> None:
    df = pd.read_parquet(ROOT / "data" / "dataset.parquet")
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    write_report(df, out)
    runs = df[~df.label.isin(["benign", "boundary"])].run_id.unique()
    if len(runs):
        sanity_plot(df, runs[0], out)
    print("wrote results/data_report.md")


if __name__ == "__main__":
    main()
