# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.1] - 2026-12-21

### Changed

- Late-life memorial portraits are now held for about **2 seconds** (48 frames @ 24 fps), matching young portraits. The saved screen time is reallocated to film footage so the total runtime stays unchanged.
- Updated `SKILL.md`, both READMEs and the case study to reflect the 2-second late-life portrait rule (example project now has 79 shots, still 5243 frames / 3:38.458 s).

## [1.0.0] - 2026-12-21

### Added

- `SKILL.md`: end-to-end Claude Code skill playbook for cinematic MV production,
  including the four practical hard rules (short stills, gentle audio fades,
  complete classic dialogue, non-black first/last frames).
- 14 reusable scripts under `scripts/`:
  - retrieval: `bili_search.py`, `bili_download.py`, `fetch_photos.py`
  - review: `photo_sheets.py`, `clip_sheet.py`, `dense_sheet.py`, `crop_test.py`,
    `review_shots.py`, `final_sheet.py`
  - dialogue timing: `asr_transcribe.py` (local faster-whisper)
  - pipeline: `mv_config.example.py`, `mv_assets.py`, `render_mv.py`,
    `validate_manifest.py`
- `references/case-80s-hk-nostalgia.md`: real-world 80s Hong Kong cinema
  nostalgia MV case study with verified dialogue timings and lessons learned.
- Bilingual documentation: `README.md` (English) and `README.zh-CN.md` (Chinese).
- MIT License.

[1.0.1]: https://github.com/niuwoai/cinematic-mv/releases/tag/v1.0.1
[1.0.0]: https://github.com/niuwoai/cinematic-mv/releases/tag/v1.0.0
