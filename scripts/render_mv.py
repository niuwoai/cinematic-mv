#!/usr/bin/env python3
"""Config-driven MV renderer: shots -> concat -> original-audio track -> overlays -> MP4.

Reads mv_config.py (see mv_config.example.py). Every shot is rendered as a
standalone 1080x1920 24fps H.264 clip with exact frame count, then stream-copied
together. Original clip sound/dialogue is placed at exact timeline positions
with adelay + amix (photo segments stay silent); title / ending / closing PNGs
are composited in a final pass.

Usage:
  python mv_assets.py --config ./mv_config.py
  python render_mv.py --config ./mv_config.py              # render all + assemble
  python render_mv.py --config ./mv_config.py --force --only c1a,c2b
  python render_mv.py --config ./mv_config.py --finish     # assemble existing shots
  python render_mv.py --config ./mv_config.py --audio-only # rebuild audio track only
  python render_mv.py --config ./mv_config.py --manifest   # write manifest only
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys

DEFAULT_TONES = {
    "film": "eq=contrast=1.055:saturation=0.90:brightness=-0.008,colorbalance=rs=0.03:gs=0.012:bs=-0.028,vignette=PI/5,unsharp=5:5:0.45:5:5:0.0,noise=alls=5:allf=t+u",
    "photo": "eq=contrast=1.05:saturation=0.90:brightness=-0.012,colorbalance=rs=0.04:gs=0.018:bs=-0.032,vignette=PI/5,noise=alls=6:allf=t+u",
    "oldphoto": "eq=contrast=1.075:saturation=0.50:brightness=-0.015,colorbalance=rs=0.075:gs=0.03:bs=-0.055,vignette=PI/4.8,noise=alls=7:allf=t+u",
    "group": "eq=contrast=1.06:saturation=0.78:brightness=-0.012,colorbalance=rs=0.045:gs=0.02:bs=-0.032,vignette=PI/5,noise=alls=6:allf=t+u",
}


def load_config(path):
    spec = importlib.util.spec_from_file_location("mv_config", os.path.abspath(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print("CMD FAILED:", " ".join(cmd)[:600])
        print(p.stderr[-2500:])
        raise SystemExit(1)
    return p


def probe_w_h(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=p=0", path], text=True).strip()
    w, h = out.split(",")
    return int(w), int(h)


def nb_frames(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
        "-show_entries", "stream=nb_read_frames", "-of", "default=noprint_wrappers=1:nokey=1", path], text=True).strip()
    return int(out)


def has_audio_stream(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "a",
        "-show_entries", "stream=codec_name", "-of", "csv=p=0", path], text=True).strip()
    return bool(out)


class Pipeline:
    def __init__(self, cfg_path, force=False):
        self.cfg = load_config(cfg_path)
        self.cfg_path = os.path.abspath(cfg_path)
        self.force = force
        self.base = getattr(self.cfg, "WORK_DIR", "./mv_work")
        self.shots_dir = os.path.join(self.base, "shots")
        os.makedirs(self.shots_dir, exist_ok=True)
        self.tones = dict(DEFAULT_TONES)
        self.tones.update(getattr(self.cfg, "TONES", {}) or {})

    # -- paths ---------------------------------------------------------------
    def shot_path(self, shot):
        return os.path.join(self.shots_dir, f"{shot['start_frame']:05d}_{shot['id']}.mp4")

    def caption_path(self, shot):
        cap = shot.get("caption")
        return os.path.join(self.base, "captions", cap + ".png") if cap else None

    def audio_source_for(self, shot):
        ext = os.path.join(getattr(self.cfg, "AUDIO_DIR", "./clips/audio"), shot["src"] + ".m4a")
        if os.path.exists(ext):
            return ext
        clip = os.path.join(getattr(self.cfg, "CLIP_DIR", "./clips"), shot["src"] + ".mp4")
        if os.path.exists(clip) and has_audio_stream(clip):
            return clip
        return None

    # -- per-shot rendering --------------------------------------------------
    def render_video(self, shot):
        cfg = self.cfg
        src = os.path.join(getattr(cfg, "CLIP_DIR", "./clips"), shot["src"] + ".mp4")
        W, H = probe_w_h(src)
        cw = 2 * int(round(H * 9 / 32))
        ch = H
        if cw > W:
            cw = W
            ch = min(H, int(round(W * 16 / 9 / 2)) * 2)
        N = shot["frames"]
        dur = N / cfg.FPS
        f0, f1 = shot.get("focus", [0.5, 0.5])
        x_expr = f"max(0,min(iw-ow,(({f0:.4f}*iw-ow/2)+({f1:.4f}-{f0:.4f})*iw*min(t,{dur:.4f})/{dur:.4f})))"
        grade = self.tones.get(shot.get("tone", "film"), self.tones["film"])
        cap = self.caption_path(shot)
        inputs = ["-ss", f"{shot['in']:.3f}", "-i", src,
                  "-loop", "1", "-framerate", str(cfg.FPS), "-i", os.path.join(self.base, "gradient.png")]
        if cap:
            inputs += ["-i", cap]
        fc = (f"[0:v]trim=start_frame=0:end_frame={N},setpts=PTS-STARTPTS,"
              f"crop=w={cw}:h={ch}:x='{x_expr}':y=0:exact=1,"
              f"scale={cfg.W}:{cfg.H}:flags=lanczos,setsar=1,{grade}[base];"
              f"[base][1:v]overlay=0:0[g0];")
        fc += ("[g0][2:v]overlay=0:0,fps=24,format=yuv420p[v]" if cap
               else "[g0]fps=24,format=yuv420p[v]")
        out_path = self.shot_path(shot)
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs + [
            "-filter_complex", fc, "-map", "[v]", "-frames:v", str(N), "-r", "24",
            "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
            "-video_track_timescale", "24000", out_path]
        run(cmd)
        got = nb_frames(out_path)
        if got != N:
            raise SystemExit(f"FRAME MISMATCH {shot['id']}: expected {N} got {got}")
        print(f"ok {shot['id']} {N}f")

    def render_photo(self, shot):
        cfg = self.cfg
        photo = os.path.join(self.base, "photos", shot["src"] + ".png")
        N = shot["frames"]
        z0, z1 = shot.get("zoom", [1.0, 1.08])
        grade = self.tones.get(shot.get("tone", "photo"), self.tones["photo"])
        cap = self.caption_path(shot)
        inputs = ["-i", photo,
                  "-loop", "1", "-framerate", str(cfg.FPS), "-i", os.path.join(self.base, "gradient.png")]
        if cap:
            inputs += ["-i", cap]
        z_expr = f"{z0:.4f}+({z1:.4f}-{z0:.4f})*on/{N}"
        fc = (f"[0:v]scale={cfg.W * 2}:{cfg.H * 2}:flags=lanczos,"
              f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={N}:s={cfg.W}x{cfg.H}:fps={cfg.FPS},"
              f"setsar=1,{grade}[base];[base][1:v]overlay=0:0[g0];")
        fc += ("[g0][2:v]overlay=0:0,fps=24,format=yuv420p[v]" if cap
               else "[g0]fps=24,format=yuv420p[v]")
        out_path = self.shot_path(shot)
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs + [
            "-filter_complex", fc, "-map", "[v]", "-frames:v", str(N), "-r", "24",
            "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
            "-video_track_timescale", "24000", out_path]
        run(cmd)
        got = nb_frames(out_path)
        if got != N:
            raise SystemExit(f"FRAME MISMATCH {shot['id']}: expected {N} got {got}")
        print(f"ok {shot['id']} {N}f")

    def render_black(self, shot):
        cfg = self.cfg
        N = shot["frames"]
        dur = N / cfg.FPS
        out_path = self.shot_path(shot)
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
               "-f", "lavfi", "-i", f"color=c=black:s={cfg.W}x{cfg.H}:r=24:d={dur:.4f}",
               "-frames:v", str(N), "-r", "24", "-an", "-c:v", "libx264", "-preset", "fast",
               "-crf", "16", "-pix_fmt", "yuv420p", "-video_track_timescale", "24000", out_path]
        run(cmd)
        got = nb_frames(out_path)
        if got != N:
            raise SystemExit(f"FRAME MISMATCH {shot['id']}: expected {N} got {got}")
        print(f"ok {shot['id']} {N}f")

    def render_shot(self, shot):
        out_path = self.shot_path(shot)
        if os.path.exists(out_path) and not self.force:
            return out_path
        kind = shot["kind"]
        if kind == "video":
            self.render_video(shot)
        elif kind == "photo":
            self.render_photo(shot)
        else:
            self.render_black(shot)
        return out_path

    def _audio_fades(self, shot, dur):
        """Source-aware fade in/out so music/dialogue never stops abruptly."""
        fi, fo = shot.get("audio_fade_in"), shot.get("audio_fade_out")
        if fi is None or fo is None:
            src = shot["src"]
            table = getattr(self.cfg, "AUDIO_FADES", {}) or {}
            defaults = {"singing": (0.40, 1.00), "music": (0.30, 0.80), "dialogue": (0.12, 0.45)}
            buckets = {
                "singing": ("beyond_sea", "danny_1983", "teresa_sweet", "anita_farewell"),
                "music": ("shaolin_opening", "little_zombie", "dahua_kiss"),
                "dialogue": ("dahua_confess", "comedy_king", "datimes_ling", "dahua_spring",
                             "lam_redrope", "better_tomorrow", "farewell_concubine",
                             "chinese_ghost", "rouge", "wongmeiling_orig"),
            }
            d_in, d_out = table.get(src) or (0.15, 0.55)
            for kind, names in buckets.items():
                if src in names:
                    d_in, d_out = table.get(kind, defaults[kind])
                    break
            fi = d_in if fi is None else fi
            fo = d_out if fo is None else fo
        return min(fi, dur * 0.4), min(fo, dur * 0.45)

    # -- audio: place each shot's original sound at its exact position --------
    def build_audio(self):
        cfg = self.cfg
        if getattr(cfg, "AUDIO_MODE", "original") == "silent":
            print("AUDIO_MODE=silent -> no audio track")
            return None
        out = os.path.join(self.base, "audio_track.m4a")
        t_total = cfg.TOTAL_FRAMES / cfg.FPS
        shots = [s for s in cfg.SHOTS if s["kind"] == "video"]
        # Merge contiguous shots that share audio_group into one continuous audio slice.
        groups = []
        for s in shots:
            if (s.get("audio_group") and groups
                    and groups[-1].get("audio_group") == s["audio_group"]
                    and groups[-1]["src"] == s["src"]
                    and groups[-1]["start_frame"] + groups[-1]["frames"] == s["start_frame"]
                    and abs(groups[-1]["in"] + groups[-1]["frames"] / cfg.FPS - s["in"]) < 0.02):
                g = dict(groups[-1])
                g["frames"] += s["frames"]
                if "audio_fade_out" in s:
                    g["audio_fade_out"] = s["audio_fade_out"]
                groups[-1] = g
                continue
            groups.append(dict(s))

        inputs, parts, labels, skipped = [], [], [], []
        k = 0
        for s in groups:
            srcp = self.audio_source_for(s)
            if srcp is None:
                skipped.append(s["id"])
                continue
            dur = s["frames"] / cfg.FPS
            ms = int(round(s["start_frame"] / cfg.FPS * 1000))
            fi, fo = self._audio_fades(s, dur)
            fo = max(0.05, min(fo, dur - 0.05))
            fade_out_at = max(fi + 0.05, dur - fo)
            inputs += ["-ss", f"{s['in']:.4f}", "-t", f"{dur + 0.3:.4f}", "-i", srcp]
            parts.append(
                f"[{k}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"apad=pad_dur=0.5,atrim=start=0:duration={dur:.4f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fi:.3f},afade=t=out:st={fade_out_at:.3f}:d={fo:.3f},"
                f"loudnorm=I=-18:TP=-2:LRA=11,aresample=48000,adelay={ms}:all=1[a{k}]")
            labels.append(f"[a{k}]")
            k += 1
        print("audio clips:", k, "| silent shots:", skipped)
        if k == 0:
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                   "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                   "-t", f"{t_total:.6f}", "-ar", "48000", "-ac", "2",
                   "-c:a", "aac", "-b:a", "128k", out]
            run(cmd)
        else:
            fc = ";".join(parts)
            if k > 1:
                fc += ";" + "".join(labels) + f"amix=inputs={k}:duration=longest:normalize=0:dropout_transition=0,apad=pad_dur=3[aout]"
            else:
                fc += f";{labels[0]}apad=pad_dur=3[aout]"
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs + [
                "-filter_complex", fc, "-map", "[aout]", "-t", f"{t_total:.6f}",
                "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", out]
            run(cmd)
        dur = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", out], text=True).strip()
        print("audio track:", out, "duration", dur)
        return out

    # -- concat + final overlay pass -----------------------------------------
    def concat_and_finish(self):
        cfg = self.cfg
        shots = sorted(cfg.SHOTS, key=lambda s: s["start_frame"])
        lst = os.path.join(self.base, "concat.txt")
        with open(lst, "w", encoding="utf-8") as f:
            for s in shots:
                p = self.shot_path(s)
                if not os.path.exists(p):
                    raise SystemExit("missing shot " + p)
                f.write(f"file '{os.path.abspath(p)}'\n")
        base = os.path.join(self.base, "timeline_base.mp4")
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
             "-i", lst, "-c", "copy", "-video_track_timescale", "24000", base])
        got = nb_frames(base)
        print("base frames:", got)
        if got != cfg.TOTAL_FRAMES:
            raise SystemExit(f"BASE FRAME MISMATCH: {got} != {cfg.TOTAL_FRAMES}")

        audio = self.build_audio()
        t_total = cfg.TOTAL_FRAMES / cfg.FPS
        t_op = getattr(cfg, "OPENING_END_FRAME", min(cfg.TOTAL_FRAMES, 288)) / cfg.FPS
        t_end1 = getattr(cfg, "ENDING_START_FRAME", cfg.TOTAL_FRAMES - 251) / cfg.FPS
        t_end2 = getattr(cfg, "CLOSING_START_FRAME", cfg.TOTAL_FRAMES - 61) / cfg.FPS
        t_op = max(0.5, min(t_op, t_total))
        t_end1 = max(0.5, min(t_end1, t_total))
        t_end2 = max(t_end1, min(t_end2, t_total))

        def fade_chain(win_start, win_end, max_in=1.0, max_out=1.4):
            span = max(0.2, win_end - win_start)
            fi_st = win_start + min(0.6, span * 0.15)
            fi_d = min(max_in, max(0.2, span * 0.22))
            fo_d = min(max_out, max(0.2, span * 0.25))
            fo_st = max(fi_st + fi_d + 0.05, win_end - fo_d)
            fo_d = max(0.2, win_end - fo_st)
            return fi_st, fi_d, fo_st, fo_d

        inputs = ["-i", base]
        filter_parts = ["[0:v]null[base0]"]   # no fade-in from black: first frame keeps picture
        cur = "base0"
        idx = 1
        overlays = []
        title = os.path.join(self.base, "texts", "title.png")
        if os.path.exists(title):
            fi_st, fi_d, fo_st, fo_d = fade_chain(0.0, t_op)
            overlays.append((title,
                             f"fade=in:st={fi_st:.3f}:d={fi_d:.3f}:alpha=1,fade=out:st={fo_st:.3f}:d={fo_d:.3f}:alpha=1",
                             0.0, t_op))
        ending = os.path.join(self.base, "texts", "ending.png")
        if os.path.exists(ending):
            fi_st, fi_d, fo_st, fo_d = fade_chain(t_end1, t_end2)
            overlays.append((ending,
                             f"fade=in:st={fi_st:.3f}:d={fi_d:.3f}:alpha=1,fade=out:st={fo_st:.3f}:d={fo_d:.3f}:alpha=1",
                             t_end1, t_end2))
        closing = os.path.join(self.base, "texts", "closing.png")
        if os.path.exists(closing):
            span = max(0.2, t_total - t_end2)
            fi_st = t_end2 + min(0.3, span * 0.15)
            fi_d = min(1.0, max(0.2, span * 0.35))
            # no fade-out: last frame keeps the dimmed picture + closing text (never pure black)
            overlays.append((closing, f"fade=in:st={fi_st:.3f}:d={fi_d:.3f}:alpha=1", t_end2, t_total))
        for path, fades, en0, en1 in overlays:
            inputs += ["-loop", "1", "-framerate", "24", "-i", path]
            nxt = f"v{idx}"
            filter_parts.append(f"[{idx}:v]format=rgba,{fades}[ov{idx}]")
            filter_parts.append(
                f"[{cur}][ov{idx}]overlay=0:0:enable='between(t,{en0:.3f},{en1:.3f})'[{nxt}]")
            cur = nxt
            idx += 1
        filter_parts.append(f"[{cur}]format=yuv420p[outv]")  # no fade-out to black

        maps = ["-map", "[outv]"]
        if audio:
            audio_idx = idx
            inputs += ["-i", audio]
            a_fo = min(2.0, max(0.5, t_total * 0.25))
            filter_parts.append(
                f"[{audio_idx}:a]afade=t=in:st=0:d=0.6,"
                f"afade=t=out:st={max(0.0, t_total - a_fo):.3f}:d={a_fo:.3f},aresample=48000[aout]")
            maps += ["-map", "[aout]"]

        out = getattr(cfg, "OUTPUT_FILE", "./final_mv.mp4")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        cmd = (["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs +
               ["-filter_complex", ";".join(filter_parts)] + maps +
               ["-frames:v", str(cfg.TOTAL_FRAMES), "-t", f"{t_total:.6f}", "-r", "24",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"])
        if audio:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
        else:
            cmd += ["-an"]
        cmd += ["-movflags", "+faststart", out]
        run(cmd)
        got = nb_frames(out)
        print("final frames:", got, "->", out)
        if got != cfg.TOTAL_FRAMES:
            raise SystemExit("FINAL FRAME MISMATCH")
        return out

    # -- manifest -------------------------------------------------------------
    def write_manifest(self):
        cfg = self.cfg
        labels = getattr(cfg, "SOURCE_LABELS", {}) or {}
        rows = []
        for s in cfg.SHOTS:
            r = {k: s.get(k) for k in ("id", "chapter", "kind", "frames", "start_frame", "tone")}
            r["duration_seconds"] = round(s["frames"] / cfg.FPS, 4)
            if s["kind"] == "video":
                title, prov = labels.get(s["src"], (s["src"], "public clip"))
                asrc = self.audio_source_for(s)
                r.update({
                    "source_file": os.path.join(getattr(cfg, "CLIP_DIR", "./clips"), s["src"] + ".mp4"),
                    "source_inpoint": s["in"],
                    "source_outpoint": round(s["in"] + s["frames"] / cfg.FPS, 3),
                    "focus_x": s.get("focus", [0.5, 0.5]),
                    "title": title, "provenance": prov,
                    "audio_source": os.path.relpath(asrc, os.getcwd()) if asrc else None,
                })
            elif s["kind"] == "photo":
                ph = getattr(cfg, "PHOTOS", {}).get(s["src"], {})
                r.update({
                    "source_file": os.path.join(getattr(cfg, "PHOTO_DIR", "./photos/raw"), ph.get("src", s["src"])),
                    "source_inpoint": 0,
                    "focus_x": ph.get("fx", 0.5), "focus_y": ph.get("fy", 0.5),
                    "provenance": ph.get("provenance", "public web image; verify source/licence"),
                    "audio_source": None,
                })
            else:
                r.update({"source_file": "black", "provenance": "generated black card", "audio_source": None})
            cap = s.get("caption")
            cards = getattr(cfg, "CARDS", {})
            films = getattr(cfg, "FILM_CAPTIONS", {})
            if cap and cap in cards:
                r["caption_text"] = " / ".join(l[0] for l in cards[cap])
            elif cap and cap in films:
                val = films[cap]
                r["caption_text"] = " · ".join(x for x in (val if isinstance(val, tuple) else (val,)) if x)
            rows.append(r)
        manifest = {
            "title": getattr(cfg, "TITLE", "cinematic MV"),
            "output": getattr(cfg, "OUTPUT_FILE", "./final_mv.mp4"),
            "fps": cfg.FPS, "width": cfg.W, "height": cfg.H,
            "total_frames": cfg.TOTAL_FRAMES, "duration_seconds": round(cfg.TOTAL_FRAMES / cfg.FPS, 6),
            "audio_strategy": getattr(cfg, "AUDIO_STRATEGY",
                                      "original clip sound/dialogue at timeline positions; photo segments silent"),
            "layout_rule": "full-bleed 9:16, single image per shot, no split-screen/collage/letterbox",
            "shots": rows,
        }
        path = os.path.join(self.base, "manifest.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=1)
        print("manifest written:", path, len(rows), "shots")


def main():
    ap = argparse.ArgumentParser(description="Render cinematic MV from mv_config.py")
    ap.add_argument("--config", default="./mv_config.py")
    ap.add_argument("--force", action="store_true", help="re-render existing shots")
    ap.add_argument("--only", help="comma-separated shot ids or chapters (no assembly)")
    ap.add_argument("--finish", action="store_true", help="concat existing shots + build audio + final encode")
    ap.add_argument("--audio-only", action="store_true", help="only rebuild audio track")
    ap.add_argument("--manifest", action="store_true", help="only write manifest")
    args = ap.parse_args()

    pipe = Pipeline(args.config, force=args.force)
    if args.manifest:
        pipe.write_manifest()
        return
    if args.audio_only:
        pipe.build_audio()
        return
    if args.finish:
        pipe.write_manifest()
        pipe.concat_and_finish()
        return
    shots = pipe.cfg.SHOTS
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        shots = [s for s in shots if s["id"] in wanted or s["chapter"] in wanted]
    for s in shots:
        pipe.render_shot(s)
    if not args.only:
        pipe.write_manifest()
        pipe.concat_and_finish()


if __name__ == "__main__":
    main()
