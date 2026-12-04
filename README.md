# 5G Core Security Testbed

A software 5G network in Docker (Open5GS core + UERANSIM simulated radio) with scripted attacks that only ever hit the lab, and anomaly detection on the core network's logs and metrics.

Status: Steps 1-7 done (lab, attacks, dataset, detectors, evaluation, Streamlit demo). See [PLAN.md](PLAN.md), [BUILD_STEPS.md](BUILD_STEPS.md), [DEPLOY.md](DEPLOY.md).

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

Deployment steps are in [DEPLOY.md](DEPLOY.md); the demo-video script is in `docs/demo_video_script.md`.
