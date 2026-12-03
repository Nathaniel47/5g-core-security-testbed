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
