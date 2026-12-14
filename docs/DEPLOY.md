# Deploy for free

The app is one Docker image: FastAPI serves the built Vite frontend and `/api` from the same origin. Free hosting needs no code changes — only a Postgres URL if you want saved games to survive restarts.

| Host | Free tier | Sleep | Notes |
|------|-----------|-------|-------|
| **Hugging Face Spaces** (recommended) | 2 vCPU / 8 GB Docker Space (varies) | ~48 h idle | HTTPS, one container, `app_port` metadata |
| **Render** | 512 MB Docker web service | 15 min idle (~1 min wake) | GitHub → Docker, `render.yaml` included |
| Cloudflare Pages / Netlify | — | — | **Not usable**: 25 MiB per-file cap, the NNUE asset is ~38 MB |
| Vercel Hobby / GitHub Pages | static only | — | Can host the build, but the API must live elsewhere (set `VITE_API_BASE` and `CORS_ORIGINS`) |

## 1. Postgres (recommended)

The container falls back to SQLite on an ephemeral disk, so saves and settings are lost whenever the host restarts or sleeps. Browsers still keep a local `localStorage` save.

1. Create a free project at [neon.tech](https://neon.tech) (or Supabase).
2. Copy the connection string. It looks like `postgresql://user:password@ep-xxx.region.aws.neon.tech/neondb?sslmode=require`.
3. Keep `?sslmode=require`. Both `postgres://` and `postgresql://` URLs are accepted; the app normalizes them for psycopg.
4. Tables are created automatically at startup (`Base.metadata.create_all`).

## 2. Hugging Face Spaces (recommended)

1. Create a Space: **New Space → Docker → Blank**.
2. Push this repository to the Space (or connect its GitHub repo).
3. Make the Space card the root README. Copy `deploy/huggingface/README.md` over `README.md` in the Space, or merge its YAML front matter into the existing README. It sets:
   ```yaml
   sdk: docker
   app_port: 8000
   ```
4. In **Settings → Variables and secrets**, add a secret `DATABASE_URL` with the Neon URL. `LOCAL_MODE=0` and an empty `CORS_ORIGINS` are the defaults; set them explicitly if you prefer.
5. Rebuild the Space. It serves at `https://<your-username>-<space-name>.hf.space`.

Free Spaces sleep after roughly 48 hours without visitors; the next visit wakes the container.

## 3. Render (alternative)

1. Push the repository to GitHub.
2. In Render: **New → Blueprint**, select the repo. `render.yaml` is detected.
3. When prompted, set `DATABASE_URL` to the Neon URL (it is marked `sync: false`, so it is never committed).
4. Deploy. The service serves at `https://<service-name>.onrender.com`.

Render sets `PORT`; the Dockerfile binds `${PORT:-8000}`, so no port configuration is required. Free services sleep after 15 minutes without traffic and take about a minute to wake.

## Hosted behavior

- `LOCAL_MODE=0` disables `/api/stt` (the optional Intel OpenVINO speech path). Browser speech stays available and needs HTTPS, which both hosts provide.
- Same-origin serving means `CORS_ORIGINS` can stay empty.
- The 38 MB `nn-5af11540bbfe.nnue` is served by the container on first engine load; static hosts with a 25 MiB per-file cap reject it.
- The database stores an anonymous device record (random UUID), games, moves, and preferences. Audio clips are never stored.

## Verify a deployment

```powershell
Invoke-WebRequest https://<host>/api/health      # {"status":"ok","app":"Chess Game"}
Invoke-WebRequest https://<host>/api/capabilities # openvino_stt: false
```

Then open the site, press **F**, then **J** to hear the current announcement.

## Local container check

```powershell
docker compose up --build
```

Open `http://localhost:8000`. Compose keeps the 8000 port mapping and sets `LOCAL_MODE=0`.
