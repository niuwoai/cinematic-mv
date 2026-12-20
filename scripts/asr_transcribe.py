#!/usr/bin/env python3
"""Local speech-to-text with word/segment timestamps (faster-whisper).

Use this to verify movie dialogue boundaries before cutting a classic scene:
never guess timestamps, and never truncate a famous line. Runs fully offline
after the model is downloaded once (HuggingFace cache).

Setup (a Python 3.12 venv is safest; ctranslate2 wheels lag newest CPython):
  python3.12 -m venv /tmp/asr
  /tmp/asr/bin/pip install faster-whisper numpy
  /tmp/asr/bin/python asr_transcribe.py clip.mp4 --model small --words

ffmpeg is used to extract 16 kHz mono PCM before transcribing, which avoids
PyAV version mismatches in some faster-whisper installs.
"""
import argparse
import os
import subprocess
import sys
import tempfile
import wave


def load_audio(path, tmp_dir):
    import numpy as np
    wav = os.path.join(tmp_dir, "audio16k.wav")
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path,
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav], check=True)
    with wave.open(wav, "rb") as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return data


def main():
    ap = argparse.ArgumentParser(description="Local ASR with timestamps for dialogue verification.")
    ap.add_argument("input", help="audio or video file")
    ap.add_argument("--model", default="small", help="faster-whisper model size (tiny/base/small/medium/large-v3)")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--words", action="store_true", help="print per-word timestamps")
    ap.add_argument("--model-dir", default="/tmp/asr_models", help="model cache directory")
    ap.add_argument("--start", type=float, help="optional start offset (seconds) for labeling")
    args = ap.parse_args()
    from faster_whisper import WhisperModel

    with tempfile.TemporaryDirectory() as td:
        audio = load_audio(args.input, td)
    model = WhisperModel(args.model, device="cpu", compute_type="int8", download_root=args.model_dir)
    segments, _info = model.transcribe(
        audio, language=args.language, word_timestamps=args.words,
        vad_filter=False, beam_size=3)
    offset = args.start or 0.0
    for seg in segments:
        print(f"[{seg.start + offset:7.2f} - {seg.end + offset:7.2f}] {seg.text.strip()}")
        if args.words and seg.words:
            for w in seg.words:
                print(f"    {w.start + offset:7.2f}-{w.end + offset:7.2f}  {w.word}")


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as exc:
        print("Missing dependency:", exc, "\nInstall faster-whisper + numpy in a py3.12 venv (see docstring).", file=sys.stderr)
        sys.exit(2)
