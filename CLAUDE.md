# CLAUDE.md: 5G Core Security Testbed coding rules

- Follow PLAN.md; if anything conflicts, PLAN.md wins. Work one BUILD_STEPS.md step at a time, and only when the user says "continue".
- Python 3.11, no LangChain/LlamaIndex/LangGraph. No LLM judge or LLM features in this project. Collection, attacks, models and evaluation stay separate, plainly written modules.
- **Lab only.** Every attack and traffic command goes through `testbed5g/guard.py` and may only target 172.30.0.0/24 on the `internal: true` Docker network. Never add a published port other than Grafana/Prometheus on 127.0.0.1, never run attack code on the host, never point anything at a real network, SIM or radio. Attack rates and counts are capped in code.
- Test data is synthetic: fake IMSIs (MCC 999, MNC 70), seeded random keys. No real subscriber data.
- Secrets only from environment variables named `FIVEGTB_*`. Never commit `.env`; `.env.example` has names with empty values.
- Pin Docker images by digest and record them, the seeds and the git commit in `results/run_meta.json`. Fixed seeds everywhere.
- Parsers and models are tested on recorded samples in `data/`, so `pytest` needs no Docker. Docker-dependent checks live in clearly named scripts under `lab/`.
- Format and lint with ruff (line length 100). Write tests in `tests/` for every feature; run `pytest` and `ruff check .` before each commit.
- Code comments only for non-obvious reasons. Plain-English explanations go in LEARNING.md, not chat. Log every non-trivial decision in DECISIONS.md.
- Commit with the step name in the message; push only once a remote exists and the user has approved it. Never add attribution to commits or PRs: no `Co-Authored-By` lines and no "Generated with" text.
- This project runs scanning/attack tooling: the user works in Manual permission mode (Weekly Prompts note). Expect and accept approval prompts for Docker commands.
