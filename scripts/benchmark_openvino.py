"""Measure Whisper latency on OpenVINO CPU and GPU using a mono PCM WAV utterance."""
from __future__ import annotations

import argparse
import json
import time
import wave
from pathlib import Path

import numpy as np
import openvino_genai as ov_genai


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--model", default="models/whisper-tiny-ov", type=Path)
parser.add_argument("--audio", type=Path, help="16-bit mono PCM WAV recording; other sample rates are resampled")
parser.add_argument("--repeats", default=3, type=int)
args = parser.parse_args()
if args.repeats < 1:
    raise SystemExit("--repeats must be at least 1")
if not args.model.exists():
    raise SystemExit(f"Model folder not found: {args.model}. Run scripts/download_models.py first.")

if args.audio:
    with wave.open(str(args.audio), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or wav.getcomptype() != "NONE":
            raise SystemExit("Audio must be uncompressed 16-bit mono PCM WAV.")
        source_rate = wav.getframerate()
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    if source_rate != 16000:
        duration = len(samples) / source_rate
        old_times = np.arange(len(samples), dtype=np.float64) / source_rate
        new_times = np.arange(int(duration * 16000), dtype=np.float64) / 16000
        samples = np.interp(new_times, old_times, samples).astype(np.float32)
    if not len(samples):
        raise SystemExit("The WAV file contains no audio samples.")
    input_description = str(args.audio)
else:
    samples = np.zeros(16000, dtype=np.float32)
    input_description = "synthetic silence (provide --audio for a speech benchmark)"

audio = samples.tolist()
results = []
for device in ("CPU", "GPU"):
    try:
        pipeline = ov_genai.WhisperPipeline(str(args.model), device)
        pipeline.generate(audio, language="<|en|>", task="transcribe", max_new_tokens=100)
        timings = []
        recognized = ""
        for _ in range(args.repeats):
            started = time.perf_counter()
            recognized = str(pipeline.generate(audio, language="<|en|>", task="transcribe", max_new_tokens=100)).strip()
            timings.append(round((time.perf_counter() - started) * 1000))
        results.append({"device": device, "recognized_text": recognized, "latency_ms": timings, "median_ms": sorted(timings)[len(timings) // 2]})
    except Exception as exc:
        results.append({"device": device, "available": False, "error": str(exc)[:240]})
print(json.dumps({"model": str(args.model), "input": input_description, "sample_rate_hz": 16000, "duration_seconds": round(len(samples) / 16000, 2), "results": results}, indent=2))
