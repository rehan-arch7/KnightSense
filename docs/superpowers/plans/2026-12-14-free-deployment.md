# Free Deployment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the app deployable to free hosting (Hugging Face Spaces, Render) with one port-flexible Docker image and an optional Neon Postgres.

**Architecture:** The existing multi-stage Dockerfile already builds the Vite app and serves it from FastAPI. Only the listen port needs to be platform-driven; the rest is deployment metadata and documentation.

**Tech Stack:** Docker, FastAPI/uvicorn, Hugging Face Spaces (Docker SDK), Render blueprint, Neon Postgres.

**Spec:** `docs/superpowers/specs/2026-12-14-free-deployment-design.md`

## Global Constraints

- Default container port: `8000`; honor `$PORT` when set.
- Do not change local dev commands or `docker compose` port mapping.
- Hosted mode: `LOCAL_MODE=0`, empty `CORS_ORIGINS` (same origin).
- Postgres URL forms accepted: `postgres://`, `postgresql://` (app normalizes).

## Review Focus

- Container starts when `PORT` is unset, 8000, or 10000.
- `docker compose up --build` still reaches the app on localhost:8000.
- HF Space routes to the app's port via `app_port`.
- Render health check path exists (`/api/health`).
- Docs never suggest hosts that reject the 38 MB NNUE file.

---

### Task 1: Port-flexible Dockerfile

**Files:**
- Modify: `Dockerfile:20-21`

**Interfaces:**
- Produces: image that listens on `${PORT:-8000}`.

- [ ] **Step 1: Replace the fixed port with an env-driven one**

Add `ENV PORT=8000` before `EXPOSE 8000`; change CMD to
`["sh","-c","exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]`.

- [ ] **Step 2: Verify config by inspection**

Run: `Select-String -Path Dockerfile -Pattern 'PORT|CMD'`
Expected: `ENV PORT=8000`, `EXPOSE 8000`, CMD referencing `${PORT:-8000}`.

- [ ] **Step 3: Verify the app still serves locally**

Run: `npm run build`
Expected: `✓ built in ...` and `dist/` contains `stockfish/nn-5af11540bbfe.nnue`.

- [ ] **Step 4: Commit**

```bash
git add Dockerfile
git commit -m "build: bind uvicorn to PORT for hosted deploys"
```

### Task 2: Hugging Face Space card

**Files:**
- Create: `deploy/huggingface/README.md`

**Interfaces:**
- Produces: README with `sdk: docker`, `app_port: 8000`.

- [ ] **Step 1: Write the Space README with YAML front matter**

Include title, emoji, colors, `sdk: docker`, `app_port: 8000`, and a 3-line description.

- [ ] **Step 2: Verify the metadata parses**

Run: `python -c "import re,pathlib;t=pathlib.Path('deploy/huggingface/README.md').read_text();print(re.search(r'app_port: (\d+)',t).group(1))"`
Expected: `8000`.

- [ ] **Step 3: Commit**

```bash
git add deploy/huggingface/README.md
git commit -m "docs: add Hugging Face Space card"
```

### Task 3: Render blueprint

**Files:**
- Create: `render.yaml`

**Interfaces:**
- Produces: free Docker web service with `/api/health` check.

- [ ] **Step 1: Write the blueprint**

`type: web`, `runtime: docker`, `plan: free`, `dockerfilePath: ./Dockerfile`,
`healthCheckPath: /api/health`, env `LOCAL_MODE=0`, `CORS_ORIGINS=""`,
`DATABASE_URL` with `sync: false`.

- [ ] **Step 2: Verify YAML parses**

Run: `python -c "import yaml;print(yaml.safe_load(open('render.yaml'))['services'][0]['plan'])"`
Expected: `free` (install PyYAML if missing).

- [ ] **Step 3: Commit**

```bash
git add render.yaml
git commit -m "build: add Render blueprint"
```

### Task 4: Env template and deploy docs

**Files:**
- Modify: `.env.example`
- Create: `docs/DEPLOY.md`
- Modify: `README.md` (link)

**Interfaces:**
- Produces: documented Neon/HF/Render procedure.

- [ ] **Step 1: Add hosted values as comments to `.env.example`**

Document `DATABASE_URL=postgresql+psycopg://...?sslmode=require`, `CORS_ORIGINS=`, `LOCAL_MODE=0`; leave local defaults active.

- [ ] **Step 2: Write `docs/DEPLOY.md`**

Sections: Neon, Hugging Face Spaces, Render, limits (ephemeral disk, sleep, 25 MiB static-host cap, HTTPS/mic, OpenVINO off).

- [ ] **Step 3: Link it from `README.md`**

One line under the Docker section.

- [ ] **Step 4: Verify docs reference real paths**

Run: `Select-String -Path docs/DEPLOY.md -Pattern 'Dockerfile|render.yaml|deploy/huggingface'`
Expected: all three names appear.

- [ ] **Step 5: Commit**

```bash
git add .env.example docs/DEPLOY.md README.md
git commit -m "docs: add free deployment guide"
```
