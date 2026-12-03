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
