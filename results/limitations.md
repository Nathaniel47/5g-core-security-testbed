# Limitations

Read these before quoting any number from this project.

1. **Small test set.** The 5 test runs hold 9 to 15 windows per attack (about 2 attack-minutes each, 2 intervals per attack) against 564 benign windows. One more or fewer detected window moves recall by 7 to 11 points. Seed spread (the ± in the table) only measures model randomness, not this sampling noise, so real uncertainty is larger than shown. Per-attack differences of under about 0.15 PR-AUC should not be read as a ranking.
2. **Subtle attacks are mostly missed.** Averaged over attacks, recall at the leave-one-attack-out threshold is 0.77 to 0.88 for high-intensity attacks but only 0.08 to 0.49 for low-intensity ones (PCA is best at 0.49). The A1 storm, A4 churn and A5 extra-sessions attacks are weak for every detector (PR-AUC 0.17 to 0.51).
3. **No detector wins everywhere.** PCA and One-Class SVM are best on A2 and A3; the rolling z-score is best on A5 and A4; the plain threshold on `reg_req` is competitive on A2 and A3 (0.67 and 0.73) and fails on A5 (0.04). A simple baseline is therefore not beaten across the board.
4. **False alarms are high in absolute terms.** A 1% false-alarm rate on 10 s windows is about 36 alarms per hour of benign traffic; measured values at the chosen thresholds range from about 1 to 20 per hour on the test runs, but could be higher on other days. An operator would need alert aggregation (for example 3 windows in a row), which was not evaluated.
5. **Thresholds drift.** PCA gets 20 false alarms/hour on test but was tuned to 1% on validation, so validation and test benign traffic differ a little. Only about 4 hours of benign traffic exist.
6. **Simulated network, synthetic traffic.** UERANSIM phones share one key and send scripted traffic; real networks have far more varied behaviour, roaming, and legitimate bursts (for example a stadium event) that look like attacks. Results say how detectors behave in this lab, not in a real network.
7. **Attacks are labelled by schedule.** Window labels come from when the script ran. Attack effects may lag or linger; windows within 10 s of an edge are excluded as `boundary`.
8. **Captures are not bit-reproducible.** Real software timing differs between runs, so a new capture gives slightly different numbers. The saved dataset v1 and the saved scores reproduce every table and chart here with `python -m testbed5g.eval.evaluate` and `python -m testbed5g.eval.report`.
9. **Models see only counts.** Features are counters and log-event counts per window; payload-level or timing-level signals are not used.

## What would improve it
- Many more and longer capture runs, with each attack at several rates (so the detection limit can be measured, not just high versus low).
- Alert aggregation across windows and a per-attack feature set (for example ratios such as auth failures per registration).
- Varied benign behaviour (different phone models/keys, flash crowds) to test false alarms honestly.
- Confidence intervals by resampling whole runs once there are enough runs.
