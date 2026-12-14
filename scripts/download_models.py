"""Export a small English Whisper model to OpenVINO IR for local speech."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="openai/whisper-tiny", help="Hugging Face Whisper model id")
    parser.add_argument("--output", type=Path, default=ROOT / "models" / "whisper-tiny-ov")
    parser.add_argument("--int8", action="store_true", help="Export weight-only INT8 (smaller, may affect recognition accuracy)")
    args = parser.parse_args()
    cli = shutil.which("optimum-cli")
    if not cli:
        print("Install the optional model tools first: python -m pip install -r backend/requirements-models.txt", file=sys.stderr)
        return 2
    if args.output.exists() and any(args.output.iterdir()):
        print(f"Output folder is not empty: {args.output}. Choose another --output path or move it first.", file=sys.stderr)
        return 2
    args.output.mkdir(parents=True, exist_ok=True)
    cmd = [cli, "export", "openvino", "--model", args.model, "--task", "automatic-speech-recognition"]
    if args.int8:
        cmd += ["--weight-format", "int8"]
    cmd.append(str(args.output))
    print("Downloading and converting the Whisper model. This requires an Internet connection and several gigabytes of temporary disk space.")
    return subprocess.call(cmd, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
