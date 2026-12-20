#!/usr/bin/env python3
"""Sample evenly spaced frames from a final video into a labeled overview sheet.

Usage:
  python final_sheet.py final.mp4 overview.jpg --start 1 --end 218 --step 5.5 --cols 5
"""
import argparse
import os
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
    ap = argparse.ArgumentParser(description="Final video overview contact sheet.")
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--step", type=float, default=5.5)
    ap.add_argument("--cols", type=int, default=5)
    args = ap.parse_args()

    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", args.video], text=True).strip())
    end = args.end if args.end is not None else dur - 0.05
    tmp = "/tmp/final_sheet_frames"
    os.makedirs(tmp, exist_ok=True)
    imgs = []
    t = args.start
    i = 0
    while t < end:
        p = os.path.join(tmp, f"f{i:03d}.png")
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}",
            "-i", args.video, "-frames:v", "1", "-vf", "scale=260:462", p], check=False)
        if os.path.exists(p):
            imgs.append((t, p))
        t += args.step
        i += 1
    if not imgs:
        raise SystemExit("no frames")
    rows = (len(imgs) + args.cols - 1) // args.cols
    font = load_font(16)
    sheet = Image.new("RGB", (args.cols * 260, rows * 486), (14, 14, 14))
    d = ImageDraw.Draw(sheet)
    for idx, (t, p) in enumerate(imgs):
        im = Image.open(p)
        x = (idx % args.cols) * 260
        y = (idx // args.cols) * 486
        sheet.paste(im, (x, y + 24))
        d.text((x + 4, y + 3), fmt(t), fill=(255, 225, 110), font=font)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    sheet.save(args.out, quality=86)
    print("wrote", args.out, len(imgs), "frames")


if __name__ == "__main__":
    main()
