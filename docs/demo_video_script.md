# Demo video: script and shot list

Length target: 3 to 4 minutes. You record it (it needs your screen). Record at 1080p, light theme for the demo page, dark for Grafana is fine. Everything on screen is synthetic.

## Before you record
- Start Docker Desktop, then `powershell -File lab/up.ps1` and wait about 2 minutes. Run `powershell -File lab/health.ps1` (must say HEALTHY).
- Set your own `FIVEGTB_GRAFANA_ADMIN_PASSWORD` in the environment, run `powershell -File lab/grafana.ps1`, and open http://127.0.0.1:3000 (user admin). Do not show the password on screen.
- Start the score exporter in a second terminal: `python -m testbed5g.export.exporter`.
- Start benign traffic in a third terminal so the dashboard has something to show (a short capture works: `python -m testbed5g.collect.capture demo_01 8 --seed 7 --attack A2_bad_credential_flood:high@180`; it runs 8 minutes with the attack at 3 minutes).
- Open the Streamlit demo (`python -m streamlit run dashboard/app.py`) in another tab.

## Shots

| # | Time | On screen | Say (plain words) |
|---|---|---|---|
| 1 | 0:00 | Title card or README top | "This is a small 5G network I built in Docker, and a way to catch attacks on it by watching its logs and counters." |
| 2 | 0:15 | `docker ps` or Docker Desktop list showing the core functions and the simulated phones | "A real open-source 5G core, Open5GS, with simulated phones and radio. It is isolated: no real network, no real SIMs, synthetic subscribers only." |
| 3 | 0:40 | Grafana "5G core lab" dashboard, quiet traffic | "Normal traffic. Registrations, sessions, a steady background." |
| 4 | 1:00 | Terminal starting the attack (or the capture from the prep step reaching the attack) | "Now a scripted attack from a separate container, capped in code so it can only hit the lab: lots of registrations with a wrong key." |
| 5 | 1:20 | Grafana: auth failure and registration panels jump; anomaly score panel rises above the alert line | "The core counters change, and the detector scores go over the alert level within seconds." |
| 6 | 1:50 | `docs`/results: `results/chart_pr_auc.png` | "I scored five detectors on runs they never saw. Bigger bars are better; the dotted line is chance." |
| 7 | 2:20 | `results/chart_recall.png`, then `limitations.md` headings | "Loud attacks are caught. Quiet ones mostly are not, and a plain threshold is hard to beat on two of the five. I list these limits in the repo." |
| 8 | 2:50 | Streamlit demo: click Normal traffic, then A2, drag the slider | "Anyone can replay the saved captures in the browser, no install." |
| 9 | 3:20 | README / repo page | "Everything is reproducible from the saved dataset. Thanks for watching." |

## Tips
- If an attack happens to be missed by one detector on camera, say so; the honest averages are in Results.
- Keep the terminal font large. Close notifications and anything with personal information.
- Stop the lab afterwards: `powershell -File lab/down.ps1`.
