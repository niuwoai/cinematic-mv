# cinematic-mv

[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-6B4FBB)](SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

**English** · [简体中文](README.zh-CN.md)

A **Claude Code skill** for making and re-editing cinematic music videos (MVs) from real movie excerpts, archival photos, and original clip sound. It covers the whole production loop — sourcing footage and stills, verifying classic dialogue timings with local speech recognition, testing vertical crops, building an original-audio track, rendering with FFmpeg, and validating the final MP4.

It was extracted from a real project: a 3:38 vertical 80s/90s Hong Kong cinema nostalgia tribute featuring *A Chinese Odyssey*, *King of Comedy*, *Shaolin Soccer*, *The Greed of Man*, *Mr. Vampire*, *A Better Tomorrow*, *Farewell My Concubine*, *A Chinese Ghost Story*, *Rouge*, and more — with young/late-life photo pairings and death dates for beloved actors.

---

## Table of Contents

- [Why this skill](#why-this-skill)
- [The four non-negotiable rules](#the-four-non-negotiable-rules)
- [Pipeline at a glance](#pipeline-at-a-glance)
- [Repository layout](#repository-layout)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Scripts reference](#scripts-reference)
- [How the pipeline works](#how-the-pipeline-works)
- [Configuration cheat sheet](#configuration-cheat-sheet)
- [Verification checklist](#verification-checklist)
- [Tested environment](#tested-environment)
- [Case study](#case-study)
- [Troubleshooting](#troubleshooting)
- [Content rights & disclaimer](#content-rights--disclaimer)
- [Contributing](#contributing)
- [License](#license)

---

## Why this skill

Most "AI MV" attempts fail in predictable ways: they hallucinate film timestamps, cut famous lines in half, stretch stills until they feel dead, hard-cut music, or deliver black first/last frames that platforms reject. This skill encodes the practical fixes learned from a full production run:

- **Real, verifiable media** — retrieve actual clips and portrait photos, inspect them on contact sheets, and keep provenance metadata (`clips/_download_meta.json`, `photos/raw/meta.json`, manifest, `SOURCES.md`).
- **Local dialogue verification** — transcribe a source clip with faster-whisper to get exact sentence and word timings; never truncate an iconic monologue.
- **Vertical-first editing** — full-bleed 9:16 crops with per-shot focus tracking; no letterboxing, split screen, or collage.
- **Original-audio preservation** — keep classic dialogue and live performances at exact timeline positions, with source-aware fade curves and continuous audio groups; photo segments stay quiet.
- **Reproducible render config** — a single `mv_config.py` is the source of truth for frame-accurate shots, captions, overlay anchors, and audio groups.

---

## The four non-negotiable rules

These are the default house rules of the skill. They came from repeated review feedback and are enforced by the render scripts and checklist:

1. **Keep stills brief — leave once the viewer has read them.**
   - Young portrait: ~**2 s** (name + birth–death years).
   - Late-life portrait: ~**4.5–5 s** (name, years, death date, age at death).
   - Singer memorial cards: ~**5 s total exposure**, e.g. 2.5 s card over the performance shot + 2.5 s card over the portrait.
   - Ensemble cards: ~**1.5 s per person**; Bruce Lee-style 3-photo card: ~4–5 s total.
2. **Never cut sound off abruptly.**
   - Keep original dialogue/performance sound; don't silence the whole film.
   - Performance/music: ~0.35–0.4 s fade-in, ~0.8–1.0 s fade-out; ending music fades over ~2.0 s.
   - Dialogue: ~0.10–0.15 s fade-in, ~0.45–0.6 s fade-out.
   - When one continuous scene is split into several visual cuts (reaction shots, caption changes), merge them with `audio_group` so the audio stays one unbroken slice with no dips at cut points.
3. **Never truncate a classic line.**
   - Verify exact start/end with `asr_transcribe.py` (local, offline) before cutting.
   - Example: the complete *A Chinese Odyssey* confession runs 7.5 s–52.8 s in the 1905 clip (1087 frames @ 24 fps), including “Your sword is at my throat — don't hesitate” and “I hope it would be… ten thousand years.” A naive 25–36 s cut loses both ends.
   - Rebalance the rest of the timeline if needed; never sacrifice the line.
4. **First and last frames must not be pure black.**
   - No whole-frame `fade=t=in` / `fade=t=out` to black.
   - First frame shows the picture directly (titles may fade in on top).
   - End on a picture (desert, city wall, wide shot); closing text sits on a *dimmed* image via a translucent dark PNG overlay, not a solid black card.

Also baked in by default:

- **Full-bleed vertical 9:16** — one continuous image per shot; no split-screen, collage, letterboxing, or blurred pillarboxes.
- **Minimal text** — short film labels, factual name/years/date/age cards, and one closing line; no eulogy paragraphs.
- **Late-life photo cards must show the death date and age.**

---

## Pipeline at a glance

```mermaid
flowchart LR
    A["1. Search & download<br/>Bilibili · image search"] --> B["2. Review & locate<br/>contact sheets · dense frames · crop tests"]
    B --> C["3. Verify dialogue<br/>local ASR timings"]
    C --> D["4. Author timeline<br/>mv_config.py (frame-accurate)"]
    D --> E["5. Generate assets<br/>mv_assets.py → PNG cards, gradient, 9:16 photos"]
    E --> F["6. Render & assemble<br/>render_mv.py → shots · audio · overlays · MP4"]
    F --> G["7. Verify & deliver<br/>validate_manifest.py · ffprobe · sheets"]
```

---

## Repository layout

```text
cinematic-mv/
├── SKILL.md                          # Full Claude Code skill playbook (Chinese)
├── README.md                         # English documentation (this file)
├── README.zh-CN.md                   # Chinese documentation
├── LICENSE                           # MIT License
├── VERSION                           # 1.0.0
├── CHANGELOG.md                      # Release notes
├── .gitignore
├── scripts/
│   ├── bili_search.py                # Bilibili video search
│   ├── bili_download.py              # yt-dlp wrapper: AVC video + separate audio
│   ├── fetch_photos.py               # 360 image search (+ Bing fallback) downloader
│   ├── photo_sheets.py               # Labeled contact sheets for photo candidates
│   ├── clip_sheet.py                 # 24-frame overview sheet per clip
│   ├── dense_sheet.py                # Dense frames across a time range (find cuts)
│   ├── crop_test.py                  # 9:16 center / subtitle-trimmed crop preview
│   ├── review_shots.py               # Start / middle / end frames for rendered shots
│   ├── final_sheet.py                # Timeline overview of the final video
│   ├── asr_transcribe.py             # Local faster-whisper transcription + timestamps
│   ├── mv_config.example.py          # Annotated timeline/config template
│   ├── mv_assets.py                  # Gradient, caption PNGs, photo crops
│   ├── render_mv.py                  # Per-shot render, audio track, concat, overlays
│   ├── validate_manifest.py          # Manifest & source validation
│   └── requirements.txt              # Python dependencies (yt-dlp, Pillow)
└── references/
    └── case-80s-hk-nostalgia.md      # Real-world case study & lessons learned
```

`SKILL.md` is the complete playbook (written in Chinese, matching the original production notes). This README summarizes the workflow in English; both languages link to the same scripts and reference material.

---

## Requirements

| Component | Notes |
|---|---|
| `ffmpeg` / `ffprobe` | A recent build. Homebrew builds often lack `drawtext`/`subtitles`; this skill avoids them by rendering text with Pillow. |
| Python 3.10+ | With `yt-dlp` and `Pillow` (`scripts/requirements.txt`). |
| Optional ASR | `faster-whisper` + `numpy`, preferably in a **Python 3.12** venv because `ctranslate2` wheels can lag newer CPython releases. |
| OS | Developed and verified on macOS (Apple Silicon). Linux works with CJK fonts installed (e.g. Noto Serif/Sans CJK); adjust `FONT_SONG` / `FONT_SANS`. |

---

## Installation

Install directly as a Claude Code skill:

```bash
git clone https://github.com/niuwoai/cinematic-mv.git ~/.claude/skills/cinematic-mv
```

Or update an existing installation:

```bash
cd ~/.claude/skills/cinematic-mv && git pull
```

Install Python dependencies (a virtual environment is recommended):

```bash
cd ~/.claude/skills/cinematic-mv
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt
```

Optional local speech recognition:

```bash
python3.12 -m venv /tmp/asr
/tmp/asr/bin/pip install faster-whisper numpy
```

> Note: the first ASR run downloads the selected Whisper model (e.g. `small`) into `/tmp/asr_models`, after which transcription is fully offline.

---

## Quick start

The examples below use `python`; substitute `.venv/bin/python` or your interpreter as needed.

### 1. Search and download source clips

```bash
# Search Bilibili (returns BV id, duration, play count, title)
python scripts/bili_search.py "A Chinese Odyssey classic scene" "Mr. Vampire Lam Ching-ying" --top 8

# Download video-only AVC + a separate audio track + metadata JSON
python scripts/bili_download.py --out ./clips <BV_ID_OR_URL> [<BV_ID_OR_URL> ...]
```

The downloader writes:

- `clips/<name>.mp4` — AVC video (no embedded audio)
- `clips/audio/<name>.m4a` — original audio (falls back to Bilibili format `30216` when the default audio CDN hits SSL EOF)
- `clips/_download_meta.json` — URL, title, duration, uploader, stream paths

### 2. Find and review portrait photos

```bash
python scripts/fetch_photos.py --out ./photos/raw --per-query 7 \
  --group yammie "蓝洁瑛 年轻照片" "蓝洁瑛 大时代 剧照" "蓝洁瑛 晚年 照片" \
  --group ngmantat "吴孟达 年轻 剧照" "吴孟达 晚年 照片"

python scripts/photo_sheets.py --raw ./photos/raw --out ./photos/sheets --slug yammie
```

Each download is recorded in `photos/raw/meta.json` with its search title and source page. Always review the contact sheet visually: search results can include wrong people, watermarked crops, or blurry AI-upscaled images.

### 3. Review clips, locate cuts, and test vertical crops

```bash
python scripts/clip_sheet.py --out ./clips/sheets ./clips/*.mp4
python scripts/dense_sheet.py clips/dahua_confess.mp4 145.5 148.5 0.25 --out ./sheets
python scripts/crop_test.py clips/dahua_confess.mp4 --out ./crop_tests --points 130:0.36 135:0.50 138:0.70
```

### 4. Verify classic dialogue timings (optional but recommended)

```bash
/tmp/asr/bin/python scripts/asr_transcribe.py clips/dahua_confess.mp4 --model small --words
```

The script extracts 16 kHz mono PCM via FFmpeg first, which avoids PyAV decoding issues in some faster-whisper installs.

### 5. Configure and render

```bash
cp scripts/mv_config.example.py ./mv_config.py     # edit shots, cards, photos, timings
python scripts/mv_assets.py --config ./mv_config.py
python scripts/render_mv.py --config ./mv_config.py
python scripts/validate_manifest.py ./mv_work/manifest.json --output ./final_mv.mp4
```

Useful iteration commands:

```bash
# Re-render only selected shots (comma-separated ids or chapters)
python scripts/render_mv.py --config ./mv_config.py --force --only c1a1,c1a2,c2b

# Rebuild the original-audio track only
python scripts/render_mv.py --config ./mv_config.py --audio-only

# Rebuild manifest and re-run concat + audio + overlays + final encode
python scripts/render_mv.py --config ./mv_config.py --finish
```

---

## Scripts reference

| Script | What it does | Key arguments |
|---|---|---|
| `bili_search.py` | Bilibili video search via the public web-search endpoint; retries HTTP 412 with backoff and an anonymous cookie. | `keywords...`, `--top`, `--pages`, `--delay`, `--json` |
| `bili_download.py` | Downloads AVC video and separate AAC audio via yt-dlp; records metadata; tolerates Bilibili audio SSL EOF by retrying lower-bitrate audio formats. | `URL_OR_BV...`, `--out`, `--name`, `--mode both\|video\|audio`, `--max-height` |
| `fetch_photos.py` | 360 Image Search (with Bing Images fallback) downloader with provenance metadata. | `--out`, `--group SLUG QUERY...`, `--per-query`, `--engine` |
| `photo_sheets.py` | Builds labeled candidate contact sheets. | `--raw`, `--out`, `--slug` / `--all`, `--per-sheet` |
| `clip_sheet.py` | Builds a timestamped ~24-frame overview sheet per clip. | `clips...`, `--out`, `--frames`, `--cols` |
| `dense_sheet.py` | Extracts dense frames over a time range for cut detection. | `clip`, `start`, `end`, `step`, `--out` |
| `crop_test.py` | Previews 9:16 center and bottom-trimmed crops for chosen focal points. | `clip`, `--points TIME[:FOCUS]...`, `--trim` |
| `review_shots.py` | Builds start/middle/end frame sheets for rendered shots. | `--dir`, `--out`, shot ids or `--all` |
| `final_sheet.py` | Builds an evenly spaced overview sheet from the final MP4. | `video`, `out`, `--start`, `--end`, `--step` |
| `asr_transcribe.py` | Local faster-whisper transcription with segment / word timestamps. | `input`, `--model`, `--words`, `--language` |
| `mv_config.example.py` | Annotated configuration template and schema reference. | copy to `mv_config.py` |
| `mv_assets.py` | Generates the bottom gradient, film labels, factual cards, title/ending/closing PNGs, and 9:16 prepared photos. | `--config`, `--skip-photos` |
| `render_mv.py` | Renders shots, builds the audio track, concatenates, overlays, encodes the final MP4, and writes `manifest.json`. | `--config`, `--force`, `--only`, `--finish`, `--audio-only`, `--manifest` |
| `validate_manifest.py` | Checks frame continuity, total frames, clip out-points, audio source presence, and final frame count. | `manifest`, `--output` |

---

## How the pipeline works

### 1. Frame-accurate timeline

`mv_config.py` describes every shot with integer frame counts. `start_frame` values are computed sequentially, and the configuration asserts that the sum equals `TOTAL_FRAMES`. For example, 24 fps × 218.458333 s = **5243 frames**.

### 2. Visuals and typography

- Each video shot is cropped to 9:16 using a per-shot horizontal focus (`focus: [f0, f1]` can pan slowly), scaled with Lanczos, graded (film / photo / old-photo / group tone), and overlaid with:
  1. a bottom gradient that fades to solid black to hide burned-in subtitles and hold captions, and
  2. a transparent PNG caption generated with Pillow (no `drawtext` dependency).
- Photo shots are pre-cropped around a focal point to 9:16, upscaled 1.5×, and animated with a subtle `zoompan` push.
- Everything is rendered at the target canvas (default **1080×1920**, 24 fps) as H.264 `yuv420p` with exact `-frames:v N`.

### 3. Original audio track

Sound is assembled in a separate single pass:

- Each shot (or merged `audio_group`) is trimmed to its exact duration, faded according to source type, loudness-normalized (`I=-18 LUFS`, `TP=-2 dB`), delayed to its frame-accurate start with `adelay`, and summed with `amix normalize=0`.
- Photo segments are naturally silent, but the preceding music/dialogue fades out smoothly first.
- This avoids AAC priming drift that can happen when concatenating individually encoded audio segments.

### 4. Final assembly

- All shot files (identical codec parameters) are stream-copied with the concat demuxer.
- Title, ending dedication, and closing card are composited with alpha fades. There is **no fade-in from black and no fade-out to black**; the closing card carries its own translucent dark overlay so the last frame remains a visible picture.
- Audio is globally faded (0.6 s in / up to 2.0 s out) and muxed as AAC 192 kbps, 48 kHz stereo; the MP4 is written with `+faststart`.

---

## Configuration cheat sheet

Top-level settings in `mv_config.py`:

| Setting | Meaning |
|---|---|
| `FPS`, `W`, `H`, `TOTAL_FRAMES` | Canvas and exact total frame budget. |
| `WORK_DIR`, `CLIP_DIR`, `AUDIO_DIR`, `PHOTO_DIR` | Generated work dir, clips, separate audio files, photo candidates. |
| `OUTPUT_FILE` | Final MP4 path (relative to the working directory). |
| `AUDIO_MODE` | `original` (clip sound only, photos silent) or `silent` (no audio stream). |
| `AUDIO_FADES` | Optional per-source or per-category fade overrides. |
| `OPENING_END_FRAME`, `ENDING_START_FRAME`, `CLOSING_START_FRAME` | Overlay timing anchors in frames. |
| `FONT_SONG`, `FONT_SANS`, `GRADIENT_STOPS` | Typography and bottom mask behavior. |
| `FILM_CAPTIONS`, `CARDS`, `TEXT_CARDS` | One-line film labels, factual cards, and title/ending/closing cards. |
| `PHOTOS` | `{key: {src, fx, fy, trim_bottom}}` focal point and optional watermark trim. |
| `SOURCE_LABELS` | Optional title/provenance strings emitted into `manifest.json`. |

Shot fields:

| Field | Kinds | Meaning |
|---|---|---|
| `id`, `chapter`, `frames` | all | Unique shot id and exact frame count; `start_frame` is auto-computed. |
| `kind` | all | `video`, `photo`, or `black`. |
| `src`, `in` | video | Clip name in `CLIP_DIR` and source in-point in seconds. |
| `focus: [f0, f1]` | video | Horizontal crop center in 0..1 source width; optional linear pan. |
| `src`, `zoom: [z0, z1]` | photo | Prepared photo key and slow zoom range. |
| `tone` | all | `film`, `photo`, `oldphoto`, `group`, or `black`. |
| `caption` | all | Key in `FILM_CAPTIONS` or `CARDS`, or `null`. |
| `audio_group` | video | Contiguous shots sharing a group are merged into one continuous audio slice. |
| `audio_fade_in` / `audio_fade_out` | video | Per-shot fade overrides in seconds. |

Still-frame duration reference:

| Card type | Duration |
|---|---|
| Young portrait (name + years) | 2.0 s (48 frames @ 24 fps) |
| Late-life portrait (+ death date + age) | 4.5–5.0 s (108–120 frames) |
| Singer memorial card | 2.5 s over performance shot + 2.5 s over portrait = 5 s exposure |
| Multi-photo card (e.g. Bruce Lee, 3 photos) | 4–5 s combined |
| Card overlaid on a clip + short photo | ~6 s total exposure |
| Ensemble (6 people) | ~1.5 s each (35 frames) |

---

## Verification checklist

After rendering, run:

```bash
# Streams, duration and frame count
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,pix_fmt,sample_rate,channels -of json final_mv.mp4

# Full decode
ffmpeg -hide_banner -loglevel error -i final_mv.mp4 -f null -

# Audio peak / mean and silence map
ffmpeg -hide_banner -i final_mv.mp4 -af volumedetect -vn -f null -
ffmpeg -hide_banner -i final_mv.mp4 -af silencedetect=noise=-45dB:d=0.6 -vn -f null -

# Visual reviews
python scripts/review_shots.py --dir ./mv_work/shots --out check.jpg --all
python scripts/final_sheet.py final_mv.mp4 overview.jpg --step 5.5

# Manifest validation
python scripts/validate_manifest.py ./mv_work/manifest.json --output final_mv.mp4
```

Check by eye as well:

- **First and last frames are not black** — extract frame 0 and the last frame and inspect them (or compare mean luminance).
- **Every shot's start / middle / end** is free of black frames, wrong-subject bleed at cuts, half-cut faces, leftover burned-in subtitles, watermarks, or split-screen.
- **Classic dialogue is complete** — spot-check with ASR or by listening.
- **Music transitions feel gentle** — no sudden amplitude drop; continuous scenes do not dip at visual cut points.
- **Still durations** — nothing sits longer than the reference table above.
- **Card facts** — names, years, death dates, and ages verified against reliable sources.

---

## Tested environment

- macOS (Apple Silicon), zsh
- Homebrew `ffmpeg`/`ffprobe` (used with Pillow-rendered PNG overlays; `drawtext` not required)
- Python 3.15 virtualenv with `yt-dlp 2026.12.12`, `Pillow`
- Python 3.12 virtualenv with `faster-whisper 1.2.1`, `numpy` for ASR
- Real project: 77 shots, 5243 frames, 3:38.458, 1080×1920 H.264 + AAC; full decode passed, manifest validation 0 errors

---

## Case study

See [`references/case-80s-hk-nostalgia.md`](references/case-80s-hk-nostalgia.md) (Chinese) for a complete retrospective of the 80s Hong Kong cinema MV:

- final 77-shot structure and frame budget;
- verified *A Chinese Odyssey* confession timings (including the “sword at my throat” and “ten thousand years” lines);
- how still durations were tightened without losing readability;
- why audio groups and fade curves matter;
- the pitfalls hit along the way (watermarks, burned-in karaoke subtitles, wrong-photo matches, cut bleed, black frames) and how each was fixed.

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `Unrecognized option 'filter_complex_script'` | Minimal FFmpeg build; pass the graph via `-filter_complex "$(<filter.txt)"` instead. |
| `No such filter: 'drawtext'` | FFmpeg lacks FreeType; render caption PNGs with Pillow and overlay them (already implemented). |
| Bilibili search returns HTTP 412 | Add `Referer` + anonymous `buvid3` cookie, sleep 2–2.5 s between queries, retry with backoff (`bili_search.py` does this). |
| Bilibili audio download hits SSL EOF | Retry audio-only format `30216` (`bili_download.py` does this automatically). |
| YouTube asks for sign-in | Prefer Bilibili; if needed, use `--cookies-from-browser` only with user authorization. |
| Downloaded clip has no audio | It was fetched as video-only; use `bili_download.py --mode audio` to fetch the audio track. |
| Ghost text from old subtitles | Make the bottom gradient reach 100% black (~0.88H onward) or avoid shots with mid-frame captions; inspect at full resolution. |
| Last frame shows the next scene | Find the exact cut with `dense_sheet.py` at 0.2 s steps and end a few frames earlier. |
| Classic line is clipped | Locate full sentence boundaries with `asr_transcribe.py`; extend that section, rebalance the timeline, and merge contiguous pieces with `audio_group`. |
| Music stops abruptly | Check per-shot fade settings, merge contiguous audio groups, use 0.8–1.0 s music fade-outs and a 2.0 s ending fade. |
| First/last frame is black | Remove global fade in/out; end on a picture; give the closing PNG a translucent dark overlay instead of a black card. |
| `ffprobe -count_frames` seems slow | It decodes the whole file; wait, or read `nb_frames` from the container without counting frames. |

---

## Content rights & disclaimer

- This repository contains **code and documentation only** — no movie clips, music, or celebrity photos are bundled.
- Public availability of a clip or image online does **not** by itself grant permission to re-edit or redistribute it. Record sources, respect platform terms and rights-holder requirements, and confirm permissions before publishing. Nothing in this skill bypasses DRM, paywalls, or login restrictions.
- Dialogue timings are tied to specific source versions; intros, edits and timestamps can differ across releases. Always verify against the actual file you downloaded.
- Verify biographical dates and ages against reliable sources; note disputed figures where they exist.

---

## Contributing

Issues and pull requests are welcome under the `niuwoai` organization.

1. Open an issue describing the workflow gap or bug (include FFmpeg version and OS).
2. Keep scripts dependency-light (Python + FFmpeg + Pillow; optional faster-whisper) and add usage examples to docstrings.
3. If you change the rendering pipeline, re-run the smoke path (`mv_assets.py` → `render_mv.py` → `validate_manifest.py`) on a small synthetic fixture and confirm the first/last frames are not black.
4. Update `README.md`, `README.zh-CN.md`, `SKILL.md` and `CHANGELOG.md` together when behavior or conventions change.

---

## License

[MIT](LICENSE) © 2026 niuwoai
