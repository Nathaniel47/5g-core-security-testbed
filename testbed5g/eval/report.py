"""Charts and the results table from the evaluation files. Usage: python -m testbed5g.eval.report"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from testbed5g.eval.evaluate import ATTACKS  # noqa: E402

RES = Path(__file__).resolve().parent.parent.parent / "results"
ORDER = ["static_threshold", "rolling_zscore", "isolation_forest", "one_class_svm",
         "pca_reconstruction"]  # fmt: skip
COLOUR = {"static_threshold": "#9a9a9a", "rolling_zscore": "#c9c9c9", "isolation_forest": "#e69f00",
          "one_class_svm": "#0072b2", "pca_reconstruction": "#009e73"}  # fmt: skip
SHORT = {a: a.split("_")[0] for a in ATTACKS}


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)


def chart_pr_auc(s: pd.DataFrame, share: float) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.2))
    w = 0.16
    for i, d in enumerate(ORDER):
        g = s[s.detector == d].set_index("attack").loc[ATTACKS]
        ax.bar(np.arange(5) + (i - 2) * w, g.pr_auc_mean, w, yerr=g.pr_auc_std, label=d,
               color=COLOUR[d], capsize=2)  # fmt: skip
    ax.axhline(share, color="k", ls=":", lw=1)
    ax.text(4.45, share + 0.015, f"chance {share:.2f}", ha="right", fontsize=8)
    ax.set_xticks(range(5), [SHORT[a] for a in ATTACKS])
    ax.set_ylabel("PR-AUC (test runs)")
    ax.set_ylim(0, 1.05)
    ax.set_title("Ranking quality per attack (mean ± std over 3 seeds)")
    ax.legend(fontsize=8, ncol=3, frameon=False, loc="upper left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(RES / "chart_pr_auc.png", dpi=150)
    plt.close(fig)


def chart_recall(s: pd.DataFrame) -> None:
    m = s.pivot(index="detector", columns="attack", values="recall_mean").loc[ORDER, ATTACKS]
    far = s.groupby("detector").false_alarms_per_h_mean.mean().loc[ORDER]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    im = ax.imshow(m.to_numpy(), vmin=0, vmax=1, cmap="Blues")
    ax.set_xticks(range(5), [SHORT[a] for a in ATTACKS])
    ax.set_yticks(range(5), [f"{d}\n({far[d]:.0f} false alarms/h)" for d in ORDER], fontsize=8)
    for i in range(5):
        for j in range(5):
            v = m.iloc[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                    color="white" if v > 0.6 else "black")  # fmt: skip
    ax.set_title("Recall at a threshold chosen without the tested attack")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(RES / "chart_recall.png", dpi=150)
    plt.close(fig)


def chart_delay(s: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.2))
    w = 0.16
    for i, d in enumerate(ORDER):
        g = s[s.detector == d].set_index("attack").loc[ATTACKS]
        ax.bar(np.arange(5) + (i - 2) * w, g.delay_s_mean.fillna(0), w, label=d, color=COLOUR[d])
        for j, miss in enumerate(g.intervals - g.detected):
            if miss > 0.01:
                ax.plot(j + (i - 2) * w, 1.5, "rx", ms=6)
    ax.set_xticks(range(5), [SHORT[a] for a in ATTACKS])
    ax.set_ylabel("seconds to first alarm (detected intervals)")
    ax.set_title("Detection delay (0 = first window; red x = some intervals never alarmed)")
    ax.legend(fontsize=8, ncol=3, frameon=False)
    _style(ax)
    fig.tight_layout()
    fig.savefig(RES / "chart_delay.png", dpi=150)
    plt.close(fig)


def table_md(s: pd.DataFrame) -> str:
    lines = ["| Detector | Attack | PR-AUC | Recall | Recall @1% FAR | False alarms/h | "
             "Delay (s) | Intervals found |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for d in ORDER:
        for a in ATTACKS:
            r = s[(s.detector == d) & (s.attack == a)].iloc[0]
            delay = "-" if np.isnan(r.delay_s_mean) else f"{r.delay_s_mean:.0f}"
            lines.append(
                f"| {d} | {SHORT[a]} | {r.pr_auc_mean:.2f} ± {r.pr_auc_std:.2f} | "
                f"{r.recall_mean:.2f} | {r.recall_far1_mean:.2f} | "
                f"{r.false_alarms_per_h_mean:.1f} | {delay} | {r.detected:.1f}/{r.intervals:.0f} |"
            )
    return "\n".join(lines)


def main() -> None:
    s = pd.read_csv(RES / "eval_summary.csv")
    share = float(s.attack_share.mean())
    chart_pr_auc(s, share)
    chart_recall(s)
    chart_delay(s)
    (RES / "results_table.md").write_text(table_md(s) + "\n", encoding="utf-8")
    print("wrote charts and results_table.md; chance PR-AUC", round(share, 3))


if __name__ == "__main__":
    main()
