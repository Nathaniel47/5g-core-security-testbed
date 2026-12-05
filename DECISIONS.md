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

## 2026-12-04: Health check, restart policy and limits (Step 4)
- **Decision:** `testbed5g/health.py` checks every container (state, exit code, OOM, restart count), whether the gNB is attached (`sum(gnb)` in Prometheus) and whether Prometheus scrapes amf, smf, upf and pcf. `lab up` and every capture refuse to proceed unless healthy, and captures record health at the end in `meta.json`. Core functions, MongoDB, Prometheus and the gNB restart `on-failure:3`; the traffic container does not. Every container has `mem_limit` and `cpus`; core and RAN containers also have `pids_limit`; the traffic container runs with `init: true`. UE control is `testbed5g/ues.py` (phones 1..200, at most 100 at a time, spacing of at least 20 ms).
- **Options:** 1) Docker `healthcheck:` entries per container. 2) One Python check from outside (chosen). 3) No automatic restart so every crash is loud.
- **Reasoning:** The images have no curl and the useful signals (gNB attached, scrape targets up) are not visible to a per-container check. Restarts are bounded and their count is reported, so a crash is visible without ending a 2-hour capture; the earlier crash of the gNB showed that "no restart" cost a whole run. A 20 ms spacing floor follows the gNB crash seen at 12 ms.
- **How to reverse:** Set `restart: "no"` in the compose anchors; remove the `health.assert_healthy()` calls in `lab.up` and `capture`.

## 2026-12-04: gNB crash while priming; prime in small batches, restart on failure
- **Decision:** UERANSIM's gNB segfaulted (exit 139) while 100 phones registered at once during priming, so a storm capture recorded a dead lab. Priming now registers 25 phones per batch at 150 ms spacing and stops with an error if the gNB crashed. The gNB service gets `restart: on-failure:3`. A crash like this probably also ended `benign_01` early, not only the Docker hang.
- **Options:** 1) Ignore it. 2) Smaller batches plus restart policy (chosen). 3) Replace UERANSIM's gNB with another RAN simulator.
- **Reasoning:** The crash is a known weakness of the simulator under bursts, and the attack scenarios in Step 5 will also push it. Replacing it is out of proportion. Step 4 adds a health check so captures refuse to start (and abort) when the gNB is down.
- **How to reverse:** Change `PRIME_BATCH` in `lab.py`; set `restart: "no"` for gnb.

## 2026-12-04: Drop lab-down windows from the dataset
- **Decision:** `dataset.drop_lab_down` removes windows where no gNB is attached (`gnb_count` = 0). In `benign_01`, Docker Desktop stopped after about 116 minutes (the host likely slept or Docker crashed): 245 of 946 windows were an empty, dead lab, and 701 remain.
- **Options:** 1) Keep them as "quiet" benign windows. 2) Drop them (chosen). 3) Re-run the whole capture.
- **Reasoning:** A dead lab is not normal traffic; keeping it would teach a detector that "all zeros" is normal and distort the split. Re-running costs two more hours for 4 extra minutes of data.
- **How to reverse:** Remove the `drop_lab_down` call in `build_dataset`.

## 2026-12-04: All 200 subscribers share one seeded key pair
- **Decision:** One random K and OPc (from the fixed seed) for every synthetic subscriber; IMSIs differ. PLAN.md said "random keys" per subscriber; this refines it.
- **Options:** 1) A key pair per subscriber and one config file per phone. 2) One shared pair so `nr-ue -n N` can start N phones from one config. 3) Shared pair for benign traffic and per-phone keys for attacks only.
- **Reasoning:** Option 1 means hundreds of processes and config files for a storm, which a laptop handles badly. Keys are synthetic and protect nothing, and detection works on signalling counts, not key diversity. A bad-credential attack just uses a flipped key (`ue_bad_key.yaml`).
- **How to reverse:** Generate per-subscriber keys in `make_subscribers` and write one config per phone.

## 2026-12-04: Prometheus is dual-homed; Grafana will be too
- **Decision:** Prometheus joins the internal lab network (172.30.0.50) and a separate `fivegtb_view` bridge solely so Docker can publish port 9091 on 127.0.0.1. No other container joins `view`.
- **Options:** 1) Publish no port and query Prometheus with `docker exec`. 2) Dual-home Prometheus (chosen). 3) Run the collector inside the lab network.
- **Reasoning:** Docker will not publish ports of containers that sit only on an internal network. Prometheus only scrapes and has no reason to initiate connections outward; attack code never runs there and the guard still checks the lab network. Option 1 is clumsy; option 3 adds a container for no gain.
- **How to reverse:** Remove `view` and the `ports` entry; change `collect/prom.py` to use `docker exec`.

