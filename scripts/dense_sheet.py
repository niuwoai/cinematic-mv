#!/usr/bin/env python3
"""Dense timestamped contact sheet for a time range of one clip.

Use this to find exact cut points before putting a shot in the edits list.

Usage:
  python dense_sheet.py clip.mp4 145.5 148.5 0.25 --out ./sheets --cols 5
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


def fmt(t):
    return f"{int(t) // 60}:{t % 60:04.1f}"


def main():
    ap = argparse.ArgumentParser(description="Dense contact sheet for a clip range.")
    ap.add_argument("clip")
    ap.add_argument("start", type=float)
    ap.add_argument("end", type=float)
    ap.add_argument("step", type=float)
    ap.add_argument("--out", default="./dense")
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--cell", type=int, default=260)
    args = ap.parse_args()

    name = os.path.splitext(os.path.basename(args.clip))[0]
    tmp = f"/tmp/dense_sheet_{name}_{args.start}_{args.end}"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    t = args.start
    i = 0
    while t < args.end:
        out = os.path.join(tmp, f"{i:03d}.jpg")
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}",
            "-i", args.clip, "-frames:v", "1",
            "-vf", f"scale={args.cell}:-2", "-q:v", "4", out], check=False)
        t += args.step
        i += 1
    files = sorted(glob.glob(os.path.join(tmp, "*.jpg")))
    if not files:
        raise SystemExit("no frames extracted")
    cell_w = args.cell
    cell_h = max(Image.open(files[0]).height, 100)
    rows = (len(files) + args.cols - 1) // args.cols
    font = load_font(16)
    sheet = Image.new("RGB", (args.cols * cell_w, rows * (cell_h + 24)), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for idx, f in enumerate(files):
        im = Image.open(f).convert("RGB")
        x = (idx % args.cols) * cell_w
        y = (idx // args.cols) * (cell_h + 24)
        sheet.paste(im, (x, y + 22))
        d.text((x + 4, y + 2), fmt(args.start + idx * args.step),
               fill=(255, 225, 110), font=font)
    os.makedirs(args.out, exist_ok=True)
    out = os.path.join(args.out, f"{name}_{int(args.start)}_{int(args.end)}.jpg")
    sheet.save(out, quality=85)
    print("wrote", out, len(files))


if __name__ == "__main__":
    main()
