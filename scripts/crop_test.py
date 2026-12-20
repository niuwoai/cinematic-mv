#!/usr/bin/env python3
"""Preview 9:16 center crops (and optional subtitle-trimmed crops) for a clip.

Each --point is TIME[:FOCUS_X][,TIME...]; FOCUS_X is 0..1 of source width and
controls a horizontal crop centered on the subject.  The right-hand preview of
each pair trims the bottom --trim fraction of the source (useful to remove
burned-in subtitles, at the cost of upscaling more).

Usage:
  python crop_test.py clip.mp4 --out ./crop_tests \
      --points 130:0.36 135:0.50 138:0.70 --trim 0.15
"""
import argparse
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont


def load_font(size=15):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def probe_w_h(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=p=0", path], text=True).strip()
    w, h = out.split(",")
    return int(w), int(h)


def crop_expr(W, H, focus, trim):
    if trim > 0:
        ch = int(round(H * (1 - trim) / 2)) * 2
    else:
        ch = H if H % 2 == 0 else H - 1
    cw = 2 * int(round(ch * 9 / 32))
    if cw > W:
        cw = W - (W % 2)
        ch = min(ch, 2 * int(round(cw * 16 / 18)))
    x = int(round(focus * W - cw / 2))
    x = max(0, min(W - cw, x))
    return cw, ch, x, 0


def main():
    ap = argparse.ArgumentParser(description="Vertical crop preview sheet.")
    ap.add_argument("clip")
    ap.add_argument("--out", default="./crop_tests")
    ap.add_argument("--points", nargs="+", required=True, help="TIME[:FOCUS] ... e.g. 12.5:0.5")
    ap.add_argument("--trim", type=float, default=0.15, help="bottom fraction trimmed in variant B")
    ap.add_argument("--cell", type=int, default=270)
    args = ap.parse_args()

    W, H = probe_w_h(args.clip)
    name = os.path.splitext(os.path.basename(args.clip))[0]
    os.makedirs(args.out, exist_ok=True)
    tmp = f"/tmp/crop_test_{name}"
    os.makedirs(tmp, exist_ok=True)
    points = []
    for token in args.points:
        for part in token.split(","):
            if not part.strip():
                continue
            if ":" in part:
                t_s, f_s = part.split(":", 1)
                t, fx = float(t_s), float(f_s)
            else:
                t, fx = float(part), 0.5
            points.append((t, fx))

    cells = []
    cell_h = int(args.cell * 16 / 9)
    for idx, (t, fx) in enumerate(points):
        for label, trim in (("center", 0.0), (f"trim{int(args.trim * 100)}", args.trim)):
            cw, ch, x, y = crop_expr(W, H, fx, trim)
            out = os.path.join(tmp, f"{idx}_{label}.png")
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}",
                "-i", args.clip, "-frames:v", "1",
                "-vf", f"crop={cw}:{ch}:{x}:{y},scale={args.cell}:{cell_h}",
                out], check=False)
            if os.path.exists(out):
                cells.append((f"{name} @{t}s fx={fx} {label}", out))

    if not cells:
        raise SystemExit("no frames extracted")
    cols = 4
    rows = (len(cells) + cols - 1) // cols
    font = load_font(14)
    sheet = Image.new("RGB", (cols * args.cell, rows * (cell_h + 24)), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    for i, (lab, p) in enumerate(cells):
        im = Image.open(p).convert("RGB")
        x = (i % cols) * args.cell
        y = (i // cols) * (cell_h + 24)
        sheet.paste(im, (x, y + 22))
        d.text((x + 4, y + 2), lab, fill=(255, 225, 110), font=font)
    out = os.path.join(args.out, f"{name}_crop_test.jpg")
    sheet.save(out, quality=86)
    print("wrote", out, len(cells))


if __name__ == "__main__":
    main()
