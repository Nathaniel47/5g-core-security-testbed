# 5G Core Security Testbed

A software 5G network in Docker (Open5GS core + UERANSIM simulated radio) with five scripted attacks that can only ever hit the lab, and anomaly detectors that watch the core's logs and counters.

**Live demo:** <https://5g-core-security-testbed.streamlit.app> (replays saved captures in the browser, no install; free hosting, so it may take a moment to wake). Hosting steps: [DEPLOY.md](DEPLOY.md). Run it locally with `python -m streamlit run dashboard/app.py`.

![The demo: pick an example and replay it window by window](docs/demo.gif)

![Grafana during a live bad-credential flood: registrations and failed authentications jump, the PCA score goes far above its alert level](docs/lab.gif)

_Both GIFs are silent screen recordings made by `tools/record_demo_gif.py` and `tools/record_lab_gif.py` (the second one runs the lab for 8 minutes with one A2 attack). A narrated video script is in [docs/demo_video_script.md](docs/demo_video_script.md)._

## What it found

Everything is synthetic: 200 fake subscribers (test network 999/70), scripted phones, scripted attacks. 12 separate capture runs (2 benign, 10 mixed with attacks) gave 1,964 labelled 10-second windows (dataset v1). Three detectors learn only what normal traffic looks like (IsolationForest, One-Class SVM, PCA reconstruction error) and are compared with two simple baselines (a fixed threshold on registration requests and a rolling z-score). Scores are on 5 held-out test runs (564 normal windows, 63 attack windows). The threshold for each attack is chosen without seeing that attack. Full table: [results/results_table.md](results/results_table.md); limits: [results/limitations.md](results/limitations.md).

| Mean over 5 attacks | PR-AUC (chance 0.02) | Recall, loud attacks | Recall, quiet attacks |
|---|---|---|---|
| One-Class SVM | 0.55 | 0.86 | 0.28 |
| PCA reconstruction | 0.53 | 0.87 | 0.49 |
| Rolling z-score | 0.46 | 0.88 | 0.23 |
| Fixed threshold | 0.40 | 0.54 | 0.23 |
| IsolationForest | 0.35 | 0.77 | 0.08 |

- Bad-credential (A2) and unknown-subscriber (A3) floods are found well: PCA reaches PR-AUC 0.76 and 0.95. A plain threshold on registration requests is not far behind (0.67 and 0.73) and fails completely on the PDU-session flood A5 (0.04).
- Quiet attacks are mostly missed by every detector. No detector wins everywhere.
- A 1% false-alarm rate on 10 s windows is still about 36 alarms per hour; measured values at the chosen thresholds were 1 to 20 per hour.
- Only 9 to 15 attack windows per attack are in the test set, so differences under about 0.15 PR-AUC are not a ranking. The ± in the table only covers 3 training seeds.

![PR-AUC per attack](results/chart_pr_auc.png)

## Architecture

```mermaid
flowchart LR
  subgraph LAB[Docker network 172.30.0.0/24, internal only]
    DB[(MongoDB<br/>200 synthetic subscribers)] --> CORE[Open5GS core<br/>AMF SMF UPF NRF AUSF UDM ...]
    GNB[UERANSIM gNB] <-->|NGAP / GTP-U| CORE
    TRAF[Traffic generator<br/>benign UEs] --> GNB
    ATK[Attacker container<br/>A1..A5 scripts] --> GNB
    GUARD{{guard.py<br/>lab-only check}} -.-> ATK
    GUARD -.-> TRAF
    CORE -->|metrics| PROM[Prometheus]
    CORE -->|logs| PARSE[Log parser]
  end
  PROM --> FEAT[Windowing + features<br/>10 s windows + labels]
  PARSE --> FEAT
  FEAT --> DATA[(data/ parquet)]
  DATA --> MODELS[Detectors + baselines<br/>trained on normal only]
  MODELS --> EVAL[Evaluation<br/>results/]
  MODELS --> EXP[Score exporter] --> GRAF[Grafana, local]
  PROM --> GRAF
  EVAL --> ST[Streamlit demo<br/>saved files]
```

