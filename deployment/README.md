# `deployment/`

Deployment configuration for the two target platforms named in this project's tech stack
(`docs/ARCHITECTURE.md`): **Render** for the backend + PostgreSQL, **Vercel** for the frontend. Full
walkthrough in [`docs/DEPLOYMENT_GUIDE.md`](../docs/DEPLOYMENT_GUIDE.md) — this README just says what
each file is.

## Files

- **`render.yaml`** — a [Render Blueprint](https://render.com/docs/blueprint-spec). Connect this repo
  in the Render dashboard ("New +" → "Blueprint") pointing at this file, and it provisions a free
  PostgreSQL database and a Python web service for `backend/`. A few environment variables are
  deliberately left as `sync: false` (CORS origin, AI provider keys) because their real values can't
  be known until the frontend is deployed / a provider is chosen — the file's own comments say which
  and why.
- **`vercel.json`** — Vercel project configuration for `frontend/`. Vercel's dashboard needs this
  project's **Root Directory** setting pointed at `frontend/` (this repo is a monorepo: frontend and
  backend share one Git repository, not two) — either copy this file to `frontend/vercel.json` before
  connecting the repo, or paste its contents into the Vercel dashboard's project settings once the
  root directory is set. It references one Vercel environment variable,
  `@sanatan_raksha_api_url` (create it in the Vercel dashboard as `NEXT_PUBLIC_API_URL`, pointing at
  your deployed Render backend's URL, e.g. `https://sanatan-raksha-backend.onrender.com`).

## What's honestly NOT covered here

- **No CI/CD pipeline configuration** (no `.github/workflows/`) — both Render and Vercel can deploy
  directly from a GitHub push without one, which is what this project relies on; adding automated
  test-gating before deploy (running `pytest` and `npm run build` in CI before either platform
  deploys) would be a reasonable next step, not something already wired up.
- **No Docker/Dockerfile.** Render's Python runtime and Vercel's Next.js runtime both build directly
  from source without needing a container image for this project; if you need to deploy somewhere
  that does require one, see `backend/requirements.txt` and `frontend/package.json` for everything a
  Dockerfile would need to install.
- **No persistent object storage configuration** for ML model artifacts or (once built) file uploads
  — see the comment in `render.yaml` next to `ML_MODELS_DIR` and `docs/KNOWN_LIMITATIONS.md`.
- **No staging environment.** Both files describe a single production target. A real team would
  likely want a second Render service + Vercel preview environment tracking a staging branch — this
  repo's configuration is deliberately minimal rather than guessing at a branching strategy nobody
  has specified.
