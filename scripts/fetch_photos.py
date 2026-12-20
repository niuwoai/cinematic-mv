#!/usr/bin/env python3
"""Find and download candidate reference photos from Chinese image search APIs.

Primary source: 360 Image Search JSON (https://image.so.com/j).  If it returns
nothing, falls back to parsing Bing Images HTML.  Each downloaded file is
recorded with its query, result title and source page in meta.json so you can
visually verify identity and keep provenance.

This only collects publicly indexed candidate images for review; it does not
grant reuse rights. Confirm licences with the rights holder or platform before
publishing.

Usage:
  python fetch_photos.py --out ./photos/raw \
      --group yammie "蓝洁瑛 年轻照片" "蓝洁瑛 大时代 剧照" "蓝洁瑛 晚年 照片" \
      --group ngmantat "吴孟达 年轻 剧照" "吴孟达 晚年 照片"

Then build labeled contact sheets:
  python photo_sheets.py --raw ./photos/raw --out ./photos/sheets --slug yammie
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def http_get(url, timeout=20, referer="https://image.so.com/"):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Referer": referer, "Accept": "*/*"})
    return urllib.request.urlopen(req, timeout=timeout).read()


def search_so(query, count=12):
    q = urllib.parse.quote(query)
    url = f"https://image.so.com/j?q={q}&sn=0&pn={count}"
    data = json.loads(http_get(url).decode("utf-8", "ignore"))
    out = []
    for it in data.get("list") or []:
        img = it.get("img") or it.get("thumb") or ""
        if not img.startswith("http"):
            continue
        try:
            w, h = int(it.get("width") or 0), int(it.get("height") or 0)
        except Exception:
            w = h = 0
        out.append({
            "img_url": img, "title": it.get("title", ""),
            "page": it.get("link", ""), "width": w, "height": h,
            "site": it.get("site", ""), "engine": "so",
        })
    return out


def search_bing(query, count=12):
    q = urllib.parse.quote(query)
    url = f"https://cn.bing.com/images/search?q={q}&form=HDRSC3&first=1"
    page = http_get(url, timeout=25, referer="https://cn.bing.com/").decode("utf-8", "ignore")
    out = []
    for raw in re.findall(r'class="iusc"[^>]*m="([^"]+)"', page):
        try:
            d = json.loads(html.unescape(raw))
        except Exception:
            continue
        img = d.get("murl") or ""
        if not img.startswith("http"):
            continue
        out.append({
            "img_url": img, "title": d.get("t", ""),
            "page": d.get("purl", "") or d.get("surl", ""),
            "width": 0, "height": 0, "site": "", "engine": "bing",
        })
        if len(out) >= count:
            break
    return out


def main():
    ap = argparse.ArgumentParser(description="Fetch candidate reference photos with metadata.")
    ap.add_argument("--out", required=True, help="directory for downloaded images")
    ap.add_argument("--meta", help="metadata JSON path (default <out>/meta.json)")
    ap.add_argument("--group", action="append", nargs="+", metavar="SLUG QUERY ...",
                    help="group slug followed by one or more search queries; repeatable")
    ap.add_argument("--per-query", type=int, default=7, help="max downloads per query")
    ap.add_argument("--min-width", type=int, default=350)
    ap.add_argument("--min-height", type=int, default=260)
    ap.add_argument("--engine", choices=["auto", "so", "bing"], default="auto")
    ap.add_argument("--delay", type=float, default=0.15)
    args = ap.parse_args()

    if not args.group:
        ap.error("at least one --group SLUG QUERY ... is required")
    os.makedirs(args.out, exist_ok=True)
    meta_path = args.meta or os.path.join(args.out, "meta.json")
    meta = {}
    if os.path.exists(meta_path):
        try:
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            meta = {}
    known_urls = {v.get("img_url") for v in meta.values()}
    next_id = len(meta)

    for group in args.group:
        if len(group) < 2:
            ap.error("--group needs SLUG and at least one query")
        slug, queries = group[0], group[1:]
        for query in queries:
            items = []
            if args.engine in ("auto", "so"):
                try:
                    items = search_so(query)
                except Exception as exc:
                    print(f"[so failed] {query}: {exc}", file=sys.stderr)
            if not items and args.engine in ("auto", "bing"):
                try:
                    items = search_bing(query)
                except Exception as exc:
                    print(f"[bing failed] {query}: {exc}", file=sys.stderr)
            got = 0
            for it in items:
                if got >= args.per_query:
                    break
                if it["img_url"] in known_urls:
                    continue
                w, h = it["width"], it["height"]
                if w and h and (w < args.min_width or h < args.min_height):
                    continue
                fname = f"{slug}_{next_id:03d}.jpg"
                fpath = os.path.join(args.out, fname)
                try:
                    blob = http_get(it["img_url"], timeout=20)
                    if len(blob) < 8000:
                        continue
                    with open(fpath, "wb") as f:
                        f.write(blob)
                    try:
                        with Image.open(fpath) as im:
                            it["width"], it["height"] = im.size
                    except Exception:
                        os.remove(fpath)
                        continue
                    it.update({"slug": slug, "query": query})
                    meta[fname] = it
                    known_urls.add(it["img_url"])
                    next_id += 1
                    got += 1
                    time.sleep(args.delay)
                except Exception as exc:
                    print(f"[dl failed] {slug} {fname}: {exc}", file=sys.stderr)
            print(f"{slug}: {query} -> +{got} ({len(meta)} total)")

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("meta ->", meta_path)


if __name__ == "__main__":
    main()
