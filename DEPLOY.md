# Deploying the demo

The public demo is the Streamlit app in `dashboard/` replaying saved results. It needs no secrets, no API keys and no sign-up from visitors. The 5G lab itself runs only on your own machine.

**Choice:** Streamlit Community Cloud (free, deploys straight from a GitHub repo, no Docker needed, no sleep-on-idle cost beyond a short wake-up). Hugging Face Spaces (Docker) is the fallback; a `Dockerfile` is included.

## 0. Check locally (no account needed)

```powershell
python -m pip install -r dashboard/requirements.txt
python -m streamlit run dashboard/app.py
```

Open http://localhost:8501. The first page should load in about 2 seconds; click each example button.

## 1. Put the repo on GitHub (needs your account)

1. Create an empty repository on github.com (public, no README).
2. In this folder:

```powershell
git remote add origin https://github.com/<your-user>/5g-core-security-testbed.git
git push -u origin master
```

The repo contains only synthetic data and small result files (about 4 MB). Check `git status` shows no `.env` file before pushing.

## 2. Streamlit Community Cloud (needs your account login)

1. Go to share.streamlit.io and sign in with GitHub.
2. New app, pick the repository and branch, set **Main file path** to `dashboard/app.py`.
3. Under Advanced, choose Python 3.11. It installs `dashboard/requirements.txt` automatically (the lean demo list, not the lab's).
4. Deploy. No secrets are needed; leave the secrets box empty.
5. Open the URL, click through all six examples and the Results tab, then paste the URL into README.md and PORTFOLIO.md.

## Fallback: Hugging Face Spaces

1. Create a Space with SDK **Docker**, public.
2. Push this repo to the Space's git URL (or link the GitHub repo). The `Dockerfile` copies only what the demo needs.
3. Set the Space's app port to 8501 in its README header (`app_port: 8501`).

## Updating after a new capture or evaluation

```powershell
python -m testbed5g.collect.dataset
python -m testbed5g.models.train
python -m testbed5g.eval.evaluate
python -m testbed5g.eval.report
git add data results; git commit -m "Refresh results"; git push
```

The app redeploys by itself on push.

## Secrets

The demo uses none. Lab-only secrets (for example the Grafana admin password) come from `FIVEGTB_*` environment variables and are never committed.
