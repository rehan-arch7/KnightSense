# Free Deployment Design

**Date:** 2026-12-14
**Status:** Approved in conversation (user asked for deploy files; platform chosen: Hugging Face Spaces + Neon, Render as alternative).

## Intent

Make the existing Vite + FastAPI app push-to-deploy on free hosting with no code changes at runtime: one Docker image serves the built frontend and `/api`, binds to the port the platform provides, and persists data in Postgres when `DATABASE_URL` is set.

## Goals

- `Dockerfile` listens on `${PORT:-8000}` so Hugging Face Spaces (`app_port`), Render (`PORT`), and `docker compose` all work unchanged.
- Hugging Face Space card with `sdk: docker` and `app_port: 8000`.
- Render blueprint (`render.yaml`) for the same image, free plan.
- Neon-ready environment template and step-by-step deploy doc.
- Keep local development and `docker compose up --build` behavior identical.

## Non-goals

- CI/CD pipelines, custom domains, paid always-on tiers.
- Hosted OpenVINO speech (intentionally disabled when `LOCAL_MODE=0`).
- Changing the app's SQLite default; Postgres is opt-in via `DATABASE_URL`.

## Constraints (from the project)

- The 38 MB `nn-5af11540bbfe.nnue` makes Cloudflare Pages and Netlify free plans unusable (25 MiB per-file cap); the container serves it instead.
- Free hosts use ephemeral disks: SQLite saves are lost on sleep/restart; `localStorage` saves still work. Neon fixes this.
- Docker daemon is not running in this environment, so image build is verified only by config review + `npm run build`.

## Approaches considered

1. **Split static host + API host** (Cloudflare Pages/Vercel + Render): better CDN, but Pages/Netlify reject the NNUE, and splitting adds `VITE_API_BASE` + CORS. Rejected.
2. **One container on Hugging Face Spaces (chosen)**: 2 vCPU/8 GB, sleeps only after ~48 h idle, HTTPS, same-origin API.
3. **Render free web service (fallback)**: conventional GitHub deploy, but 15-minute idle sleep and 512 MB RAM.

## Design

- `Dockerfile`: add `ENV PORT=8000`, `EXPOSE 8000`, and a shell-form CMD that runs uvicorn on `${PORT:-8000}`.
- `deploy/huggingface/README.md`: Space metadata + short card; copied to the Space's root README.
- `render.yaml`: Docker web service, free plan, `/api/health` health check, `DATABASE_URL` set in dashboard.
- `.env.example`: document hosted values alongside local defaults.
- `docs/DEPLOY.md`: Neon → HF Space and Render walkthroughs, plus limits/notes.
- `README.md`: link the deploy doc.
