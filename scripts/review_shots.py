#!/usr/bin/env python3
"""Start / middle / end frame review for rendered shot files.

Usage:
  python review_shots.py --dir ./mv/shots --out ./check.jpg c1a c2b c3c
  python review_shots.py --dir ./mv/shots --out ./check.jpg --all
"""
import argparse
import glob
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont


def load_font(size=14):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(description="Review start/mid/end of shots.")
    ap.add_argument("--dir", required=True, help="shot directory")
    ap.add_argument("--out", required=True, help="output sheet jpg")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("ids", nargs="*", help="shot ids; use --all for every file")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    if args.all:
        matches = sorted(glob.glob(os.path.join(args.dir, "*.mp4")))
    else:
        matches = []
        for sid in args.ids:
            m = glob.glob(os.path.join(args.dir, f"*_{sid}.mp4"))
            if not m:
                print("missing", sid)
            else:
                matches.append(m[0])
    if not matches:
        raise SystemExit("no shots found")

    tmp = "/tmp/review_shots_frames"
    os.makedirs(tmp, exist_ok=True)
    cells = []
    for p in matches:
        sid = os.path.splitext(os.path.basename(p))[0].split("_", 1)[-1]
        dur = float(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", p], text=True).strip())
        for label, frac in (("S", 0.05), ("M", 0.5), ("E", 0.95)):
            t = max(0.0, min(dur - 0.05, dur * frac))
            fp = os.path.join(tmp, f"{sid}_{label}.png")
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}",
                "-i", p, "-frames:v", "1", "-vf", "scale=216:384", fp], check=False)
            if os.path.exists(fp):
                cells.append((f"{sid} {label} {t:.1f}s", fp))

    cols = args.cols
    rows = (len(cells) + cols - 1) // cols
    font = load_font(14)
    sheet = Image.new("RGB", (cols * 216, rows * 406), (14, 14, 14))
    d = ImageDraw.Draw(sheet)
    for i, (lab, fp) in enumerate(cells):
        im = Image.open(fp)
        x = (i % cols) * 216
        y = (i // cols) * 406
        d.text((x + 3, y + 3), lab, fill=(255, 225, 110), font=font)
        sheet.paste(im, (x, y + 20))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    sheet.save(args.out, quality=86)
    print("wrote", args.out, len(cells))


if __name__ == "__main__":
    main()
