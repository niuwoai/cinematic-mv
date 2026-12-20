#!/usr/bin/env python3
"""Build labeled contact sheets from fetch_photos.py output for visual review.

Usage:
  python photo_sheets.py --raw ./photos/raw --out ./photos/sheets --slug yammie
  python photo_sheets.py --raw ./photos/raw --out ./photos/sheets --all
"""
import argparse
import json
import os
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(size=22):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(description="Labeled photo candidate contact sheets.")
    ap.add_argument("--raw", required=True, help="directory containing photos + meta.json")
    ap.add_argument("--out", required=True, help="output directory for sheets")
    ap.add_argument("--meta", help="meta JSON path (default <raw>/meta.json)")
    ap.add_argument("--slug", action="append", help="group slug; repeatable")
    ap.add_argument("--all", action="store_true", help="all slugs in meta.json")
    ap.add_argument("--per-sheet", type=int, default=16)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--cell", type=int, default=320)
    args = ap.parse_args()

    raw_dir = os.path.abspath(args.raw)
    meta_path = args.meta or os.path.join(raw_dir, "meta.json")
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)

    slugs = args.slug or (sorted({v["slug"] for v in meta.values()}) if args.all else [])
    if not slugs:
        ap.error("provide --slug or --all")
    font = load_font(22)

    for slug in slugs:
        files = sorted([k for k, v in meta.items() if v.get("slug") == slug])
        if not files:
            print("no images for", slug)
            continue
        for j in range(0, len(files), args.per_sheet):
            chunk = files[j:j + args.per_sheet]
            rows = (len(chunk) + args.cols - 1) // args.cols
            canvas = Image.new("RGB", (args.cols * args.cell, rows * (args.cell + 30)), (20, 20, 20))
            d = ImageDraw.Draw(canvas)
            for i, fn in enumerate(chunk):
                p = os.path.join(raw_dir, fn)
                try:
                    im = Image.open(p).convert("RGB")
                except Exception:
                    continue
                im.thumbnail((args.cell - 8, args.cell - 8))
                x = (i % args.cols) * args.cell + (args.cell - im.width) // 2
                y = (i // args.cols) * (args.cell + 30) + 28
                canvas.paste(im, (x, y))
                title_line = fn.replace(".jpg", "")
                if meta[fn].get("width"):
                    title_line += f" {meta[fn]['width']}x{meta[fn]['height']}"
                d.text(((i % args.cols) * args.cell + 6, (i // args.cols) * (args.cell + 30) + 2),
                       title_line, fill=(255, 230, 120), font=font)
            out = os.path.join(out_dir, f"{slug}_{j // args.per_sheet + 1}.jpg")
            canvas.save(out, quality=85)
            print("wrote", out)


if __name__ == "__main__":
    main()
