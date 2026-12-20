#!/usr/bin/env python3
"""Validate mv_work/manifest.json before delivery.

Checks:
  * contiguous start_frame / frame counts and total_frames
  * required per-shot fields
  * video source_outpoint does not exceed actual clip duration (ffprobe)
  * referenced audio_source files exist and are not shorter than needed
  * optional output file existence and frame count (--output)

Usage:
  python validate_manifest.py ./mv_work/manifest.json --output ./final_mv.mp4
"""
import argparse
import json
import os
import subprocess
import sys


def ffprobe_duration(path):
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path], text=True).strip()
        return float(out)
    except Exception:
        return None


def ffprobe_frames(path):
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
            "-show_entries", "stream=nb_read_frames", "-of", "default=noprint_wrappers=1:nokey=1", path], text=True).strip()
        return int(out)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description="Validate MV manifest.")
    ap.add_argument("manifest")
    ap.add_argument("--output", help="final MP4 to check frame count")
    args = ap.parse_args()

    with open(args.manifest, encoding="utf-8") as f:
        m = json.load(f)
    errors, warnings = [], []
    for key in ("fps", "width", "height", "total_frames", "duration_seconds", "shots"):
        if key not in m:
            errors.append(f"missing top-level field: {key}")
    shots = m.get("shots", [])
    last = 0
    for s in shots:
        sid = s.get("id", "?")
        for key in ("id", "kind", "start_frame", "frames", "audio_source"):
            if key not in s:
                errors.append(f"{sid}: missing {key}")
        if s.get("start_frame") != last:
            errors.append(f"{sid}: start_frame {s.get('start_frame')} != expected {last}")
        if s.get("frames", 0) <= 0:
            errors.append(f"{sid}: non-positive frames")
        last = s.get("start_frame", last) + s.get("frames", 0)
        if s.get("kind") == "video":
            src = s.get("source_file", "")
            if not os.path.exists(src):
                warnings.append(f"{sid}: source clip not found at {src}")
            else:
                dur = ffprobe_duration(src)
                if dur is not None and s.get("source_outpoint", 0) > dur + 0.06:
                    errors.append(f"{sid}: outpoint {s.get('source_outpoint')} > clip duration {dur:.3f}")
            asrc = s.get("audio_source")
            if asrc:
                if not os.path.exists(asrc):
                    errors.append(f"{sid}: audio source missing: {asrc}")
                else:
                    need = s.get("source_outpoint", 0) - s.get("source_inpoint", 0) + 0.05
                    adur = ffprobe_duration(asrc)
                    if adur is not None and adur + 0.05 < s.get("source_outpoint", 0):
                        errors.append(f"{sid}: audio shorter ({adur:.2f}s) than outpoint {s.get('source_outpoint')}")
    if last != m.get("total_frames"):
        errors.append(f"frame sum {last} != total_frames {m.get('total_frames')}")
    if m.get("total_frames") and m.get("fps"):
        expect = m["total_frames"] / m["fps"]
        if abs(expect - m.get("duration_seconds", 0)) > 0.01:
            errors.append(f"duration mismatch: {m.get('duration_seconds')} vs {expect:.6f}")

    if args.output:
        if not os.path.exists(args.output):
            errors.append(f"output not found: {args.output}")
        else:
            nf = ffprobe_frames(args.output)
            if nf != m.get("total_frames"):
                errors.append(f"output frames {nf} != {m.get('total_frames')}")
            print(f"output: {args.output} | {ffprobe_duration(args.output):.3f}s | {nf} frames")

    print(f"shots: {len(shots)} | frames: {last} | warnings: {len(warnings)} | errors: {len(errors)}")
    for w in warnings:
        print("  WARN:", w)
    for e in errors:
        print("  ERROR:", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