## 2026-12-04: Traffic container also hosts the minimal storm for now
- **Decision:** The Step 3 sanity storm (A1) runs in the `traffic` container through `lab/scripts/storm-ue.sh`. Step 5 adds a separate `attacker` container (172.30.0.41 is already reserved in config) and moves attacks there.
- **Options:** 1) Build the attacker container now. 2) Reuse the traffic container for one storm. 
- **Reasoning:** Step 3 only needs one attack to prove the pipeline can see something; the full attack set and its isolation belong to Step 5.
- **How to reverse:** n/a, it is replaced in Step 5.

## 2026-12-04: Benign phones are 1-100, attack phones 101-200
- **Decision:** The benign scheduler only uses IMSIs 1 to 100; 101 to 200 are reserved for attacks, so attack traffic never collides with a benign phone's state.
- **Options:** 1) One shared pool. 2) Split pools (chosen).
- **Reasoning:** A shared pool would make a benign phone's registration fail while an attack holds its identity, mixing labels.
- **How to reverse:** Change `BENIGN_POOL` in `traffic/benign.py`.

## 2026-12-04: Prime every phone once before any capture
- **Decision:** `lab up` registers all 200 phones once (`lab.prime()`) so the database's sequence numbers are in sync. Captures start after that.
- **Options:** 1) Ignore it. 2) Reset the database before every capture. 3) Prime after start (chosen).
- **Reasoning:** The first registration of each phone logs an authentication failure with cause 21 (a resync) and later ones do not. A first smoke run showed 70% of registrations with a resync, the next 0%. Without priming, benign data would depend on how many phones had been used before, and a detector would learn that, not security.
- **How to reverse:** Remove the `prime()` call in `lab.up()`; then reset the lab before each capture.

## 2026-12-04: First benign capture is 120 minutes, seed 1
- **Decision:** `benign_01`: 120 minutes of seeded benign traffic (quiet/normal/busy phases) for the first dataset; more runs come in Step 5.
- **Options:** 1) 60 minutes. 2) 120 minutes. 3) Overnight 8 hours.
- **Reasoning:** 120 minutes gives 720 windows, enough for a first data report and sanity check without tying up the laptop; Step 5 adds separate runs, which matter more than one very long run (separate runs are what the evaluation splits on).
- **How to reverse:** Run another capture with a different length and seed.

## 2026-12-04: Window labelling and split rules
- **Decision:** 10 s windows aligned to multiples of 10 s. A window is "attack" only if wholly inside an attack interval; windows within 10 s of either edge are "boundary" and unscored. Splits are time-blocked per run (60/20/20) with 6 windows embargoed at each block edge.
- **Options:** 1) Label by any overlap. 2) Label by majority overlap. 3) Wholly inside plus boundary exclusion (chosen).
- **Reasoning:** Overlap labels create partly-attack windows that make recall and detection delay unreadable; the embargo stops neighbouring windows leaking across the split.
- **How to reverse:** Change `BOUNDARY_SECONDS` in config and `EMBARGO_WINDOWS` in `collect/dataset.py`.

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

## 2026-12-04: Capture campaign design
- **Decision:** Two benign runs plus ten mixed runs (benign background with two attacks each, mixed intensities). Mixed runs go whole into val (mix_01–05) or test (mix_06–10); benign runs split 60/20/20 by time with a 6-window embargo.
- **Options:** 1) One long run per attack. 2) Many short mixed runs. 3) Random window split.
- **Reasoning:** Whole-run splits avoid leakage between neighbouring windows; mixed runs resemble real traffic and let every attack appear in both val and test.
- **How to reverse:** Edit `collect/campaign.py` and `DATASET_VERSION`, re-run the dataset build.

## 2026-12-04: Exporter binds loopback; Prometheus scrapes it via host.docker.internal
- **Decision:** The score exporter listens on 127.0.0.1:9100 and Prometheus reaches it through `host.docker.internal` (verified: target `scores` is up).
- **Options:** 1) Bind 0.0.0.0 (exposes scores to the LAN). 2) Run the exporter in a container. 3) Loopback only.
- **Reasoning:** Loopback works with Docker Desktop and exposes nothing; a container would add an image for a 60-line script.
- **How to reverse:** Change the bind address in `export/exporter.py`.

## 2026-12-04: Grafana is opt-in and has no default password
- **Decision:** Grafana sits behind compose profile `grafana`; `lab/grafana.ps1` refuses to start unless `FIVEGTB_GRAFANA_ADMIN_PASSWORD` is set by the user. The compose variable defaults to empty so the rest of the lab starts without it.
- **Options:** 1) Required variable in compose (broke every other `docker compose` command). 2) Hard-coded password. 3) Opt-in script with a check.
- **Reasoning:** No secret is ever stored in the repo, and the lab does not depend on Grafana.
- **How to reverse:** Remove the profile and script.