Attacks: A1 registration storm, A2 bad-credential flood, A3 unknown-subscriber flood, A4 register/deregister churn, A5 PDU-session flood, each at a high and a low intensity, capped in code. Write-up: [docs/writeup.md](docs/writeup.md). Plain-English notes for each step: [LEARNING.md](LEARNING.md); every non-trivial choice: [DECISIONS.md](DECISIONS.md).

## Safety

Every attack and traffic command goes through [testbed5g/guard.py](testbed5g/guard.py), which refuses any target outside 172.30.0.0/24 and refuses to run unless Docker reports that network as `internal`. Rates and counts are capped. Nothing is aimed at a real network, SIM or radio. Only Prometheus (and Grafana when you start it) is published, on 127.0.0.1.

## Reproduce

The saved dataset and scores rebuild every table and chart without Docker:

```powershell
python -m pip install -r requirements-dev.txt
python -m testbed5g.models.train      # fits the detectors, writes results/scores.parquet
python -m testbed5g.eval.evaluate     # metrics
python -m testbed5g.eval.report       # charts and results_table.md
pytest; ruff check .
```

New captures are not bit-identical (real software timing), which is why windows and labels are saved and versioned.

## Future work

More and longer capture runs with each attack at several rates (to find the detection limit); alert aggregation across windows to cut false alarms; per-attack features such as auth failures per registration; more varied normal behaviour (flash crowds, different phone settings); run-level confidence intervals once there are enough runs.

## Run the lab

Needs Docker Desktop (WSL2) with about 8 GB for Docker. Everything stays on an internal Docker network (172.30.0.0/24, no internet); only Prometheus is published, on `127.0.0.1:9091`.

Windows (PowerShell):

```powershell
python -m pip install -r requirements-dev.txt
powershell -File lab/up.ps1       # seeds 200 synthetic subscribers, starts the core, gNB and Prometheus
powershell -File lab/down.ps1     # stop
powershell -File lab/reset.ps1    # remove everything and start fresh
powershell -File lab/health.ps1   # each container, gNB attachment, Prometheus scraping (exit 1 if not healthy)
powershell -File lab/ues.ps1 start 1 10   # start phones 1..10 (also: list, stop)
```

macOS / Linux: run `python -m testbed5g.lab up|down|reset`; the host kernel needs SCTP and `/dev/net/tun`.

Capture a labelled run (wait about 2 minutes after `up` so start-up chatter has passed):

```powershell
python -m testbed5g.collect.capture benign_01 120 --seed 1                  # 120 minutes of benign traffic
python -m testbed5g.collect.capture storm_01 10 --seed 2 --attack A1_registration_storm:high@300   # plus one registration storm
python -m testbed5g.collect.dataset                                         # join runs, time-blocked splits
python -m testbed5g.collect.report                                          # results/data_report.md
```

## Develop

```powershell
pytest
ruff check .
ruff format --check .
```

## Third-party software and licences

The lab pulls these images at run time and does not copy or modify their code into this repo.

| Component | Version (pinned by digest in `lab/docker-compose.yml`) | Licence |
|---|---|---|
| Open5GS | 2.7.7, image `gradiant/open5gs` | AGPL-3.0 (GitHub repository licence); image packaging labelled Apache-2.0 |
| UERANSIM | 3.2.7, image `gradiant/ueransim` | AGPL-3.0 as reported by GitHub for the repository on 2026-12-03; re-check before any redistribution |
| MongoDB | 5.0 (official image) | SSPL; used unmodified as a local container only |
| Prometheus | v2.55.1 | Apache-2.0 (upstream project; confirm before redistributing) |
| Grafana OSS 11.3.1 | AGPL-3.0 (grafana.com/licensing), used unmodified as a pulled image, local view only | pinned by digest in the compose file |

All subscriber data is synthetic (test PLMN 999/70, fake IMSIs, seeded random keys).

## Demo (saved results, no lab needed)

```powershell
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py
```

Deployment steps are in [DEPLOY.md](DEPLOY.md).

## Licence

Own code: MIT, see [LICENSE](LICENSE). Third-party software is pulled as images and not copied into this repo (see the table above); synthetic data and results are free to reuse with credit.
