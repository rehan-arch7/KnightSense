"""Chess Game's small persistence and optional local speech API."""
from __future__ import annotations

import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


APP_NAME = os.getenv("APP_NAME", "Chess Game")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./chess_game.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
Session = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Game(Base):
    __tablename__ = "games"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    device_id: Mapped[str] = mapped_column(String(36), index=True)
    mode: Mapped[str] = mapped_column(String(12), default="ai")
    difficulty: Mapped[str] = mapped_column(String(12), default="Medium")
    side: Mapped[str] = mapped_column(String(1), default="w")
    fen: Mapped[str] = mapped_column(Text)
    pgn: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(12), default="playing")
    result: Mapped[str | None] = mapped_column(String(120), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)


class Move(Base):
    __tablename__ = "moves"
    __table_args__ = (UniqueConstraint("game_id", "ply", name="uq_game_move_ply"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    game_id: Mapped[str] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"), index=True)
    ply: Mapped[int] = mapped_column(Integer)
    san: Mapped[str] = mapped_column(String(16))
    uci: Mapped[str] = mapped_column(String(8))
    source: Mapped[str] = mapped_column(String(12), default="voice")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Preference(Base):
    __tablename__ = "settings"
    device_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    speech_rate: Mapped[float] = mapped_column(default=0.95)
    volume: Mapped[float] = mapped_column(default=1.0)
    theme: Mapped[str] = mapped_column(String(16), default="system")
    narration: Mapped[bool] = mapped_column(default=True)
    stt_mode: Mapped[str] = mapped_column(String(16), default="auto")
    high_contrast: Mapped[bool] = mapped_column(default=False)
    screen_reader: Mapped[bool] = mapped_column(default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(engine)


class GamePayload(BaseModel):
    fen: str
    pgn: str = ""
    mode: str = Field(default="ai", pattern="^(ai|pvp)$")
    difficulty: str = Field(default="Medium", pattern="^(Easy|Medium|Hard)$")
    side: str = Field(default="w", pattern="^[wb]$")
    status: str = Field(default="playing", pattern="^(playing|over|stopped)$")
    result: str | None = None


class SettingsPayload(BaseModel):
    speech_rate: float = Field(default=.95, ge=.7, le=1.3)
    volume: float = Field(default=1, ge=0, le=1)
    theme: str = Field(default="system", pattern="^(system|light|dark)$")
    narration: bool = True
    stt_mode: str = Field(default="auto", pattern="^(auto|browser|openvino)$")
    high_contrast: bool = False
    screen_reader: bool = False


class MovePayload(BaseModel):
    ply: int = Field(ge=1)
    san: str = Field(min_length=1, max_length=16)
    uci: str = Field(min_length=4, max_length=8)
    source: str = Field(default="voice", pattern="^(voice|mouse|engine)$")


app = FastAPI(title=APP_NAME, version="1.0.0")
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "PUT", "OPTIONS"], allow_headers=["Content-Type", "X-Device-ID"], allow_credentials=False)


def device(value: str | None) -> str:
    if not value:
        raise HTTPException(400, "X-Device-ID is required")
    try:
        return str(UUID(value))
    except ValueError as exc:
        raise HTTPException(400, "X-Device-ID must be a UUID") from exc


@app.get("/api/health")
def health() -> dict[str, str]:
    with engine.connect() as conn:
        conn.exec_driver_sql("SELECT 1")
    return {"status": "ok", "app": APP_NAME}


@app.get("/api/capabilities")
def capabilities() -> dict[str, Any]:
    model = Path(os.getenv("OPENVINO_MODEL_PATH", "models/whisper-tiny-ov"))
    local_mode = os.getenv("LOCAL_MODE", "0").lower() in {"1", "true", "yes"}
    return {"api": True, "openvino_stt": local_mode and _openvino_available() and model.exists(), "stt_local_only": local_mode, "stt_device": os.getenv("OPENVINO_DEVICE", "AUTO")}


@app.post("/api/games", status_code=201)
def create_game(payload: GamePayload, x_device_id: str | None = Header(default=None)) -> dict[str, Any]:
    device_id = device(x_device_id)
    with Session.begin() as db:
        row = Game(device_id=device_id, **payload.model_dump(), updated_at=datetime.now(timezone.utc))
        db.add(row)
        db.flush()
        return game_dict(row)


@app.put("/api/games/latest")
def save_latest(payload: GamePayload, x_device_id: str | None = Header(default=None)) -> dict[str, Any]:
    device_id = device(x_device_id)
    with Session.begin() as db:
        row = db.scalar(select(Game).where(Game.device_id == device_id).order_by(Game.updated_at.desc()).limit(1))
        if row is None:
            row = Game(device_id=device_id, **payload.model_dump())
            db.add(row)
        else:
            for field, value in payload.model_dump().items():
                setattr(row, field, value)
            row.updated_at = datetime.now(timezone.utc)
        db.flush()
        return game_dict(row)


@app.get("/api/games/latest")
def latest_game(x_device_id: str | None = Header(default=None)) -> dict[str, Any] | None:
    device_id = device(x_device_id)
    with Session() as db:
        row = db.scalar(select(Game).where(Game.device_id == device_id, Game.status == "playing").order_by(Game.updated_at.desc()).limit(1))
        return game_dict(row) if row else None


@app.put("/api/games/{game_id}")
def update_game(game_id: str, payload: GamePayload, x_device_id: str | None = Header(default=None)) -> dict[str, Any]:
    device_id = device(x_device_id)
    with Session.begin() as db:
        row = db.get(Game, game_id)
        if row is None or row.device_id != device_id:
            raise HTTPException(404, "Game not found")
        for field, value in payload.model_dump().items():
            setattr(row, field, value)
        row.updated_at = datetime.now(timezone.utc)
        return game_dict(row)


@app.post("/api/games/latest/moves", status_code=201)
def add_latest_move(payload: MovePayload, x_device_id: str | None = Header(default=None)) -> dict[str, Any]:
    device_id = device(x_device_id)
    with Session.begin() as db:
        game = db.scalar(select(Game).where(Game.device_id == device_id).order_by(Game.updated_at.desc()).limit(1))
        if game is None:
            raise HTTPException(404, "There is no active game to attach this move to")
        move = db.scalar(select(Move).where(Move.game_id == game.id, Move.ply == payload.ply))
        if move is None:
            move = Move(game_id=game.id, **payload.model_dump())
            db.add(move)
        else:
            for key, value in payload.model_dump().items():
                setattr(move, key, value)
        db.flush()
        return {"id": move.id, **payload.model_dump()}


@app.post("/api/games/{game_id}/moves", status_code=201)
def add_move(game_id: str, payload: MovePayload, x_device_id: str | None = Header(default=None)) -> dict[str, Any]:
    device_id = device(x_device_id)
    with Session.begin() as db:
        row = db.get(Game, game_id)
        if row is None or row.device_id != device_id:
            raise HTTPException(404, "Game not found")
        move = db.scalar(select(Move).where(Move.game_id == game_id, Move.ply == payload.ply))
        if move is None:
            move = Move(game_id=game_id, **payload.model_dump())
            db.add(move)
        else:
            for key, value in payload.model_dump().items():
                setattr(move, key, value)
        db.flush()
        return {"id": move.id, **payload.model_dump()}


@app.get("/api/settings/{device_id}")
def get_settings(device_id: str, x_device_id: str | None = Header(default=None)) -> dict[str, Any]:
    if device(device_id) != device(x_device_id):
        raise HTTPException(403, "Device mismatch")
    with Session() as db:
        row = db.get(Preference, device_id)
        return settings_dict(row) if row else {"speech_rate": .95, "volume": 1.0, "theme": "system", "narration": True, "stt_mode": "auto", "high_contrast": False, "screen_reader": False}


@app.put("/api/settings/{device_id}")
def put_settings(device_id: str, payload: SettingsPayload, x_device_id: str | None = Header(default=None)) -> dict[str, Any]:
    if device(device_id) != device(x_device_id):
        raise HTTPException(403, "Device mismatch")
    with Session.begin() as db:
        row = db.get(Preference, device_id)
        if row is None:
            row = Preference(device_id=device_id)
            db.add(row)
        for field, value in payload.model_dump().items():
            setattr(row, field, value)
        row.updated_at = datetime.now(timezone.utc)
        db.flush()
        return settings_dict(row)


@app.post("/api/stt")
async def transcribe(request: Request, x_device_id: str | None = Header(default=None)) -> dict[str, Any]:
    device(x_device_id)
    if os.getenv("LOCAL_MODE", "0").lower() not in {"1", "true", "yes"}:
        raise HTTPException(403, "On-device speech recognition is disabled on this hosted server")
    if not _openvino_available():
        raise HTTPException(503, "OpenVINO GenAI is not installed")
    body = await request.body()
    if len(body) > 8 * 1024 * 1024:
        raise HTTPException(413, "Audio clip is too large")
    if not body.startswith(b"RIFF") or b"WAVE" not in body[:16]:
        raise HTTPException(415, "Send mono PCM WAV audio")
    import numpy as np
    import openvino_genai as ov_genai
    model = Path(os.getenv("OPENVINO_MODEL_PATH", "models/whisper-tiny-ov"))
    if not model.exists():
        raise HTTPException(503, "OpenVINO Whisper model is missing")
    pipeline = _get_whisper_pipeline(ov_genai, model)
    audio, sample_rate = _read_pcm_wav(body, np)
    started = time.perf_counter()
    result = pipeline.generate(audio.tolist(), language="<|en|>", task="transcribe", max_new_tokens=100)
    return {"text": str(result).strip(), "latency_ms": round((time.perf_counter() - started) * 1000), "device": os.getenv("OPENVINO_DEVICE", "AUTO")}


def game_dict(row: Game) -> dict[str, Any]:
    return {"id": row.id, "fen": row.fen, "pgn": row.pgn, "mode": row.mode, "difficulty": row.difficulty, "side": row.side, "status": row.status, "result": row.result, "updated_at": row.updated_at.isoformat() if row.updated_at else None}


def settings_dict(row: Preference) -> dict[str, Any]:
    return {"speech_rate": row.speech_rate, "volume": row.volume, "theme": row.theme, "narration": row.narration, "stt_mode": row.stt_mode, "high_contrast": row.high_contrast, "screen_reader": row.screen_reader}


def _openvino_available() -> bool:
    try:
        import openvino_genai  # noqa: F401
        return True
    except ImportError:
        return False


_pipeline = None
_pipeline_path = None


def _get_whisper_pipeline(ov_genai: Any, model: Path) -> Any:
    global _pipeline, _pipeline_path
    if _pipeline is None or _pipeline_path != str(model.resolve()):
        _pipeline = ov_genai.WhisperPipeline(str(model), os.getenv("OPENVINO_DEVICE", "AUTO"))
        _pipeline_path = str(model.resolve())
    return _pipeline


def _read_pcm_wav(body: bytes, np: Any) -> tuple[Any, int]:
    import wave
    with tempfile.NamedTemporaryFile(suffix=".wav") as temp:
        temp.write(body)
        temp.flush()
        with wave.open(temp.name, "rb") as wav:
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
                raise HTTPException(415, "Audio must be 16-bit mono PCM")
            rate = wav.getframerate()
            samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
            return samples, rate


STATIC = Path(__file__).resolve().parents[2] / "frontend-dist"
if STATIC.exists():
    app.mount("/assets", StaticFiles(directory=STATIC / "assets"), name="assets")
    app.mount("/stockfish", StaticFiles(directory=STATIC / "stockfish"), name="stockfish")

    @app.get("/{path:path}")
    def frontend(path: str) -> Response:
        candidate = (STATIC / path).resolve()
        if STATIC.resolve() not in candidate.parents or not candidate.is_file():
            candidate = STATIC / "index.html"
        return FileResponse(candidate)
