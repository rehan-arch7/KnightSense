---
title: Chess Game
emoji: ♟️
colorFrom: green
colorTo: blue
sdk: docker
app_port: 8000
pinned: false
short_description: Audio-first accessible chess for blind and sighted players
---

# Chess Game

An audio-first chess game designed so blind, low-vision, and sighted players can play together. It runs as a browser app, needs no account, and keeps the board playable when the API is offline.

This Space runs the full stack from the repository at the root of this Space: FastAPI serves the built Vite app and `/api` from one container.

- Press **F** for the next menu option, **J** to repeat the announcement, **F + J** together to select.
- Set `DATABASE_URL` (e.g. a Neon Postgres URL) in **Settings → Variables and secrets** to keep saved games across restarts. Without it the container uses SQLite on an ephemeral disk.
- Browser speech and the microphone need HTTPS, which Spaces provides. Local OpenVINO speech is disabled in hosted mode by design.
