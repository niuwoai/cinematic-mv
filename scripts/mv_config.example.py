#!/usr/bin/env python3
"""Example mv_config.py for the cinematic-mv render pipeline.

Copy this file next to your project as mv_config.py and edit it.
Run:
  python mv_assets.py --config ./mv_config.py
  python render_mv.py --config ./mv_config.py
See references/case-80s-hk-nostalgia.md for a full real-world example.
"""

# ---------------------------------------------------------------------------
# Canvas / paths
# ---------------------------------------------------------------------------
FPS = 24
W = 1080
H = 1920
WORK_DIR = "./mv_work"          # generated assets / shots / manifest / audio track
CLIP_DIR = "./clips"            # downloaded video-only clips: <src>.mp4
AUDIO_DIR = "./clips/audio"     # separately downloaded audio: <src>.m4a (optional)
PHOTO_DIR = "./photos/raw"      # candidate photos
OUTPUT_FILE = "./final_mv.mp4"

# "original": keep clip audio/dialogue at timeline positions, photo segments silent.
# "silent":   no audio stream at all.
AUDIO_MODE = "original"

# ---------------------------------------------------------------------------
# Fonts (macOS defaults; override on Linux, e.g. Noto Serif / Noto Sans CJK)
# ---------------------------------------------------------------------------
FONT_SONG = "/System/Library/Fonts/Supplemental/Songti.ttc"
FONT_SANS = "/System/Library/Fonts/STHeiti Medium.ttc"

# Bottom darkening gradient stops: (y_px, alpha). The solid black tail hides
# burned-in subtitles and keeps captions readable.
GRADIENT_STOPS = [(0, 0.0), (1180, 0.0), (1340, 0.35), (1450, 0.72),
                  (1530, 0.90), (1580, 0.99), (1600, 1.0), (1920, 1.0)]

# ---------------------------------------------------------------------------
# One-line film labels (keep it minimal; fill sub only if really needed)
# ---------------------------------------------------------------------------
FILM_CAPTIONS = {
    "film_demo": ("《示例电影》1995", ""),
}

# Fact-only cards: list of (text, size_px, color, y_top_px, font_key, tracking)
# color: white / soft / gold;  font_key: song / sans
CARDS = {
    # young photo: name + years
    "young_demo": [
        ("示例人物", 96, "white", 1350, "song", 10),
        ("1953 — 2021", 46, "gold", 1478, "sans", 4),
    ],
    # old photo: name + years + death date + age (keys starting with old_ get a divider)
    "old_demo": [
        ("示例人物", 84, "white", 1285, "song", 10),
        ("1953 — 2021", 42, "gold", 1390, "sans", 4),
        ("2021年2月27日", 38, "white", 1465, "sans", 3),
        ("享年 68 岁", 56, "gold", 1520, "song", 4),
    ],
}

# Title / ending / closing overlays: same line tuple format as CARDS.
# Omit a key or delete texts/<name>.png to skip that overlay.
TEXT_CARDS = {
    "title": [
        ("致  八  零  后", 40, "gold", 980, "sans", 6),
        ("那年 · 银幕", 132, "white", 1045, "song", 10),
    ],
    "ending": [
        ("谢谢你们", 112, "white", 790, "song", 16),
        ("陪我们长大", 112, "white", 940, "song", 12),
    ],
    "closing": [
        ("那年 · 银幕", 88, "white", 840, "song", 10),
        ("献给八零后的港片记忆", 36, "gold", 985, "sans", 4),
    ],
}

# Global timing for overlays (frame numbers). Keep the ending on a picture
# (video or photo) — never a black card — so first/last frames are not black.
OPENING_END_FRAME = 48
ENDING_START_FRAME = 72
CLOSING_START_FRAME = 120

# Optional provenance strings used by manifest generation.
SOURCE_LABELS = {
    "demo_clip": ("《示例电影》(1995)", "Bilibili BVxxxx · 频道名"),
}

# ---------------------------------------------------------------------------
# Photos: src file in PHOTO_DIR, focal point 0..1, optional bottom trim (px)
# for watermark removal, and optional `tone` override for the matching shot.
# ---------------------------------------------------------------------------
PHOTOS = {
    "demo_portrait": {"src": "demo_portrait.jpg", "fx": 0.5, "fy": 0.4, "trim_bottom": 0},
}

# ---------------------------------------------------------------------------
# Shots: contiguous start_frame values are computed automatically.
#   kind: video -> needs src (clip file), in (seconds), focus [x0, x1] (0..1)
#         photo -> needs src (PHOTOS key), zoom [z0, z1]
#         black -> solid black (used for closing card)
#   tone: film | photo | oldphoto | group | black
#   caption: key in FILM_CAPTIONS / CARDS, or None
# ---------------------------------------------------------------------------
SHOTS = [
    {"id": "s1", "chapter": "demo", "kind": "video", "src": "demo_clip", "in": 0.0,
     "frames": 72, "focus": [0.50, 0.50], "tone": "film", "caption": "film_demo"},
    {"id": "s2", "chapter": "demo", "kind": "photo", "src": "demo_portrait",
     "frames": 48, "tone": "oldphoto", "caption": "old_demo", "zoom": [1.04, 1.12]},
    # Last shot is a picture (not black) so the tail frame is never pure black.
    {"id": "s3", "chapter": "ending", "kind": "video", "src": "demo_clip", "in": 3.0,
     "frames": 24, "focus": [0.50, 0.50], "tone": "film", "caption": None,
     "audio_fade_out": 0.8},
]

TOTAL_FRAMES = sum(s["frames"] for s in SHOTS)  # or set explicitly, e.g. 5243
assert TOTAL_FRAMES == 144, "update TOTAL_FRAMES and overlay anchors if you edit SHOTS"

_start = 0
for _s in SHOTS:
    _s["start_frame"] = _start
    _start += _s["frames"]
