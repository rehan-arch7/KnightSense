# Chess Game

An audio-first chess game designed so blind, low-vision, and sighted players can play together. It runs as a browser app, has no account requirement, and keeps the board playable when the API is offline.

## Play locally

Requirements: Node.js 18+ and Python 3.11 or newer. The browser speech input works in Chrome and Edge; microphone access requires localhost or HTTPS.

```powershell
npm ci
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Start the API in one PowerShell window:

```powershell
cd backend
$env:LOCAL_MODE = "1"
$env:OPENVINO_MODEL_PATH = "../models/whisper-tiny-ov"
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Start the browser app in another window:

```powershell
npm run dev -- --host 127.0.0.1
```

Open `http://localhost:5173`. The API proxy forwards `/api` to port 8000. `start-local.bat` opens both local servers and launches Edge with the audio autoplay policy enabled. The first microphone use still needs the browser permission prompt.

The API defaults to SQLite. Set `DATABASE_URL` to a PostgreSQL URL to use PostgreSQL. `CORS_ORIGINS` is a comma-separated allowlist for a separately hosted frontend; keep it empty when the frontend is served by this API.

## How to play

- **F** moves to the next menu option. **J** repeats the current announcement. Press **F + J** together to choose. F opens the game menu while playing. F and J never move a chess piece.
- A first F or J press unlocks and repeats the spoken welcome. Browser autoplay rules may silence speech until that interaction.
- Select a piece and then one of its highlighted legal squares, or drag the piece. On a touch screen, tap the piece and destination.
- Choose Player vs computer or Player vs player. Computer levels are Easy, Medium and Hard; choose White, Black, or a random side.
- Turn on the microphone to use browser speech. Example: “knight to C3”, “horse B1 C3”, “castle kingside”, “where is my king”, “where is the opponent's queen”, “what is on E4”, “list pieces on rank 4” or “file C”, “which squares attack my king”, “am I in danger”, “what can my knight move”, “whose turn is it”, “pause”, “help”, or “resign”. In hot-seat mode, say “offer a draw”, confirm the offer, then let the other player say “accept draw” or “decline draw”. Speech moves are matched against the legal-move list; uncertain moves ask for confirmation.
- Voice narration and microphone input are separate controls. The game menu pauses input. Use Settings for speech speed, volume, text size, theme, contrast, screen-reader announcements, and the speech engine.
- Local autosave uses `localStorage`; if the API is reachable, the same latest position, PGN, mode, side, and difficulty are saved to the anonymous device record. Refresh to resume.

## Local Intel OpenVINO speech

Browser speech is the default and can require Internet, depending on the browser. To run Whisper on the laptop instead, install the optional dependencies into the same backend environment:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-openvino.txt
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-models.txt
.\backend\.venv\Scripts\python.exe scripts\download_models.py
```

Model conversion downloads Whisper Tiny from Hugging Face and writes OpenVINO IR files under `models/whisper-tiny-ov`. It needs an Internet connection for the initial download and several GB of temporary disk space. After conversion, set `OPENVINO_DEVICE` to `CPU`, `GPU`, or `AUTO`, restart the API, and choose **Local OpenVINO** (or **Automatic**) in Settings. Check `http://localhost:8000/api/capabilities`. The hosted Docker image disables `/api/stt`; it will not upload recorded audio for OpenVINO inference. Only the local backend accepts microphone audio for this path. Audio clips are processed in memory and are not stored; game moves and preferences are stored under a random device UUID.

To compare CPU and Iris Xe GPU latency:

```powershell
.\backend\.venv\Scripts\python.exe scripts\benchmark_openvino.py --model models\whisper-tiny-ov --audio recordings\knight-to-c3.wav
```

Use a short 16-bit mono PCM WAV recording; other sample rates are resampled to 16 kHz. The script warms up both devices, reports recognized text and per-utterance milliseconds, and reports device-specific errors without discarding the other result. Without `--audio`, it measures synthetic silence as a diagnostic rather than a speech benchmark.

## Run the complete stack in Docker

Docker Compose builds the static browser app, serves it with FastAPI, and starts PostgreSQL:

```powershell
docker compose up --build
```

Open `http://localhost:8000`. This hosted-style container uses browser speech by default. Before deploying the image to a public provider, set a strong database password, durable PostgreSQL storage, HTTPS, and `LOCAL_MODE=0`. Configure backups and provider secrets outside the repository. The container health endpoint is `/api/health`; the interactive API reference is `/docs`.

For a static host such as Netlify or Cloudflare Pages, run `npm run build`, publish `dist/`, set `VITE_API_BASE` to the HTTPS API origin plus `/api`, and set that frontend origin in the API's `CORS_ORIGINS`. The static game remains usable when the API is unavailable, with browser-local saves.

For free hosted deployment of the whole stack (Hugging Face Spaces or Render, plus Neon Postgres), see `docs/DEPLOY.md`. Note that Cloudflare Pages and Netlify's free plans reject the 38 MB Stockfish NNUE because of their 25 MiB per-file limit.

## Source layout

- `src/config.js`, `main.js`, `api.js`: app name/configuration, chess state, controls, speech, and offline-aware API client.
- `src/style.css`, `src/extra.css`: responsive high-contrast interface.
- `backend/app/main.py`: FastAPI endpoints, SQLite/PostgreSQL persistence, device settings, and the opt-in local transcription endpoint.
- `scripts/copy-engine.js`: copies the single-thread Stockfish JS, WASM, and NNUE files from the pinned npm package during install/build.
- `scripts/download_models.py`, `scripts/benchmark_openvino.py`: local speech model setup and CPU/GPU timing.
- `Dockerfile`, `docker-compose.yml`: one-origin static frontend/API and PostgreSQL deployment.

## Demo recording shot list

1. Load the game; demonstrate the welcome hint and tactile F/J/F+J controls.
2. Navigate menus and choose Player vs computer, difficulty, and side without using the mouse.
3. Play a spoken move, then let Stockfish reply. Show the narration and move list.
4. Open the game menu with F, toggle the microphone and narration separately, then resume.
5. Show a hot-seat game with one voice move and one mouse move; demonstrate promotion and an uncertain-move confirmation.
6. Ask where the king is and whether it is in check; show high contrast and screen-reader settings.
7. Refresh, resume the saved game, then demonstrate play with the API stopped.
8. On the Intel laptop, show OpenVINO selected, switch offline, run one move, and show CPU/GPU benchmark output.

## Third-party licenses

- [chess.js](https://github.com/jhlywa/chess.js) 1.4.0: BSD-2-Clause.
- [Stockfish.js](https://github.com/nmrugg/stockfish.js) 16.0.0: GPL-3.0; the npm package's license and engine/network files are included in production output. Keep its license notice with redistributed builds.
- [Vite](https://github.com/vitejs/vite) 6.4.6: MIT.

## Submission checks to complete on the target laptop

The implementation plan's final checks include microphone behavior on HTTPS and after a denied permission, keyboard chord timing on the actual F/J keys, phone layout, NVDA or Narrator, a complete check/castling/promotion/draw game, refresh resume with the API on and off, hosted CORS, and OpenVINO CPU/GPU latency. The hosted link, real-device accessibility review, and demo recording depend on the team's hosting account, hardware, microphone, and reviewer; they are not represented as completed by this source project.
