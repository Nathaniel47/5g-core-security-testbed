# LEARNING.md

Plain-English notes on what was built and why it matters.

## Step 1: Kickoff & plan

- **What this project is.** A pretend mobile network (a "5G core", the brain behind the phone masts) that runs in Docker on your laptop. Simulated phones and a simulated mast talk to it. We then attack it, but only inside that sealed Docker network, and teach a few simple machine-learning models to notice that something is wrong just by watching the core's own logs and counters.
- **Why attack your own lab.** To train and test a detector you need examples of attacks with known start and end times. Doing it in a lab gives exact labels and harms nobody. That is also why a hard check in code (`guard.py`) refuses any target outside the lab's address range: a mistake in a script must not be able to reach a real network.
- **What "signalling" means.** Phones do not only carry data; they constantly exchange small control messages with the core (register, log in, set up a data session, leave). A "signalling storm" floods the core with those messages until real users are crowded out. No data volume is needed, which is why it is cheap for an attacker.
- **Why train on normal traffic only.** Real operators rarely have labelled attack data. So the detectors learn what normal looks like and flag windows that look unlike it. Attack labels are used only to *measure* them, never to train them.
- **Why baselines.** A fancy model that does no better than "alert if registrations per 10 seconds exceed N" is not worth having. We compare against two simple rules first.
- **Honest limits to remember.** Simulated phones and simulated attacks are not a real operator. Results say how well these detectors work on this testbed, not on a real network.
- **Concepts to read later** (details added in the steps that use them):
  - 5G core and its network functions (AMF, SMF, UPF...). Reading: the Open5GS quickstart.
  - Registration, authentication, PDU sessions. Reading: a 5G NAS call-flow explainer.
  - Unsupervised anomaly detection. Reading: scikit-learn "Novelty and outlier detection".
  - Evaluating on time series without leaking the future. Reading: a short article on blocked time splits.
  - Isolated Docker networks. Reading: Docker docs on internal networks.

## Step 2: Repo setup and feasibility spike

