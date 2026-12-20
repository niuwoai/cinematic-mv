# cinematic-mv

> Claude Code skill：从真实电影片段、人物照片与原片原声，制作/重剪可播放的电影感 MV（竖屏或横屏），覆盖素材检索、下载、台词时间码核对、竖屏裁切、原声音轨合成、FFmpeg 渲染与验收。

[![skill](https://img.shields.io/badge/Claude%20Code-skill-blue)](SKILL.md)

## 功能

- **SKILL.md**：完整工作流与硬规则，含四条实战铁律：
  1. 静帧照片要短（年轻照 2s、晚年照 4.5–5s、群像 ~1.5s/人，看清就跳走）
  2. 音乐/原声不戛然而止（演唱淡出 1.0s、音乐 0.8s、片尾 2.0s，连续段合并 `audio_group`）
  3. 经典台词一句不掐断（用本地 ASR 核对完整起止，按反应镜头分段但保持音频连续）
  4. 首帧/尾帧不能纯黑（首帧直接显示画面，结尾落在压暗的画面上，不做黑场淡入淡出）
- **scripts/**：14 个可直接运行的脚本（Python 3 + ffmpeg/ffprobe + yt-dlp + Pillow），全部经实际项目验证。
- **references/**：80 后港片怀旧 MV 的实战复盘（《大话西游》完整告白时间码、静帧时长表、踩坑与验收记录）。

## 安装

作为 Claude Code 技能安装：

```bash
git clone https://github.com/niuwoai/cinematic-mv.git ~/.claude/skills/cinematic-mv
```

或在已有技能目录拉取更新：

```bash
cd ~/.claude/skills/cinematic-mv && git pull
```

依赖：

- `ffmpeg` / `ffprobe`（建议完整构建；无 `drawtext` 也可用，本技能用 Pillow 生成字幕 PNG）
- Python 3.10+：`pip install -r scripts/requirements.txt`（`yt-dlp`、`Pillow`）
- 可选：本地 ASR（`asr_transcribe.py`）建议用 Python 3.12 单独建环境安装 `faster-whisper` 与 `numpy`

## 快速开始

```bash
# 1) 搜索并下载素材（B 站：视频 + 独立音频）
python scripts/bili_search.py "大话西游 经典片段" "林正英 僵尸先生 片段" --top 8
python scripts/bili_download.py --out ./clips <BV号或视频URL>   # 可一次传多个

# 2) 搜索人物照片并用联系表审核
python scripts/fetch_photos.py --out ./photos/raw --group yammie "蓝洁瑛 年轻照片" "蓝洁瑛 晚年 照片"
python scripts/photo_sheets.py --raw ./photos/raw --out ./photos/sheets --slug yammie

# 3) 审核镜头 / 精确切点 / 竖屏焦点
python scripts/clip_sheet.py --out ./clips/sheets ./clips/*.mp4
python scripts/dense_sheet.py clips/dahua_confess.mp4 145.5 148.5 0.25 --out ./sheets
python scripts/crop_test.py clips/dahua_confess.mp4 --out ./crop_tests --points 130:0.36 135:0.50

# 4) 可选：用本地 ASR 核对经典台词完整起止
python3.12 -m venv /tmp/asr && /tmp/asr/bin/pip install faster-whisper numpy
/tmp/asr/bin/python scripts/asr_transcribe.py clips/dahua_confess.mp4 --model small --words

# 5) 配置时间线 → 生成素材 → 渲染 → 校验
cp scripts/mv_config.example.py ./mv_config.py    # 按注释修改
python scripts/mv_assets.py --config ./mv_config.py
python scripts/render_mv.py --config ./mv_config.py
python scripts/validate_manifest.py ./mv_work/manifest.json --output ./final_mv.mp4
```

## 脚本一览

| 脚本 | 用途 |
|---|---|
| `bili_search.py` | B 站视频搜索（Referer + 匿名 cookie + 412 重试） |
| `bili_download.py` | yt-dlp 封装：AVC 视频与独立音频分轨下载（含 B 站 `30216` 回退） |
| `fetch_photos.py` | 360 图片搜索下载（Bing 回退），记录标题/来源页 |
| `photo_sheets.py` | 候选照片带编号联系表 |
| `clip_sheet.py` | 视频片段 24 帧总览联系表 |
| `dense_sheet.py` | 指定时间范围密集抽帧，精确定位切点 |
| `crop_test.py` | 9:16 裁切预览（中心 / 去底部字幕两种） |
| `review_shots.py` | 已渲染镜头起/中/尾帧检查表 |
| `final_sheet.py` | 成片全时间轴抽帧总览 |
| `asr_transcribe.py` | 本地 faster-whisper 台词转写与词级时间码 |
| `mv_config.example.py` | 配置模板（镜头/照片/卡片/叠加锚点/音频） |
| `mv_assets.py` | 生成渐变、字幕 PNG、片头/片尾/落款卡与 9:16 照片 |
| `render_mv.py` | 逐镜头渲染、原声音轨（分组+淡化）、拼接、叠加、终编码、manifest |
| `validate_manifest.py` | 校验帧连续性、出点、音频来源与成片帧数 |

## 设计要点

- **配置驱动**：`mv_config.py` 是唯一时间线事实来源；所有镜头按整数帧排布，`start_frame` 自动连续累计，总和必须等于 `TOTAL_FRAMES`。
- **字幕 PNG 叠加**：不依赖 `drawtext`，中文排版用 Pillow 生成透明 PNG 再 overlay，底部渐变到纯黑以盖住原片烧录字幕。
- **单次音轨构建**：按镜头起点 `adelay` + `amix` 合成原声，避免 AAC 拼接漂移；`audio_group` 合并同一连续台词/演唱的多个分镜。
- **竖屏全屏单画面**：逐镜头 `crop` + 动态 `focus`，不使用分屏、拼接或黑边填充。
- **首尾非黑**：首帧直接显示画面；结尾落在压暗的画面 + 落款（closing PNG 自带半透明黑罩）。

## 目录结构

```text
cinematic-mv/
├── SKILL.md
├── README.md
├── scripts/
│   ├── bili_search.py
│   ├── bili_download.py
│   ├── fetch_photos.py
│   ├── photo_sheets.py
│   ├── clip_sheet.py
│   ├── dense_sheet.py
│   ├── crop_test.py
│   ├── review_shots.py
│   ├── final_sheet.py
│   ├── asr_transcribe.py
│   ├── mv_config.example.py
│   ├── mv_assets.py
│   ├── render_mv.py
│   ├── validate_manifest.py
│   └── requirements.txt
└── references/
    └── case-80s-hk-nostalgia.md
```

## 注意

- 素材来自公开网络平台时，公开可访问不等于取得再创作/传播授权；请记录来源并在发布前按平台与权利人要求确认。本技能不绕过 DRM、登录或付费墙。
- 经典台词时间码应以实际片源 + ASR/人工复核为准；不同发行版本片头、剪辑与时间点可能不同。
- 人物生卒与年龄请以可靠来源核对；有争议口径在字幕与来源文档中注明。
