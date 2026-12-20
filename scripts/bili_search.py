#!/usr/bin/env python3
"""Search Bilibili videos through the public web-search endpoint.

Why this exists: yt-dlp's YouTube search works for discovery, but extracting
YouTube media often stops at "Sign in to confirm you're not a bot". Bilibili's
public search endpoint is reachable with ordinary headers and returns BV ids
that yt-dlp can download. The endpoint rate-limits (HTTP 412) if called too
fast, so this script adds a Referer, a buvid cookie, delays, and retries.

Usage:
  python bili_search.py "大话西游 经典片段" "喜剧之王 我养你啊" --top 8
  python bili_search.py "蓝洁瑛 大时代" --json search.json
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import uuid

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")
SEARCH_URL = "https://api.bilibili.com/x/web-interface/search/type"


def _anon_cookie():
    """Anonymous buvid3 cookie (random per process; avoids hardcoded values)."""
    return "buvid3=" + str(uuid.uuid4()).upper() + "infoc"


def search(keyword, pages=1, delay=2.5, referer="https://search.bilibili.com/"):
    out = []
    for page in range(1, pages + 1):
        params = urllib.parse.urlencode(
            {"search_type": "video", "keyword": keyword, "page": page})
        url = f"{SEARCH_URL}?{params}"
        data = None
        for attempt in range(4):
            req = urllib.request.Request(url, headers={
                "User-Agent": UA,
                "Referer": referer,
                "Cookie": _anon_cookie(),
            })
            try:
                data = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore"))
                break
            except Exception as exc:  # HTTP 412 / transient network errors
                if attempt == 3:
                    print(f"[warn] search failed: {keyword!r}: {exc}", file=sys.stderr)
                else:
                    time.sleep(3 + attempt * 3)
        if not data:
            break
        for item in (data.get("data") or {}).get("result") or []:
            if item.get("type") != "video":
                continue
            out.append({
                "bvid": item.get("bvid"),
                "title": re.sub(r"<[^>]+>", "", item.get("title", "")).strip(),
                "author": item.get("author"),
                "duration": item.get("duration"),
                "play": item.get("play") or 0,
                "pubdate": item.get("pubdate"),
                "description": (item.get("description") or "")[:80],
                "url": f"https://www.bilibili.com/video/{item.get('bvid')}/",
            })
        time.sleep(delay)
    return out


def main():
    ap = argparse.ArgumentParser(description="Search Bilibili videos for MV source clips.")
    ap.add_argument("keywords", nargs="+", help="Chinese/English search queries")
    ap.add_argument("--pages", type=int, default=1, help="pages per query (default 1)")
    ap.add_argument("--top", type=int, default=8, help="results to print per query")
    ap.add_argument("--delay", type=float, default=2.5, help="seconds between queries")
    ap.add_argument("--json", dest="json_path", help="also write raw JSON results here")
    args = ap.parse_args()

    collected = {}
    for kw in args.keywords:
        print(f"\n## {kw}")
        results = search(kw, pages=args.pages, delay=args.delay)
        collected[kw] = results
        results.sort(key=lambda r: r["play"], reverse=True)
        for r in results[:args.top]:
            print(f"{r['bvid']} | {r['duration']} | {r['play']:>9} | {r['author']} | {r['title'][:56]}")
        if not results:
            print("(no results)")

    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as f:
            json.dump(collected, f, ensure_ascii=False, indent=1)
        print(f"\nJSON -> {args.json_path}")


if __name__ == "__main__":
    main()