- **The spike.** Before building anything, we checked the risky assumption: can a laptop run a whole 5G network in Docker? Yes. About 14 small containers start: a database of subscribers, the core's "network functions", a simulated radio mast (gNB) and one simulated phone (UE). The phone registers, receives an IP address (10.45.0.2) and pings the core through a 5G tunnel.
- **What each part does.** The AMF is the front door that accepts phones and checks who they are (with help from AUSF, UDM and the database through UDR). The SMF and UPF set up the data session and carry the traffic. The NRF and SCP let the functions find and talk to each other. The mast and the phone are UERANSIM.
- **Why the network is sealed.** The Docker network is marked `internal`, so containers cannot reach the internet, and we confirmed a ping to 8.8.8.8 fails. This is the base the later "refuse any target outside the lab" check stands on.
- **Why it matters for detection.** The AMF already counts things we need: registration requests, authentication failures, rejects, sessions. Attacks should move those counters, and the detectors will watch them. Reading: the Open5GS metrics tutorial.
- **Fixes worth understanding.** Containers are not full machines: some system settings are read-only inside them (the UPF's start-up script wanted to change one, so we set it in the compose file instead). One environment variable (`DB_URI`) quietly overrides a config file value, which cost an hour; lesson: when a setting "does not stick", look for an environment override.
- **Repo skeleton.** `testbed5g/` holds the Python code (only `config.py` and the subscriber generator so far), `lab/` the Docker setup, `tests/` the checks. Subscribers are generated from a fixed seed, so every run has the same 200 fake people.

How to check: `pytest` and `ruff check .` pass; `powershell -File lab/spike.ps1` ends with a 0% packet-loss ping and `internal network: true`; `powershell -File lab/spike.ps1 -Down` cleans up.

## Step 3: Data pipeline and the full lab

- **The lab is now one command.** `lab/up.ps1` creates 200 fake subscribers, starts the core, the radio mast and Prometheus (a program that reads the core's counters every 5 seconds), checks the network is sealed, and waits until the mast has attached. `down.ps1` stops it and `reset.ps1` wipes it.
- **The guard.** Before any traffic or attack runs, `guard.py` asks: is every address I will touch inside 172.30.0.0/24 (or the phones' address pool behind the lab's UPF)? Hostnames are looked up in a fixed table, never in DNS, so a surprising DNS answer cannot widen the scope. It also refuses the Docker gateway (that is your PC), any address range that contains the gateway, and IPv6. It also refuses to start if Docker says the lab network is not `internal`. About 45 allowed and refused examples are tested. Reading: Docker docs on internal networks.
- **Where the data comes from.** Two sources, joined per 10-second window: (1) metric counters from Prometheus (registration requests, authentication failures, sessions, connected phones) and (2) events counted from the core's log lines (registrations completed, rejects, unknown subscribers, warnings). Counters only grow, so we use the *increase* in each window; gauges (how many phones are connected now) use the window average.
- **Labels.** The scheduler writes down exactly when each attack starts and ends. A window is "attack" only if it lies wholly inside that interval; windows within 10 s of an edge are "boundary" and are not scored, because a window that is half attack is neither right nor wrong to flag.
- **Normal traffic.** A seeded schedule of phones that arrive at random, stay online 12 to 180 seconds, ping, and switch off, with quiet, normal and busy periods. The phones used for attacks (101 to 200) never overlap the everyday ones (1 to 100).
- **Splitting time-series data.** Windows are never shuffled. Each run is cut in time order into train, validation and test blocks, with six windows thrown away at each cut (an "embargo"), because neighbouring windows look alike and would leak. Reading: a short article on blocked time-series splits.
- **Things the data taught us (quality problems).**
  - *Resync failures are normal.* The first time a phone registers, the core logs an authentication failure with cause 21 (sequence-number resync) and then succeeds. Only cause 20 (wrong key) is suspicious. We register every phone once before capturing so this effect does not depend on how much the lab has been used.
  - *Start-up noise.* The core logs retry warnings for the first minutes; wait before capturing.
  - *Killed phones leave ghosts.* A simulated phone that is killed instead of switched off leaves one stale context in the AMF (`ran_ue` stays at 1). We switch phones off properly and note the small offset.
  - *Several features are constant or duplicates.* Some counters never move in normal traffic (for example reject counts) and some are near copies of each other. The models in Step 5 need to drop or merge them.
  - *The first storm is too easy.* One registration storm of 60 phones is separated from normal traffic by any session-count feature alone (AUC 1.0). That is a warning from the plan: before judging the detectors, Step 5 makes attacks subtler (lower rates, mixed into normal traffic), so a plain threshold does not already win.
- **The simulated radio mast can crash.** The gNB segfaulted when 100 phones registered at once, so one storm capture recorded a dead lab (every counter zero) and the 2-hour benign run lost its last 41 minutes the same way. Lessons: always check the system under test is alive before and during a capture (Step 4 adds a health check), register phones in small batches, and let Docker restart the gNB on failure. Dropping windows with no gNB attached keeps "the lab was dead" from looking like "quiet traffic".
- **Final numbers.** `benign_01`: 701 usable 10-second windows (about 117 minutes, 852 scheduled phones; 414 train, 134 validation, 141 test). `storm_01`: 59 windows with one 40-second storm of 60 phones (3 windows labelled attack, 4 boundary). Metrics and logs agree on registrations (804 versus 801). The storm shows up as 42 registration requests in one window against a benign median of 0 and a maximum of 7, and session-count features separate it perfectly (AUC 1.0), as warned above.
- **Not bit-for-bit repeatable.** The seeds fix the schedules and models, but real software timing varies, so a new capture differs slightly. That is why the captured windows and labels are saved in `data/` and everything downstream is rebuilt from them.

How to run and check: `powershell -File lab/up.ps1`, wait two minutes, `python -m testbed5g.collect.capture benign_01 120 --seed 1`, then `python -m testbed5g.collect.dataset` and `python -m testbed5g.collect.report`. `pytest` and `ruff check .` pass without Docker.

## Step 4: Hardened lab

- **One command, checked.** `lab/up.ps1` now ends with a health check. `lab/health.ps1` can be run any time: it lists each of the 14 containers (running or not, why it stopped, how often it restarted), whether the radio mast (gNB) is attached to the AMF, and whether Prometheus is reading the core's counters. Exit code 1 means something is wrong.
- **Why the gNB check matters most.** In Step 3 a crashed gNB made a capture look like "perfectly quiet traffic". A detector trained on that would learn that a dead network is normal. Now every capture refuses to start if the lab is unhealthy, and writes the end-of-run health into `meta.json`. Reading: the Google SRE book chapter on monitoring ("symptoms versus causes").
- **Restart behaviour.** A crashed core function restarts up to three times, then stays down. The restart count is shown by the health check. That is a compromise: auto-restart keeps a long capture alive, but the count keeps a crash during an attack from being hidden. Reading: Docker docs on restart policies.
- **Resource limits.** Each container has a memory and CPU cap, and the phone-running containers have a cap on the number of processes, so a runaway storm cannot take the laptop down. Phones now run under an init process (`init: true`) so finished phones do not stay behind as zombies.
- **Starting and stopping phones.** `lab/ues.ps1 start 1 10` starts phones 1 to 10; `list` shows who is running; `stop` switches them off and cleans up. Phone numbers are limited to 1 to 200, at most 100 at a time, and not faster than one per 20 ms (the gNB crashed at 12 ms). Killed phones leave node files behind, so `stop` removes them.
- **Tested without Docker.** The health parser is tested on recorded `docker inspect` and Prometheus output, plus cases for a crashed gNB, a missing container, a failed scrape and a restart. The guard table tests from Step 3 still cover the network check, and a test reads the compose file to check every container has limits and nothing is published except Prometheus on 127.0.0.1.

How to run and check: `powershell -File lab/up.ps1`, then `lab/health.ps1` (HEALTHY), `lab/ues.ps1 start 1 5`, `lab/ues.ps1 list`, `lab/ues.ps1 stop`. Stop the gNB (`docker stop fivegtb-gnb-1`) and health reports UNHEALTHY and a capture refuses to start. `pytest` and `ruff check .` pass without Docker.

## Step 5, feature 1: Scripted attacks A1 to A5

- **What the five attacks do.** All run in a separate `attacker` container on the sealed lab network, using simulated phones 101 to 200 (benign traffic only uses 1 to 100).
  - *A1 registration storm:* many phones register at once. Stresses registration counters and session counts.
  - *A2 bad-credential flood:* real subscribers with a wrong key, so authentication fails again and again (cause 20, MAC failure). Stresses authentication counters.
  - *A3 unknown-subscriber flood:* identities that are not in the database. The core rejects them early, so only registration and reject counters move.
  - *A4 register/deregister churn:* phones attach, detach and attach again in short cycles. Looks like normal activity but at a much higher rhythm.
  - *A5 PDU-session flood:* a few phones each ask for many extra data sessions. Stresses the SMF and UPF, hardly touches registration.
- **High and low intensity.** The plan warned that a loud attack is trivially detected (our first storm was separated perfectly by one counter). So each attack has a *high* version and a *low* version (fewer phones, slower pace). A low A5 is only about 20% above normal on session requests, which is the kind of case where simple thresholds should struggle.
- **Safety by construction.** Each attack goes through `check_caps` (at most 100 phones, 120 seconds, at least 20 ms between phones, at most 15 extra sessions per phone) and the lab guard before anything runs. Tests check every defined attack against these caps and refuse oversized variants. The attacker container has no route out of the lab.
- **Labels.** Each attack records its exact start and end (after the phones have been switched off), and the label file keeps scenario, intensity, phone count and pace.
- **Surprises.** The PDU-session option in UERANSIM is `--dnn`, not `--apn`; a first A5 ran with zero effect until the output was read. A killed phone leaves a node file behind, so the script cleans it. Attacks overrun their nominal time by up to 30 s because starting and stopping phones takes time, which is why labels use the real end.

How to run and check: `python -m testbed5g.attacks.scenarios A2_bad_credential_flood low` (lab must be up), or inside a capture with `--attack A2_bad_credential_flood:low@600`. `pytest` checks the caps without Docker.


## Step 5, features 2 and 3: collection, detectors, dashboard
- **What it is.** Twelve separate capture runs (2 benign, 10 mixed) turned into 1,964 labelled 10-second windows, saved as dataset v1. Five detectors read them: three trained only on normal windows (IsolationForest, One-Class SVM, PCA reconstruction error) and two simple baselines (a fixed threshold and a rolling z-score).
- **Why train on normal only.** Real operators rarely have labelled attacks. A detector that learns "what normal looks like" can flag things it has never seen.
- **First honest results (test split, PR-AUC; random guessing is about 0.02, the share of attack windows).**
  - A2 bad credentials: PCA 0.76, One-Class SVM 0.72, threshold 0.67.
  - A3 unknown subscribers: PCA 0.95, One-Class SVM 0.85.
  - A1, A4, A5 (storm, churn, extra sessions): everything is weak, 0.2 to 0.5.
  - The simple threshold is hard to beat on A2/A3 and useless on A5, as expected.
  - IsolationForest is the weakest. It splits on one feature at a time and cannot see an attack whose values sit outside the normal range on a feature it rarely picks.
- **Caveat.** These are first numbers from one seed per run and thresholds are not tuned. Step 6 does the proper evaluation (leave-one-attack-out thresholds, several seeds, delay and false alarms per hour).
- **Dashboard.** A small exporter publishes the latest score per detector; Prometheus scrapes it and Grafana draws it next to the lab counters. It only reads and binds to localhost.

## Step 6: Evaluation
- **What it is.** The detectors are scored only on test runs they never saw, split by whole capture run and by time, never by shuffled windows. Everything is rebuilt from saved scores with `python -m testbed5g.eval.evaluate` and `python -m testbed5g.eval.report`; results are in `results/` (table, three charts, limitations).
- **Why these metrics.**
  - *PR-AUC* because attacks are about 2% of windows; plain accuracy would be 98% for a detector that does nothing. Chance level is 0.02, so it is shown on the chart.
  - *Recall at a fixed threshold plus false alarms per hour* because an operator has to pick a threshold and live with the alarm rate.
  - *Detection delay* because a late alarm is a lesser alarm; windows are 10 s, so 0 means the first window.
- **Leave-one-attack-out thresholds.** The threshold for testing attack A2 is chosen on validation data that includes benign windows and A1, A3, A4, A5 but never A2. Otherwise the threshold would be tuned to the very attack being scored and the recall would look better than it is. Among thresholds that alarm on at most 1% of benign validation windows, it picks the one with the best F1.
- **Several seeds.** The three learned detectors are trained with 3 seeds; the table shows mean ± std. The baselines have no randomness. The spread is tiny, which means the seed is not the main uncertainty; the small number of attack windows is.
- **Key findings.**
  - Mean PR-AUC over the five attacks: One-Class SVM 0.55, PCA 0.53, rolling z-score 0.46, plain threshold 0.40, IsolationForest 0.35.
  - High-intensity attacks are caught (mean recall 0.77 to 0.88 for the learned detectors and the z-score); low-intensity ones mostly are not (0.08 to 0.49).
  - A plain threshold on registration requests is as good as the learned models for bad credentials and unknown subscribers, and useless for the PDU-session flood. Learning only pays off when no single counter gives the attack away.
  - Alarms come within 0 to 10 s for most found attacks (one or two windows).
- **Honesty.** `results/limitations.md` lists where this is weak: a small test set, subtle attacks missed, high absolute false-alarm rates and a synthetic network.

## Step 7: Demo and deploy
- **What it is.** A small web page (Streamlit) that replays saved captures from the held-out test runs. You click one of six examples (normal traffic or one of the five attacks), see each detector's score against its alert level next to the request counters, drag a slider to replay it window by window, and read the honest results table, charts and limitations in a second tab. It cannot attack anything: it only reads saved files.
- **Why not host the lab.** The lab needs Docker, SCTP and a tun device, and free hosts do not give that. Replaying saved results shows the same thing safely and loads in about 2 seconds.
- **Why Streamlit Community Cloud.** Free, deploys straight from a GitHub repo, no sign-up for visitors, no Docker needed. Hugging Face Spaces is the fallback (a Dockerfile is included). Render and Vercel suit web servers and static sites, not a Python data app. A lean `dashboard/requirements.txt` keeps the install small.
- **Secrets.** None. The only secret in the project (the Grafana admin password) is read from an environment variable and is not part of the demo.
- **One thing to know when demoing.** Each example is one capture, so a detector can miss it even though it does well on average (for example the plain threshold misses the PDU-session flood). That is intended: the Results tab has the honest averages.

## Step 8: README and write-up
- **What it is.** The README now leads with what was found and how to rebuild it, then the architecture, safety rules and the lab commands. `docs/writeup.md` is the longer technical account (problem, method, results, limitations, lessons). `PORTFOLIO.md` has the short card and a sentence for emailing researchers.
- **Why the wording is careful.** Every number in these files comes from `results/results_table.md` and the limitations are repeated in the README, because the test set is small (9 to 15 attack windows per attack). The honest headline is "loud attacks are caught, quiet ones are not, and a plain rule is a strong baseline", not "ML detects 5G attacks".
- **Licence.** The repo's own code is MIT (see DECISIONS.md); third-party images keep their own licences and are only pulled, never copied.
- **Still yours to do.** Record the video and GIF (script in `docs/`), create the GitHub repo and push, deploy the demo (DEPLOY.md), then paste the links into README and PORTFOLIO.md.
