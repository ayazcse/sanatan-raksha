# Deployment Guide

How to deploy Sanatan Raksha to its intended target platforms (Render for the backend + database,
Vercel for the frontend — see `docs/ARCHITECTURE.md`), plus what to check before calling a deployment
production-ready. The configuration files referenced below live in `deployment/` — see
`deployment/README.md` for what each one is.

**Read `docs/SECURITY.md`'s production-readiness table first.** Several things are genuinely not
production-hardened yet (email delivery, cross-instance rate limiting, file uploads). Deploying this
code does not retroactively fix those — this guide gets the application running, not "launch-ready
for real user data" by itself.

## Backend → Render

1. Push this repository to GitHub (Render deploys from a connected Git repo).
2. In the Render dashboard: **New +** → **Blueprint**, select this repo, and point it at
   `deployment/render.yaml`. Render will show you the two resources it's about to create (a
   PostgreSQL database and a web service) before provisioning them.
3. Render auto-fills `DATABASE_URL` (from the database it just created) and generates
   `JWT_SECRET_KEY` for you (see the blueprint's `generateValue: true`). You still need to set, by
   hand, in the service's **Environment** tab:
   - `CORS_ALLOWED_ORIGINS` — your Vercel frontend's URL, once you know it (step 2 of the frontend
     section below). Using the `.env.example` default (`http://localhost:3000`) in production would
     block the real frontend entirely — the backend would run, but every browser request from it
     would fail CORS.
   - `GEMINI_API_KEY` (or the OpenAI-compatible equivalents) — only if you're enabling a real AI
     provider; otherwise leave `AI_PROVIDER=none` and Dharma AI serves honest lexical (TF-IDF)
     retrieval with zero AI credentials, exactly as it does locally. See `docs/AI_RAG_GUIDE.md`.
4. The blueprint's `buildCommand` runs `alembic upgrade head` as part of every deploy, so schema
   migrations apply automatically — there's no separate manual migration step for a normal deploy.
5. Once live, visit `https://<your-service>.onrender.com/health` to confirm it's up, and `/docs` for
   interactive API documentation.
6. **Seed data and the admin account are not created automatically.** Run these once, from your own
   machine, pointed at the production `DATABASE_URL` (copy it from Render's dashboard):
   ```bash
   cd backend
   DATABASE_URL="<paste from Render>" python ../scripts/create_admin.py
   DATABASE_URL="<paste from Render>" python ../scripts/seed_data.py   # optional
   ```
   Running a one-off script against a remote production database from your own machine is a
   reasonable approach for a project at this scale; it is also the moment to double check you are
   not about to seed the 2 synthetic demo incident reports onto a deployment real users will see —
   see `docs/DATA_SOURCES.md` §4's operational rule.

### Honest limitation: ephemeral filesystem

Render's web services (on the plans this blueprint targets) have an **ephemeral filesystem** — any
file written while the service is running (including a newly trained-and-promoted ML model artifact
under `ML_MODELS_DIR`) is lost on the next deploy or restart. This repository does not include a
Render Disk (persistent volume) or object-storage integration for this today — see the comment in
`deployment/render.yaml` next to `ML_MODELS_DIR` and `docs/KNOWN_LIMITATIONS.md`. If you run
`ml/training/duplicate_detection/train.py` + `promote.py` against production, either add a Render Disk
mounted at that path, or treat the model as needing to be retrained after every deploy until a
persistent-storage fix is made.

## Frontend → Vercel

1. In the Vercel dashboard: **Add New** → **Project**, import this same GitHub repository.
2. **Set the project's Root Directory to `frontend`** — this repository is a monorepo (frontend and
   backend share one Git repo), and Vercel needs to know to build only the `frontend/` subtree. This
   is a project setting in the Vercel dashboard, not something `deployment/vercel.json` alone can
   express from outside that directory — see `deployment/README.md`.
3. Add an environment variable in the Vercel project settings: `NEXT_PUBLIC_API_URL` set to your
   Render backend's URL (e.g. `https://sanatan-raksha-backend.onrender.com`). This must be set
   *before* the first build — being a `NEXT_PUBLIC_*` variable, it's inlined into the client bundle
   at build time, not read at request time (see `docs/LOCAL_SETUP.md`'s note on the same gotcha
   locally).
4. Deploy. Vercel builds with `npm run build` and serves the production output automatically — there
   is no separate "production mode" step to remember here the way there is locally (`docs/LOCAL_SETUP.md`'s
   `npm start` note is a local-dev-only concern; Vercel never runs `next dev`).
5. Once both are live, go back to the Render dashboard and set `CORS_ALLOWED_ORIGINS` to this Vercel
   URL (step 3 of the backend section above), then redeploy the backend (or just restart it — this is
   a plain environment variable, not a build-time one) for the CORS change to take effect.

## Verifying a fresh deployment end to end

After both are live, confirm the full loop works — don't assume it does because each half deployed
without error:

1. `GET https://<backend>/health` → `{"status": "ok", ...}`
2. Open the Vercel URL, register an account, confirm the dashboard loads (this exercises frontend →
   backend connectivity and CORS in one step — exactly what commonly breaks on a first deployment).
3. Submit a temple record or incident report and confirm it appears correctly via the admin/moderator
   views (this confirms the database connection and migrations applied correctly).
4. `GET https://<backend>/api/v1/ai/status` → confirms whether Dharma AI reports its actual
   configured state honestly (should be `false` unless you deliberately set AI provider credentials).

`tests/e2e/verify_dashboard.py` (see `docs/LOCAL_SETUP.md` and `docs/TESTING_REPORT.md`) can be
pointed at a deployed environment instead of localhost by setting `API_BASE_URL`/`WEB_BASE_URL` to
the real URLs — useful as a repeatable post-deploy smoke test, though note it creates real test
accounts and a real test report/temple record in whatever database it's pointed at, so don't run it
unmodified against a production database with real users without adjusting it to clean up after
itself first.

## Deploying somewhere other than Render/Vercel

Nothing in this codebase is Render- or Vercel-specific at the application level — `deployment/`
exists because those are this project's named targets, not because the code requires them.
Any host that can run `pip install -r requirements.txt && alembic upgrade head && uvicorn
app.main:app` for the backend, and `npm install && npm run build && npm start` (or serve Next.js's
static/SSR output however that host expects) for the frontend, with environment variables set as in
`.env.example`, will work. `database/schema.sql` (see `database/README.md`) is also a useful
reference if you need to provision a PostgreSQL schema on infrastructure where running Alembic
directly isn't convenient — though Alembic remains the actual source of truth and the one path this
project's migrations are tested against.
