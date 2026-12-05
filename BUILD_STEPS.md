# Build steps: 5G Core Security Testbed

How to use: in Claude Code, say **"continue"** and I do the next unticked step, only that one.

Rules for Claude when running a step:
1. Find the first step below whose box is unticked `- [ ]` and do only that step.
2. Read PLAN.md and CLAUDE.md first. When the step is complete, run `pytest` and `ruff check .`, tick the box (`- [x]`), commit with the step name in the message (no attribution or co-author lines), and push only once a remote exists and the user has approved it.
3. Then stop and give a short summary: what was built, key numbers, and any decision needed. Plain-English explanations go in LEARNING.md.
4. Update the Status column in `_portfolio/Portfolio_Projects_AI_Security_Edge.xlsx` only when the whole project is finished.

Step 1 (Kickoff & plan) is done: its output is PLAN.md (with BUILD_STEPS.md, CLAUDE.md, LEARNING.md, DECISIONS.md).

Build Prompt sheet steps 2 to 8 are quoted below with two project-specific additions (marked **Added**).

## - [x] Step 2: Repo setup

Read PLAN.md and CLAUDE.md first, and follow them. If anything below conflicts with PLAN.md, PLAN.md wins. Commit and push after each completed task.

Set up the repository for "5G Core Security Testbed" following the folder structure in PLAN.md:
- Dependency files (requirements.txt or pyproject, plus package.json if there's a frontend) and a Dockerfile/docker-compose
- .gitignore, .env.example, pre-commit with formatting and linting
- A GitHub Actions workflow that runs the tests
- A README skeleton with the commands to run it locally on Windows (PowerShell), macOS and Linux
- A short CLAUDE.md with the project's coding rules
Create the files directly, run the tests to confirm the setup works, then commit and push.

**Added (feasibility first, PLAN risk 1 and 2):** before the files above, run a one-UE spike inside the internal Docker network: core up, UERANSIM gNB connects over SCTP, one synthetic UE registers and pings. Check licences and choose and pin image digests; check which Open5GS version exposes Prometheus metrics and which ports. Record results in DECISIONS.md. **If the spike fails (SCTP or tun missing), stop and tell the user before continuing.**

Don't explain steps in chat. Put plain-English explanations of what you built and why it matters in LEARNING.md. In chat, give me only a short summary at the end: what was built, key numbers, and any decision you need from me.

## - [x] Step 3: Data pipeline

Read PLAN.md and CLAUDE.md first, and follow them. If anything below conflicts with PLAN.md, PLAN.md wins. Commit and push after each completed task.

Build the data pipeline for "5G Core Security Testbed". Data / resources: Self-generated testbed traffic.
- Script(s) to download or load, clean, and split or sample the data, reproducibly (fixed seeds, saved splits)
- A short data report in /results: counts, class balance or distributions, sample records, and quality problems found
- Check each dataset's licence or terms and record them in the README

**Added:** this step builds the full lab (compose stack, 200 synthetic subscribers, `guard.py` with tests, `up/down/reset` scripts), the seeded benign traffic generator, the Prometheus and log collection, the window builder and a first multi-hour benign capture, then the data report. Include the Week 3 sanity plot from PLAN risk 3 (benign vs. one registration storm).

Don't explain steps in chat. Put plain-English explanations of what you built and why it matters in LEARNING.md. In chat, give me only a short summary at the end: what was built, key numbers, and any decision you need from me.

## - [x] Step 4: Core feature

Read PLAN.md and CLAUDE.md first, and follow them. If anything below conflicts with PLAN.md, PLAN.md wins. Commit and push after each completed task.

Implement the first core feature of "5G Core Security Testbed":
Open5GS core + UERANSIM radio simulator

Include unit tests. In LEARNING.md, cover the key ML or security concepts this feature relies on, with one short reading suggestion per concept, and how to run and check the feature.

**Added:** by now the stack exists from Step 3, so this step hardens it as a feature: one command brings the lab up healthy, a health check reports each NF and the gNB, UEs can be started and stopped by script, resource limits and restart behaviour are set, and the guard's network check runs on every start. Tests cover the guard table and the health parser on recorded output.

Don't explain steps in chat. Put plain-English explanations of what you built and why it matters in LEARNING.md. In chat, give me only a short summary at the end: what was built, key numbers, and any decision you need from me.

## - [x] Step 5: Remaining features

Read PLAN.md and CLAUDE.md first, and follow them. If anything below conflicts with PLAN.md, PLAN.md wins. Commit and push after each completed task.

Implement the remaining features of "5G Core Security Testbed", in this order:
1. Scripted attack scenarios (signalling floods, rogue UE behaviour) inside the testbed only
2. Log and metric collection from network functions
3. Anomaly detection models and dashboard

Build them all without waiting for me between features. After each one: write its tests, run the full test suite, add its LEARNING.md entry, then commit and push before starting the next.

**Added:** attacks are A1 to A5 from PLAN.md with caps and labels; collection is finished across several separate capture runs and saved as a versioned dataset; models are the three detectors plus two baselines; the dashboard is the Grafana panel and score exporter (the public Streamlit demo is Step 7).

Don't explain steps in chat. Put plain-English explanations of what you built and why it matters in LEARNING.md. In chat, give me only a short summary at the end: what was built, key numbers, and any decision you need from me.

## - [x] Step 6: Evaluation

Read PLAN.md and CLAUDE.md first, and follow them. If anything below conflicts with PLAN.md, PLAN.md wins. Commit and push after each completed task.

Design and run the evaluation for "5G Core Security Testbed".
- Choose metrics that fit the project (record the reasons in LEARNING.md)
- Compare against at least one simple baseline
- Produce a results table and 2–3 clear charts, saved to /results
- Run each experiment with a fixed seed (and several seeds where it matters) and report variance
- Write an honest limitations section in /results: where results are weak and what would improve them

Don't explain steps in chat. Put plain-English explanations of what you built and why it matters in LEARNING.md. In chat, give me only a short summary at the end: what was built, key numbers, and any decision you need from me.

## - [x] Step 7: Demo & deploy

Read PLAN.md and CLAUDE.md first, and follow them. If anything below conflicts with PLAN.md, PLAN.md wins. Commit and push after each completed task.

Build the public demo for "5G Core Security Testbed" and prepare it for a free tier (Hugging Face Spaces, Streamlit Community Cloud, Render or Vercel — pick the best fit and note why in LEARNING.md).
- It must work without sign-up and load in under 10 seconds where possible
- Add example inputs so a visitor can try it in one click
- Keep API keys out of the code (use secrets)
- Put step-by-step deployment instructions in DEPLOY.md, and only stop for steps that need my own account login

**Added:** the demo is a Streamlit app over saved results (the lab cannot be hosted); one-click examples replay a benign stretch and each attack with the detector scores. Also write the demo-video script and shot list in `docs/` (the user records it).

Don't explain steps in chat. Put plain-English explanations of what you built and why it matters in LEARNING.md. In chat, give me only a short summary at the end: what was built, key numbers, and any decision you need from me.

## - [x] Step 8: README & write-up

Read PLAN.md and CLAUDE.md first, and follow them. If anything below conflicts with PLAN.md, PLAN.md wins. Commit and push after each completed task.

Write the finishing materials for "5G Core Security Testbed":
1. A polished README: one-line purpose, demo link and GIF placeholder, architecture diagram, results table, how to run, limitations, future work
2. A 120-word portfolio card description for my website (save as PORTFOLIO.md)
3. A 2–4 page technical write-up (problem, method, results, lessons learned) in docs/
4. One sentence connecting this project to current research in Network Security / 5G, which I can use when emailing professors such as those at: TUM LKN (ML and security in 5G/6G), TU Delft 6G, IMDEA Networks, Portsmouth.

Don't explain steps in chat. Put plain-English explanations of what you built and why it matters in LEARNING.md. In chat, give me only a short summary at the end: what was built, key numbers, and any decision you need from me.

When this step is done and the project is finished, set the Status column for project 14 in the portfolio xlsx.
