#!/usr/bin/env python3
"""Generate gradient, caption PNGs, title/ending cards and 9:16 photo sources.

Why PNG overlays instead of drawtext?
  * Many FFmpeg builds (Homebrew minimal builds included) are compiled without
    libfreetype, so `drawtext` and `subtitles` filters are missing. Burning text
    into transparent PNGs with Pillow and overlaying them is portable, gives
    proper Chinese typography and shadows, and lets us position text safely.

Usage:
  python mv_assets.py --config ./mv_config.py
  python mv_assets.py --config ./mv_config.py --skip-photos
"""
import argparse
import importlib.util
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_FALLBACKS = {
    "song": ["/System/Library/Fonts/Supplemental/Songti.ttc",
             "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
             "/usr/share/fonts/truetype/noto/NotoSerifCJK-Regular.ttc"],
    "sans": ["/System/Library/Fonts/STHeiti Medium.ttc",
             "/System/Library/Fonts/Hiragino Sans GB.ttc",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"],
}
COLORS = {
    "white": (246, 244, 239, 255),
    "soft": (230, 224, 213, 240),
    "gold": (238, 206, 146, 255),
}
DEFAULT_GRADIENT = [(0, 0.0), (1180, 0.0), (1340, 0.35), (1450, 0.72),
                    (1530, 0.90), (1580, 0.99), (1600, 1.0), (1920, 1.0)]


def load_config(path):
    spec = importlib.util.spec_from_file_location("mv_config", os.path.abspath(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Type:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cache = {}
        paths = {"song": getattr(cfg, "FONT_SONG", None), "sans": getattr(cfg, "FONT_SANS", None)}
        self.paths = {}
        for kind in ("song", "sans"):
            candidates = ([paths[kind]] if paths.get(kind) else []) + FONT_FALLBACKS[kind]
            self.paths[kind] = next((p for p in candidates if p and os.path.exists(p)), None)

    def font(self, kind, size):
        key = (kind, size)
        if key not in self.cache:
            path = self.paths.get(kind) or self.paths.get("sans")
            if not path:
                raise SystemExit("No usable Chinese font found; set FONT_SONG / FONT_SANS in config.")
            self.cache[key] = ImageFont.truetype(path, size, index=0)
        return self.cache[key]


def text_width(text, fnt, tracking=0):
    w = 0
    for ch in text:
        bb = fnt.getbbox(ch)
        w += (bb[2] - bb[0]) if ch != " " else fnt.size * 0.35
    return w + tracking * max(0, len(text) - 1)


def draw_tracked(draw, text, fnt, cx, y, fill, tracking=0, shadow=True):
    total = text_width(text, fnt, tracking)
    x = cx - total / 2
    if shadow:
        for dx, dy, a in ((0, 3, 150), (2, 2, 90), (-2, 2, 90)):
            xx = x
            for ch in text:
                bb = fnt.getbbox(ch)
                cw = (bb[2] - bb[0]) if ch != " " else fnt.size * 0.35
                draw.text((xx - bb[0] + dx, y + dy), ch, font=fnt, fill=(0, 0, 0, a))
                xx += cw + tracking
    xx = x
    for ch in text:
        bb = fnt.getbbox(ch)
        cw = (bb[2] - bb[0]) if ch != " " else fnt.size * 0.35
        draw.text((xx - bb[0], y), ch, font=fnt, fill=fill)
        xx += cw + tracking
    return total


def make_gradient(cfg, base):
    W, H = cfg.W, cfg.H
    stops = getattr(cfg, "GRADIENT_STOPS", DEFAULT_GRADIENT)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()

    def alpha(y):
        for i in range(len(stops) - 1):
            y0, a0 = stops[i]
            y1, a1 = stops[i + 1]
            if y0 <= y <= y1:
                t = (y - y0) / max(1, y1 - y0)
                return int(255 * (a0 + (a1 - a0) * t))
        return int(255 * stops[-1][1])

    for y in range(H):
        a = alpha(y)
        if a:
            for x in range(W):
                px[x, y] = (0, 0, 0, a)
    img.save(os.path.join(base, "gradient.png"))


def make_film_captions(cfg, base, ty):
    os.makedirs(os.path.join(base, "captions"), exist_ok=True)
    for key, val in getattr(cfg, "FILM_CAPTIONS", {}).items():
        title, sub = (val + ("",))[:2] if isinstance(val, tuple) else (str(val), "")
        img = Image.new("RGBA", (cfg.W, cfg.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        f_title = ty.font("sans", 34)
        if sub:
            f_sub = ty.font("sans", 33)
            sep = "  ·  "
            w1 = text_width(title, f_title, 2)
            w2 = text_width(sep, f_title, 0)
            w3 = text_width(sub, f_sub, 2)
            x = (cfg.W - (w1 + w2 + w3)) / 2
            y = int(cfg.H * 0.807)
            draw_tracked(d, title, f_title, x + w1 / 2, y, (240, 210, 152, 255), 2)
            draw_tracked(d, sep, f_title, x + w1 + w2 / 2, y, (210, 205, 195, 220), 0)
            draw_tracked(d, sub, f_sub, x + w1 + w2 + w3 / 2, y, (242, 238, 230, 245), 2)
        else:
            draw_tracked(d, title, f_title, cfg.W / 2, int(cfg.H * 0.808),
                         (242, 238, 228, 235), 3)
        img.save(os.path.join(base, "captions", key + ".png"))


def render_card(cfg, ty, lines, divider=False, bg_alpha=0):
    img = Image.new("RGBA", (cfg.W, cfg.H), (0, 0, 0, bg_alpha))
    d = ImageDraw.Draw(img)
    for text, size, color, y, fkind, tracking in lines:
        draw_tracked(d, text, ty.font(fkind, size), cfg.W / 2, y, COLORS.get(color, COLORS["white"]), tracking)
    if divider:
        years_line = next((l for l in lines if "—" in l[0]), None)
        if years_line:
            yline = years_line[3] + 58
            d.line([(cfg.W / 2 - 120, yline), (cfg.W / 2 + 120, yline)],
                   fill=(238, 206, 146, 150), width=2)
    return img


def make_cards(cfg, base, ty):
    os.makedirs(os.path.join(base, "captions"), exist_ok=True)
    for key, lines in getattr(cfg, "CARDS", {}).items():
        img = render_card(cfg, ty, lines, divider=key.startswith("old_"))
        img.save(os.path.join(base, "captions", key + ".png"))


def make_text_cards(cfg, base, ty):
    os.makedirs(os.path.join(base, "texts"), exist_ok=True)
    for name, lines in getattr(cfg, "TEXT_CARDS", {}).items():
        # Closing card dims the underlying picture (not solid black) so the final
        # frame still shows an image while the text stays legible.
        img = render_card(cfg, ty, lines, divider=False, bg_alpha=108 if name == "closing" else 0)
        img.save(os.path.join(base, "texts", name + ".png"))


def prepare_photos(cfg, base):
    os.makedirs(os.path.join(base, "photos"), exist_ok=True)
    photo_dir = getattr(cfg, "PHOTO_DIR", "./photos/raw")
    for key, spec in getattr(cfg, "PHOTOS", {}).items():
        path = os.path.join(photo_dir, spec["src"])
        im = Image.open(path).convert("RGB")
        W, H = im.size
        tb = int(spec.get("trim_bottom", 0))
        if tb > 0:
            im = im.crop((0, 0, W, H - tb))
            W, H = im.size
        ratio = 9 / 16
        if W / H > ratio:
            ch = H
            cw = int(round(H * ratio))
        else:
            cw = W
            ch = int(round(W / ratio))
        cx, cy = spec.get("fx", 0.5) * W, spec.get("fy", 0.5) * H
        x0 = max(0, min(W - cw, int(round(cx - cw / 2))))
        y0 = max(0, min(H - ch, int(round(cy - ch / 2))))
        im = im.crop((x0, y0, x0 + cw, y0 + ch))
        im = im.resize((int(cfg.W * 1.5), int(cfg.H * 1.5)), Image.LANCZOS)
        if cw < 420:
            im = im.filter(ImageFilter.GaussianBlur(0.35))
        im.save(os.path.join(base, "photos", key + ".png"))
        print(f"photo {key}: src {W}x{H} crop {cw}x{ch} @({x0},{y0})")


def main():
    ap = argparse.ArgumentParser(description="Generate caption/text overlays and photo crops.")
    ap.add_argument("--config", default="./mv_config.py", help="path to mv_config.py")
    ap.add_argument("--skip-photos", action="store_true", help="only regenerate gradient/captions/texts")
    args = ap.parse_args()
    cfg = load_config(args.config)
    base = getattr(cfg, "WORK_DIR", "./mv_work")
    os.makedirs(base, exist_ok=True)
    ty = Type(cfg)
    make_gradient(cfg, base)
    make_film_captions(cfg, base, ty)
    make_cards(cfg, base, ty)
    make_text_cards(cfg, base, ty)
    if not args.skip_photos:
        prepare_photos(cfg, base)
    print("assets done ->", base)


if __name__ == "__main__":
    main()
