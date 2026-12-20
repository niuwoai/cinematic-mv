#!/usr/bin/env python3
"""Download Bilibili/other clips as separate video + audio files with yt-dlp.

Why separate video and audio?
  * Video-only AV1/HEVC streams have no sound, and on Bilibili the muxed audio
    stream sometimes hits "SSL: UNEXPECTED_EOF_WHILE_READING". Downloading the
    AVC video stream and a low-bitrate AAC audio stream separately is far more
    reliable, and the MV pipeline builds its own audio track anyway.
  * Keeping audio separate also makes it explicit which shots carry dialogue.

Requirements: ffmpeg/ffprobe, yt-dlp (in the active venv or PATH), Pillow for
other skill scripts.

Usage:
  python bili_download.py --out ./clips BV1jr4y1A7fu BV1PdtBzqEEs
  python bili_download.py --out ./clips --name dahua_confess BV1PdtBzqEEs
  python bili_download.py --out ./clips --mode audio BV1UN411p7im
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def yt_cmd_base():
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    return [sys.executable, "-m", "yt_dlp"]


def normalize_url(value):
    value = value.strip()
    if re.fullmatch(r"BV[0-9A-Za-z]+", value):
        return f"https://www.bilibili.com/video/{value}/"
    if re.fullmatch(r"av\d+", value, re.I):
        return f"https://www.bilibili.com/video/{value}/"
    return value


def run(args, timeout=300, quiet=True):
    cmd = yt_cmd_base() + args
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0 and not quiet:
        print("[yt-dlp]", " ".join(cmd))
        print((p.stderr or p.stdout)[-800:], file=sys.stderr)
    return p.returncode == 0, (p.stdout or "") + (p.stderr or "")


def probe_duration(path):
    if not path or not os.path.exists(path):
        return None
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path], text=True).strip()
        return round(float(out), 3)
    except Exception:
        return None


def has_audio(path):
    if not path or not os.path.exists(path):
        return False
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "a",
            "-show_entries", "stream=codec_name", "-of", "csv=p=0", path], text=True).strip()
        return bool(out)
    except Exception:
        return False


def fetch_meta(url, cookies_browser=None):
    args = ["--skip-download", "--no-warnings", "--no-playlist",
            "--print", "%(title)s\t%(duration)s\t%(uploader)s", url]
    if cookies_browser:
        args = ["--cookies-from-browser", cookies_browser] + args
    ok, out = run(args, timeout=120)
    if not ok:
        return {}
    line = out.strip().splitlines()[-1] if out.strip() else ""
    parts = line.split("\t")
    if len(parts) >= 2:
        return {"title": parts[0], "duration": parts[1],
                "uploader": parts[2] if len(parts) > 2 else ""}
    return {}


def download_video(url, out_dir, name, max_height, cookies_browser=None):
    out_tpl = os.path.join(out_dir, f"{name}.%(ext)s")
    args = ["--quiet", "--no-warnings", "--no-playlist", "--retries", "4",
            "--fragment-retries", "4",
            "-f", f"bv*[vcodec^=avc1][height<={max_height}]/bv*[height<={max_height}]/b[height<={max_height}]",
            "-o", out_tpl, url]
    if cookies_browser:
        args = ["--cookies-from-browser", cookies_browser] + args
    ok, log = run(args, timeout=600)
    if not ok:
        print(f"[video failed] {name}: {log.strip()[-200:]}", file=sys.stderr)
        return None
    for ext in ("mp4", "mkv", "webm", "mov"):
        p = os.path.join(out_dir, f"{name}.{ext}")
        if os.path.exists(p) and os.path.getsize(p) > 10000:
            if ext != "mp4":
                mp4 = os.path.join(out_dir, f"{name}.mp4")
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                                "-i", p, "-c", "copy", mp4], check=False)
                if os.path.exists(mp4):
                    return mp4
            return p
    return None


def download_audio(url, out_dir, name, cookies_browser=None):
    audio_dir = os.path.join(out_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    target = os.path.join(audio_dir, f"{name}.m4a")
    if os.path.exists(target) and os.path.getsize(target) > 5000:
        return target
    attempts = ["ba[ext=m4a]/ba", "30216", "30232"]
    base = ["--quiet", "--no-warnings", "--no-playlist", "--retries", "3",
            "--fragment-retries", "3"]
    if cookies_browser:
        base = ["--cookies-from-browser", cookies_browser] + base
    is_bili = "bilibili.com" in url
    for fmt in attempts:
        if fmt.isdigit() and not is_bili:
            continue
        ok, log = run(base + ["-f", fmt, "-o", os.path.join(audio_dir, f"{name}.%(ext)s"), url], timeout=300)
        if ok:
            for ext in ("m4a", "webm", "aac", "mp3", "opus"):
                p = os.path.join(audio_dir, f"{name}.{ext}")
                if os.path.exists(p) and os.path.getsize(p) > 3000:
                    if p != target:
                        if ext in ("m4a", "aac"):
                            os.replace(p, target)
                            return target
                        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                                        "-i", p, "-c:a", "aac", "-b:a", "160k", target], check=False)
                        if os.path.exists(target):
                            return target
                    return target
        time.sleep(2)
    print(f"[audio failed] {name}: tried {attempts}", file=sys.stderr)
    return None


def main():
    ap = argparse.ArgumentParser(description="Download MV source clips (video + original audio).")
    ap.add_argument("urls", nargs="+", help="BV id, av id, or full URL")
    ap.add_argument("--out", default="./clips", help="output directory (default ./clips)")
    ap.add_argument("--name", help="output name (only valid with a single URL)")
    ap.add_argument("--mode", choices=["both", "video", "audio"], default="both")
    ap.add_argument("--max-height", type=int, default=1080)
    ap.add_argument("--cookies-from-browser", help="optional yt-dlp browser name (e.g. chrome, safari)")
    ap.add_argument("--delay", type=float, default=2.0, help="seconds between downloads")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    if args.name and len(args.urls) != 1:
        ap.error("--name requires a single URL")
    meta_path = os.path.join(args.out, "_download_meta.json")
    meta = {}
    if os.path.exists(meta_path):
        try:
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            meta = {}

    for i, raw in enumerate(args.urls):
        url = normalize_url(raw)
        bv = re.search(r"(BV[0-9A-Za-z]+)", url)
        default_name = bv.group(1) if bv else re.sub(r"\W+", "_", url)[-24:] or f"clip_{i}"
        name = args.name or default_name
        print(f"\n== {name} <= {url}")
        info = fetch_meta(url, args.cookies_from_browser)
        rec = meta.get(name, {})
        rec.update({"url": url, **info})
        video_path = audio_path = None
        if args.mode in ("both", "video"):
            video_path = download_video(url, args.out, name, args.max_height, args.cookies_from_browser)
            rec["video_path"] = os.path.relpath(video_path, args.out) if video_path else None
            rec["video_has_audio"] = has_audio(video_path)
            rec["video_duration"] = probe_duration(video_path)
        if args.mode in ("both", "audio"):
            audio_path = download_audio(url, args.out, name, args.cookies_from_browser)
            rec["audio_path"] = os.path.relpath(audio_path, args.out) if audio_path else None
            rec["audio_duration"] = probe_duration(audio_path)
        meta[name] = rec
        print("  video:", video_path or "-", "| embedded audio:", rec.get("video_has_audio"),
              "| separate audio:", audio_path or "-")
        time.sleep(args.delay)

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("\nmeta ->", meta_path)


if __name__ == "__main__":
    main()
