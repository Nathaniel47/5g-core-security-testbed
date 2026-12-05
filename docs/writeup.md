# 5G Core Security Testbed: can simple models spot signalling attacks from a core network's logs and counters?

Nathaniel Ankomah Aidoo. Code (MIT): see the repository. All data is synthetic.

## 1. Problem

The control plane of a 5G core is a set of services (the AMF handles registration, the SMF handles data sessions, the UDM/UDR hold subscriber data) that talk to every phone through the radio network. A flood of registrations, wrong credentials, unknown identities or session requests can overload these services or hide other abuse. Operators watch counters and logs for this, but real traffic and real attack data are not available to students and cannot be generated against a live network. Research on machine-learning-based monitoring for 5G and 6G cores therefore needs a safe, repeatable place to produce labelled traffic.

This project builds that place on a laptop and asks a narrow question: **if a detector only learns what normal core-network traffic looks like, which scripted signalling attacks does it catch, how fast, and at what false-alarm cost, compared with plain rules?** Scope is deliberately small: one simulated core, 200 synthetic subscribers, five attack types, counters and log-event counts per 10-second window, free tools only.

## 2. Method

**Lab.** Open5GS 2.7.7 (core), UERANSIM 3.2.7 (simulated phones and one gNB), MongoDB, Prometheus and (optionally) Grafana run in Docker Compose on a network marked `internal: true`, with images pinned by digest. 200 synthetic subscribers (test network 999/70, fake IMSIs, seeded keys) are loaded. Benign phones (1 to 100) follow a seeded schedule of quiet, normal and busy phases: register, open data sessions, idle, deregister. Attack phones (101 to 200) run from a separate attacker container.

**Safety.** All traffic and attack commands pass through one module, `guard.py`, which refuses any target outside 172.30.0.0/24 and refuses to run unless Docker reports the network as internal. Attack counts, rates, hold times and sessions per phone are capped in code and tested.

**Attacks (each at high and low intensity).**
- A1 registration storm: many phones register at once (high: 60 phones, 20 ms apart, 40 s; low: 15 phones, 400 ms apart).
- A2 bad-credential flood: valid identities with a wrong key, so authentication fails.
- A3 unknown-subscriber flood: identities that do not exist in the database.
- A4 register/deregister churn: phones that register and leave again and again.
- A5 PDU-session flood: a few phones that open many data sessions each.

**Collection.** Prometheus counters from the AMF, SMF and UPF and event counts parsed from the core's logs are joined into 10-second windows. The scheduler that starts each attack writes its start and end, which gives each window a label: attack (wholly inside an attack), boundary (within 10 s of an edge, never scored) or benign. A health gate refuses to start a capture, or marks one as bad, if the gNB is down; the simulated gNB crashes under bursts, so windows from dead moments are dropped rather than read as "quiet traffic".

**Dataset v1.** 12 separate capture runs: 2 benign (about 3 hours together) and 10 mixed runs with normal background and two attacks each. 1,964 windows; 125 attack windows (18 to 29 per attack), 80 boundary, the rest benign. Splits follow time and whole runs, never shuffled windows: benign runs are cut 60/20/20 with a 6-window gap, mixed runs go whole into validation (5 runs) or test (5 runs). Windows and labels are saved and versioned because a new capture is not bit-identical.

**Detectors.** Trained only on benign training windows: IsolationForest, One-Class SVM and PCA reconstruction error (score = how badly a window is reconstructed from the main directions of normal behaviour). Baselines: a fixed threshold on registration requests per window, and a rolling z-score against the past 30 windows. Three training seeds for the learned detectors.

**Evaluation.** On the test runs only (564 benign and 63 attack windows). Metrics: PR-AUC per attack (chance is the attack share, 0.02), recall and false alarms per hour at a threshold, and detection delay. The threshold for each tested attack is chosen on validation data that contains benign windows and the *other* four attacks (leave-one-attack-out), maximising F1 while at most 1% of benign validation windows raise an alarm. A benign-only 1% operating point is also reported.

## 3. Results

| Mean over the five attacks | PR-AUC | Recall, high-intensity | Recall, low-intensity |
|---|---|---|---|
| One-Class SVM | 0.55 | 0.86 | 0.28 |
| PCA reconstruction | 0.53 | 0.87 | 0.49 |
| Rolling z-score | 0.46 | 0.88 | 0.23 |
| Fixed threshold | 0.40 | 0.54 | 0.23 |
| IsolationForest | 0.35 | 0.77 | 0.08 |

Per attack (PR-AUC; full table with spread, delay and false alarms in `results/results_table.md`):

- **A2 bad credentials:** PCA 0.76, One-Class SVM 0.72, fixed threshold 0.67.
- **A3 unknown subscribers:** PCA 0.95, One-Class SVM 0.85, fixed threshold 0.73.
- **A1, A4, A5:** the learned detectors and the z-score all sit between 0.17 and 0.51. The fixed threshold scores 0.04 on A5, because a PDU-session flood barely changes the registration count; the rolling z-score does best there (0.51).
- **Delay:** attacks that were caught triggered an alarm mostly within 0 to 10 s (one or two windows); IsolationForest and the One-Class SVM were slower on A5 (30 s and 40 s).
- **False alarms:** between about 1 and 20 per hour on the test runs at the chosen thresholds. A 1% false-alarm rate on 10 s windows is about 36 alarms an hour, which an operator would only accept with alerts combined over several windows (not tested here).

![PR-AUC per attack](../results/chart_pr_auc.png)

## 4. Limitations

The test set is small: 9 to 15 attack windows per attack and two intervals, so one window moves recall by 7 to 11 points and differences under about 0.15 PR-AUC are not a ranking. The ± shown covers training seeds only, not this sampling noise. Subtle attacks are mostly missed: recall at the leave-one-attack-out threshold falls from 0.77 to 0.88 for loud attacks to 0.08 to 0.49 for quiet ones. Validation and test normal traffic differ slightly (PCA alarms about 20 times an hour on test against a 1% budget). The network is simulated: phones share one key and traffic is scripted, so real networks, with roaming, legitimate bursts and many vendors, would be harder. Labels come from the attack schedule, so effects that linger after an attack are not labelled. The features are counts only. `results/limitations.md` has the full list.

## 5. Lessons learned

1. **Check that the system under test is alive.** The simulated radio crashed under bursts and one capture recorded a dead lab. A health check before and during every capture, small start-up batches and automatic restart fixed it, and windows with no gNB are dropped so "dead" is never mistaken for "quiet".
2. **Make the first test hard.** One large storm was separated from normal traffic by any single counter (AUC 1.0), which proves nothing. Adding low-intensity attacks and mixing them into normal traffic made the comparison honest.
3. **A simple baseline is a real opponent.** A plain threshold matched the learned models on two of five attacks. Learning only paid off where no single counter gives the attack away, and even then no learned detector won everywhere.
4. **Choose thresholds without the answer.** Picking the best-F1 threshold with no alarm budget made two detectors alarm on over half of all windows; the false-alarm budget and leave-one-attack-out selection keep the numbers realistic.
5. **Be careful with tiny test sets.** Report what the evidence cannot say as prominently as what it can.

## 6. Future work

More and longer runs with each attack at several rates, to find the detection limit; alert aggregation across windows; per-attack features (ratios such as authentication failures per registration); more varied normal behaviour; run-level confidence intervals once enough runs exist.

## References

Open5GS (open5gs.org), UERANSIM (github.com/aligungr/UERANSIM), Prometheus, scikit-learn (IsolationForest, OneClassSVM, PCA).