## 2026-12-04: Leave-one-attack-out threshold with a false-alarm budget
- **Decision:** For each tested attack, the threshold maximises F1 on validation data (benign + all other attacks) subject to at most 1% of validation benign windows alarming. A benign-only 1% point is reported next to it.
- **Options:** 1) Plain best-F1 (tried first: One-Class SVM and IsolationForest flagged over half of all windows, about 200 alarms/hour, because alarming on everything has decent F1 for a rare attack). 2) Benign-only FAR threshold (ignores attacks entirely). 3) F1 under a false-alarm budget.
- **Reasoning:** Keeps the leave-one-attack-out idea from PLAN.md while matching how an operator limits alarms.
- **How to reverse:** Change `FAR` or `best_f1_threshold` in `eval/evaluate.py`.

## 2026-12-04: Evaluation reports seed spread only, plus limitations
- **Decision:** ± is the standard deviation over 3 training seeds. Sampling uncertainty from the small number of attack windows is stated in `results/limitations.md`, not estimated.
- **Options:** 1) Bootstrap over windows (understates uncertainty because neighbouring windows are correlated). 2) Bootstrap over 5 test runs (too few). 3) State the limit.
- **Reasoning:** Any interval from this little data would look more precise than it is.
- **How to reverse:** Add run-level resampling when more runs exist.

## 2026-12-04: Demo host and design
- **Decision:** Streamlit app in `dashboard/`, deployed to Streamlit Community Cloud (fallback: Hugging Face Spaces with the included Dockerfile). It reads only the saved dataset, scores and results files. Alert levels are the benign-only 1% validation points from `results/models/thresholds.json`.
- **Options:** 1) Streamlit Community Cloud. 2) Hugging Face Spaces (Docker). 3) Render or Vercel (suited to web servers and static sites). 4) Host the lab (impossible on free tiers).
- **Reasoning:** Fewest steps from a GitHub repo, no secrets, no sign-up for visitors. Using the simple 1% alert level in the demo avoids pretending the per-attack thresholds from the evaluation are available live.
- **How to reverse:** Deploy the Dockerfile elsewhere; change `BENIGN_RUN`/`CONTEXT` in `dashboard/replay.py` to change examples.

## 2026-12-05: MIT licence for own code; project status "Built"
- **Decision:** Added an MIT `LICENSE` (same as the other portfolio projects) and set the portfolio spreadsheet Status for project 14 to "Built" (not "Deployed" or "Published on portfolio").
- **Options:** 1) No licence (default: all rights reserved, blocks reuse). 2) MIT. 3) AGPL to match Open5GS/UERANSIM (not needed: they are only pulled as images).
- **Reasoning:** Matches the user's other repos. The demo is not deployed and nothing is pushed or published yet, so "Built" is the true status; the user changes it after deploying.
- **How to reverse:** Delete `LICENSE` and edit the README licence line; change the xlsx cell.

## 2026-12-05: Published repo and demo; video and GIF left to the user
- **Decision:** On the user's instruction ("do all by yourself") I created the public GitHub repo `Nathaniel47/5g-core-security-testbed`, pushed `main`, and deployed the Streamlit app at 5g-core-security-testbed.streamlit.app using the user's already signed-in sessions. Status set to "Deployed". The demo video and README GIF are not made: they need the user's screen and a running lab.
- **Options:** 1) Leave publishing to the user. 2) Publish as asked. 
- **Reasoning:** Explicit request; repo checked first for secrets (none) and size (4 MB, synthetic data only).
- **How to reverse:** Delete the repo and the Streamlit app from their dashboards.

## 2026-12-05: Exporter bind address corrected; GIFs recorded by script
- **Decision:** The exporter code actually bound 0.0.0.0, contradicting the 2026-12-04 entry. It now binds 127.0.0.1 (override with `FIVEGTB_EXPORTER_BIND`); Prometheus still scrapes it through `host.docker.internal` (checked). README GIFs are recorded headlessly with Playwright on Edge by `tools/record_demo_gif.py` and `tools/record_lab_gif.py`; the lab recording uses a throwaway Grafana password that exists only in that process.
- **Options:** 1) Keep 0.0.0.0 (exposes scores on the LAN). 2) Loopback only. 3) Hand-record GIFs.
- **Reasoning:** Loopback works and matches the safety rules; scripted recordings are repeatable and capture nothing outside the browser page.
- **How to reverse:** Set `FIVEGTB_EXPORTER_BIND=0.0.0.0`.
