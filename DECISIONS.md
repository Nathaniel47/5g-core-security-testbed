# DECISIONS.md

A log of choices made without asking, newest first. Each entry: **Decision**, **Options**,
**Reasoning**, **How to reverse**. No secrets or personal data here.

<!-- Template
## YYYY-MM-DD: short title
- **Decision:**
- **Options:** 1) ... 2) ... 3) ...
- **Reasoning:**
- **How to reverse:**
-->

## 2026-12-03: Step 2 spike result and the lab fixes it needed
- **Decision:** The spike passed: the core, gNB and one synthetic UE run on Docker Desktop (WSL2 kernel 6.6.87), SCTP works, the UE registers, gets a PDU session and pings through the tunnel; the lab network is `internal` and the UE cannot reach 8.8.8.8 or 1.1.1.1. Open5GS exposes Prometheus metrics on port 9090 of every NF (AMF has registration, auth request/fail and reject counters). Fixes kept in `lab/docker-compose.yml`: MongoDB **5.0** (Open5GS's `DB_URI` environment variable overrides the YAML, so it is set there); the UPF runs as root with its own `lab/scripts/start-upf.sh` (the image's entrypoint calls `sysctl -w`, which is read-only in a container; the sysctls are set in compose); the SMF gets an `extra_hosts` entry for `pcrf` so its freeDiameter config parses.
- **Options:** 1) Per-NF containers with the Gradiant images (chosen). 2) One container running every NF on loopback. 3) Build our own images from source.
- **Reasoning:** Per-NF containers give separate logs, IPs and metrics endpoints per function, which the features need. The Gradiant 2.7.7 image already uses PLMN 999/70 and metrics on 9090. Building from source costs time and RAM for no gain. MongoDB 6.0 was tried first and never confirmed as the problem (the real cause was the DB_URI variable); 5.0 is kept because it is known to work.
- **How to reverse:** Change image digests in the compose file; re-run `lab/spike.ps1`.

## 2026-12-03: Images pinned by digest
- **Decision:** `gradiant/open5gs` 2.7.7 and `gradiant/ueransim` 3.2.7 are pinned by digest in the compose file. Open5GS 2.8.0 and UERANSIM 3.3.0 exist but 2.7.7/3.2.7 are the versions the Gradiant docs describe and the ones I tested.
- **Options:** 1) Newest tags. 2) Tested tags by digest.
- **Reasoning:** Reproducibility over novelty.
- **How to reverse:** Update the digests and re-run the spike.

## 2026-12-03: Ruff, pytest and CI copied from CodeTrust, minus Docker and Node jobs
- **Decision:** Same ruff rules (line length 100), pre-commit (gitleaks, ruff, whitespace) and a single CI job running ruff and pytest. The `docker` pytest marker is excluded by default and never runs in CI.
- **Options:** 1) Run the lab in CI. 2) Unit tests only in CI.
- **Reasoning:** The lab needs SCTP, tun and several GB; CI runners are not the place for it. Parsers and models are tested on recorded samples.
- **How to reverse:** Add a CI job that calls `lab/spike.ps1` equivalent on a Linux runner.

## 2026-12-03: Public demo is Streamlit on saved results; Grafana stays local
- **Decision:** The live lab and Grafana run only on the user's machine. The public demo is a Streamlit app over precomputed result files, with the demo video showing the live lab.
- **Options:** 1) Host Grafana plus the lab (not possible on a free tier). 2) Static Grafana snapshots. 3) Streamlit over saved results, as CodeTrust did.
- **Reasoning:** Needs no sign-up, loads fast, free, and the lab cannot be hosted. Reuses a method already proven in this portfolio.
- **How to reverse:** Replace `dashboard/` with another front end over the same `results/` files.

## 2026-12-03: Unsupervised, benign-only detectors with scikit-learn
- **Decision:** IsolationForest, One-Class SVM and PCA reconstruction error trained on benign windows only, compared with a static threshold and a rolling z-score.
- **Options:** 1) Supervised classifiers on labelled attacks. 2) Deep autoencoder (PyTorch). 3) Unsupervised scikit-learn models.
- **Reasoning:** Supervised models would only learn our five scripted attacks and look better than they are. Deep models need more data and time and give little on about 20 features. Unsupervised keeps every attack unseen, matching how real operators work, and runs on a laptop.
- **How to reverse:** Add a model class under `testbed5g/models/`; the evaluation code takes any scorer.

## 2026-12-03: Lab subnet, PLMN and attack set
- **Decision:** Internal Docker network 172.30.0.0/24; test PLMN MCC 999 / MNC 70; 200 synthetic subscribers; five attacks (registration storm, bad-credential flood, unknown-subscriber flood, register/deregister churn, PDU-session flood) with rate caps.
- **Options:** 1) More attacks including protocol fuzzing. 2) Fewer, simpler attacks. 3) These five, all expressible with UERANSIM and shell scripts.
- **Reasoning:** The five stress different counters (registrations, auth failures, rejects, churn, sessions), so detectors can be compared per attack. Fuzzing for bugs is out of scope and riskier. 172.30.0.0/24 is a private range unlikely to clash with a home LAN; Step 2 re-checks that.
- **How to reverse:** Change `config.py` and `lab/docker-compose.yml`; the guard reads the subnet from config, so tests follow.

## 2026-12-03: Package prefix, env prefix, folder name
- **Decision:** Folder `5g-core-security-testbed`, Python package `testbed5g`, env vars `FIVEGTB_*`, branch `main`.
- **Options:** 1) `fiveg_testbed`. 2) `testbed5g`. 3) `core5g`.
- **Reasoning:** Python package names cannot start with a digit; `testbed5g` is short and clear. `FIVEGTB_` mirrors CodeTrust's `CODETRUST_` convention.
- **How to reverse:** Rename the package and update imports and `pyproject.toml`.

## 2026-12-03: Captured datasets are committed; results rebuild from them
- **Decision:** Commit small synthetic window/label files; do not promise bit-identical recaptures.
- **Options:** 1) Require recapture to reproduce. 2) Commit raw packet captures. 3) Commit windows and labels, seeds for everything seeded.
- **Reasoning:** Real software timing makes recaptures differ slightly. Windows and labels are small, contain only synthetic data and are all the evaluation needs.
- **How to reverse:** Move datasets to a release asset and fetch them in a script.

## 2026-12-03: No git remote or push yet
- **Decision:** `git init` only; no remote created and nothing pushed.
- **Options:** 1) Create a GitHub repo now. 2) Wait for the user.
- **Reasoning:** Publishing is outward-facing and needs the user's account; BUILD_STEPS says push only once a remote exists and is approved.
- **How to reverse:** `git remote add origin <url>` when ready.
