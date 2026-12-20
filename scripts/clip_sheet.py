#!/usr/bin/env python3
"""Build a timestamped overview contact sheet for each downloaded clip.

Usage:
  python clip_sheet.py --out ./clips/sheets ./clips/*.mp4
  python clip_sheet.py --out ./clips/sheets --frames 24 --cols 6 clip.mp4
"""
import argparse
import glob
import os
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFont


def load_font(size=16):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def probe_duration(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path], text=True).strip()
    return float(out)


def fmt(t):
    return f"{int(t) // 60}:{t % 60:04.1f}"


def make_sheet(path, out_dir, n=24, cols=6, cell_w=240, cell_h=136, tmp_root="/tmp/clip_sheet_frames"):
    name = os.path.splitext(os.path.basename(path))[0]
    dur = probe_duration(path)
    interval = max(dur / n, 0.25)
    tmp = os.path.join(tmp_root, name)
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path,
        "-vf", f"fps=1/{interval:.4f},scale={cell_w}:{cell_h}:force_original_aspect_ratio=decrease,"
               f"pad={cell_w}:{cell_h}:(ow-iw)/2:(oh-ih)/2",
        "-q:v", "4", os.path.join(tmp, "%03d.jpg")], check=True)
    files = sorted(glob.glob(os.path.join(tmp, "*.jpg")))
    font = load_font(16)
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * (cell_h + 22)), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(f)
        x = (i % cols) * cell_w
        y = (i // cols) * (cell_h + 22)
        sheet.paste(im, (x, y + 20))
        d.text((x + 4, y + 2), f"{fmt(i * interval)}", fill=(255, 225, 110), font=font)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, name + ".jpg")
    sheet.save(out, quality=86)
    print(f"{name}: dur={dur:.1f}s interval={interval:.1f}s -> {out}")


def main():
    ap = argparse.ArgumentParser(description="Timestamped overview sheets for clips.")
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--out", default="./clips/sheets")
    ap.add_argument("--frames", type=int, default=24)
    ap.add_argument("--cols", type=int, default=6)
    args = ap.parse_args()
    for p in args.clips:
        try:
            make_sheet(p, args.out, n=args.frames, cols=args.cols)
        except Exception as exc:
            print("FAIL", p, exc)


if __name__ == "__main__":
    main()
