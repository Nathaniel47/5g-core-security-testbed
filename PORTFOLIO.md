# Portfolio card

**5G Core Security Testbed: Detecting Signalling Attacks**

When a 5G core is flooded with bad signalling, can simple models notice from its logs and counters alone? I built a software 5G network in Docker (Open5GS core, UERANSIM simulated phones) with five capped, lab-only attacks, then recorded 12 labelled runs and compared three learned detectors with two plain baselines on runs held out for testing. Bad-credential and unknown-subscriber floods were found well (best PR-AUC 0.76 and 0.95), but quiet attacks were mostly missed, and a plain threshold on registration requests beat the learned models on one attack. I also shipped a Grafana dashboard, a replay demo you can try in the browser, and an honest limitations file.

Live demo: https://5g-core-security-testbed.streamlit.app

Code: https://github.com/Nathaniel47/5g-core-security-testbed

_Tags: Python, Docker, Open5GS, UERANSIM, Prometheus, Grafana, scikit-learn, Streamlit._

## Sentence for emailing researchers

I built a small, fully reproducible 5G core testbed (Open5GS and UERANSIM in an isolated Docker network) with capped signalling attacks, and measured how far unsupervised anomaly detectors trained only on normal core-network logs and counters can catch them against simple baselines (finding that loud floods are detected within seconds while low-rate attacks mostly evade them), which relates to current work on machine-learning-based security monitoring for 5G and 6G core networks.
