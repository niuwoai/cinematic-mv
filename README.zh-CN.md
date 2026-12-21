# cinematic-mv

[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-6B4FBB)](SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.1-blue.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

[English](README.md) · **简体中文**

一个 **Claude Code 技能**：用真实电影片段、人物老照片和原片原声，制作或重剪电影感 MV（竖屏/横屏均可）。覆盖完整生产闭环——素材检索与下载、用本地语音识别核对经典台词时间码、竖屏裁切测试、原声音轨合成、FFmpeg 渲染与成片验收。

本技能提炼自一个真实项目：一支 3 分 38 秒的竖屏 80/90 年代港片怀旧 MV，包含《大话西游》《喜剧之王》《少林足球》《大时代》《僵尸先生》《英雄本色》《霸王别姬》《倩女幽魂》《胭脂扣》等经典镜头，以及多位已故演员的年轻/晚年照片对照和去世日期、年龄。

---

## 目录

- [这个技能解决什么问题](#这个技能解决什么问题)
- [四条不可违背的硬规则](#四条不可违背的硬规则)
- [工作流总览](#工作流总览)
- [仓库结构](#仓库结构)
- [环境要求](#环境要求)
- [安装](#安装)
- [快速开始](#快速开始)
- [脚本一览](#脚本一览)
- [渲染管线说明](#渲染管线说明)
- [配置速查](#配置速查)
- [验收清单](#验收清单)
- [已验证环境](#已验证环境)
- [实战案例](#实战案例)
- [常见问题速查](#常见问题速查)
- [内容版权与免责声明](#内容版权与免责声明)
- [参与贡献](#参与贡献)
- [许可证](#许可证)

---

## 这个技能解决什么问题

大多数「AI 做 MV」的失败方式都很固定：编造不存在的电影时间码、把经典台词拦腰截断、一张照片停到观众失去耐心、音乐硬切戛然而止、首尾帧一片漆黑被平台判定不合格。本技能把一次完整实战里验证过的做法固化下来：

- **真实、可核验的素材**——检索实际电影片段与人物照片，用联系表逐张审核，并保留来源元数据（`clips/_download_meta.json`、`photos/raw/meta.json`、镜头清单、`SOURCES.md`）。
- **本地台词核对**——用 faster-whisper 对源片段做转写，拿到逐句/逐词时间码；经典独白绝不凭印象截取。
- **竖屏优先的剪辑**——9:16 满屏裁切 + 逐镜头焦点跟踪，不做黑边、分屏、拼贴。
- **原片原声保留**——经典台词和现场演唱按帧级位置对齐，按音源类型设置淡入淡出，连续段落用 `audio_group` 合成一条不断开的音轨；照片段安静过渡。
- **可重渲染的配置工程**——唯一的 `mv_config.py` 管理全部镜头、字幕卡、叠加锚点和音频分组，改一处即可重渲染。

---

## 四条不可违背的硬规则

这四条来自反复的审片反馈，已写进渲染脚本、验收清单和 `SKILL.md`，是默认家规：

1. **静止照片要短，看清就跳走**
   - 年轻照：约 **2 秒**（姓名 + 生卒年）。
   - 晚年照：约 **2 秒**（姓名、生卒年、去世日期、享年/年仅），看清就切走。
   - 歌星纪念卡：总共 **5 秒左右曝光**，例如演唱镜头后叠 2.5 秒卡片 + 照片 2.5 秒卡片。
   - 群像：每人约 **1.5 秒**；李小龙这类三图共卡：合计 4–5 秒。
2. **声音绝不能戛然而止**
   - 保留原片对白与演唱原声，不要整片静音。
   - 演唱/音乐：淡入约 0.35–0.4 秒、淡出约 0.8–1.0 秒；片尾音乐淡出约 2.0 秒。
   - 对白：淡入约 0.10–0.15 秒、淡出约 0.45–0.6 秒。
   - 同一段连续台词/演唱被拆成多个画面切点（反应镜头、切换字幕）时，用 `audio_group` 合并成一条连续音轨，只在整段首尾淡化，切点处不能出现音量凹陷。
3. **经典台词一句都不能掐断**
   - 切之前必须确认完整句子的起止时间：用 `asr_transcribe.py`（本地离线）或可核验的时间码。
   - 例：《大话西游》完整告白在 1905 片段里是 7.5–52.8 秒（1087 帧 @24fps），包含「你的剑在我的咽喉上割下去吧……不用再犹豫了」和「我希望是……一万年」。如果只取 25–36 秒，首尾两句都会被切掉。
   - 宁可重新分配整片时长，也不牺牲经典台词。
4. **首帧、尾帧不能是纯黑**
   - 不做整段 `fade=t=in` / `fade=t=out` 到黑。
   - 第一帧直接显示画面（标题可在画面上淡入）。
   - 片尾落在画面上（大漠、城墙、远景）；落款文字叠在**压暗的画面**上（文字卡 PNG 自带半透明黑罩），不用纯黑底卡收尾。

默认同时遵守：

- **全屏竖屏 9:16**——一个镜头只有一个完整连续画面，不分屏、不拼贴、不黑边填充、不拉伸。
- **文字少而精**——影片小标一行、人物事实卡（姓名/生卒/去世日期/年龄）、结尾一句点睛；不写大段悼词。
- **晚年照必须显示去世日期和享年/年仅。**

---

## 工作流总览

```mermaid
flowchart LR
    A["1. 搜索与下载<br/>B 站 · 图片检索"] --> B["2. 审核与定位<br/>联系表 · 密集抽帧 · 裁切测试"]
    B --> C["3. 核对台词<br/>本地 ASR 时间码"]
    C --> D["4. 编写时间线<br/>mv_config.py（整数帧）"]
    D --> E["5. 生成素材<br/>mv_assets.py → PNG 卡 · 渐变 · 9:16 照片"]
    E --> F["6. 渲染与合成<br/>render_mv.py → 镜头 · 音轨 · 叠加 · MP4"]
    F --> G["7. 验收与交付<br/>validate_manifest.py · ffprobe · 抽帧"]
```

---

## 仓库结构

```text
cinematic-mv/
├── SKILL.md                          # 完整 Claude Code 技能手册（中文）
├── README.md                         # 英文文档
├── README.zh-CN.md                   # 中文文档（本文件）
├── LICENSE                           # MIT 许可证
├── VERSION                           # 1.0.1
├── CHANGELOG.md                      # 版本记录
├── .gitignore
├── scripts/
│   ├── bili_search.py                # B 站视频搜索
│   ├── bili_download.py              # yt-dlp 封装：AVC 视频 + 独立音频
│   ├── fetch_photos.py               # 360 图片检索（Bing 回退）与下载
│   ├── photo_sheets.py               # 候选照片带编号联系表
│   ├── clip_sheet.py                 # 每个片段 24 帧总览
│   ├── dense_sheet.py                # 指定范围密集抽帧，定位切点
│   ├── crop_test.py                  # 9:16 中心/去字幕裁切预览
│   ├── review_shots.py               # 已渲染镜头起/中/尾帧检查表
│   ├── final_sheet.py                # 成片全时间轴抽帧总览
│   ├── asr_transcribe.py             # 本地 faster-whisper 转写 + 时间码
│   ├── mv_config.example.py          # 带注释的时间线配置模板
│   ├── mv_assets.py                  # 渐变、字幕 PNG、照片裁切
│   ├── render_mv.py                  # 逐镜头渲染、音轨、拼接、叠加、终编码
│   ├── validate_manifest.py          # 清单与来源校验
│   └── requirements.txt              # Python 依赖（yt-dlp、Pillow）
└── references/
    └── case-80s-hk-nostalgia.md      # 80 后港片 MV 实战复盘
```

`SKILL.md` 是给 Claude Code 使用的完整操作手册（中文）；本 README 面向人阅读，英文版与中文版结构一致。

---

## 环境要求

| 组件 | 说明 |
|---|---|
| `ffmpeg` / `ffprobe` | 较新的构建即可。Homebrew 精简版常常没有 `drawtext`/`subtitles`，本技能用 Pillow 渲染文字 PNG，再 overlay，因此不依赖它们。 |
| Python 3.10+ | 安装 `yt-dlp`、`Pillow`（见 `scripts/requirements.txt`）。 |
| 可选 ASR | `faster-whisper` + `numpy`，建议用 **Python 3.12** 单独建虚拟环境（`ctranslate2` wheel 对新版本 Python 跟进较慢）。 |
| 系统 | 在 macOS（Apple Silicon）上完整验证。Linux 可用，需安装中文字体（如 Noto Serif/Sans CJK）并调整 `FONT_SONG` / `FONT_SANS`。 |

---

## 安装

作为 Claude Code 技能安装：

```bash
git clone https://github.com/niuwoai/cinematic-mv.git ~/.claude/skills/cinematic-mv
```

已有目录则更新：

```bash
cd ~/.claude/skills/cinematic-mv && git pull
```

安装 Python 依赖（推荐虚拟环境）：

```bash
cd ~/.claude/skills/cinematic-mv
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt
```

可选：本地语音识别环境

```bash
python3.12 -m venv /tmp/asr
/tmp/asr/bin/pip install faster-whisper numpy
```

> 首次运行 ASR 会把所选模型（如 `small`）下载到 `/tmp/asr_models`，之后可完全离线使用。

---

## 快速开始

下面用 `python` 指代你的 Python 解释器，可替换为 `.venv/bin/python`。

### 1. 搜索并下载源片段

```bash
# 搜索 B 站视频（输出 BV 号、时长、播放量、标题）
python scripts/bili_search.py "大话西游 经典片段" "林正英 僵尸先生 片段" --top 8

# 下载 AVC 视频 + 独立音频 + 元数据
python scripts/bili_download.py --out ./clips <BV号或视频URL> [<BV号或视频URL> ...]
```

下载产物：

- `clips/<name>.mp4`：AVC 视频（无内嵌音轨）
- `clips/audio/<name>.m4a`：原始音频（B 站音频 CDN 报 SSL EOF 时自动回退到 `30216` 低码率格式）
- `clips/_download_meta.json`：URL、标题、时长、作者、分轨路径

### 2. 检索并审核人物照片

```bash
python scripts/fetch_photos.py --out ./photos/raw --per-query 7 \
  --group yammie "蓝洁瑛 年轻照片" "蓝洁瑛 大时代 剧照" "蓝洁瑛 晚年 照片" \
  --group ngmantat "吴孟达 年轻 剧照" "吴孟达 晚年 照片"

python scripts/photo_sheets.py --raw ./photos/raw --out ./photos/sheets --slug yammie
```

每张图片的搜索标题、来源页都写入 `photos/raw/meta.json`。务必目视审核联系表：搜索结果可能混入错误人物、带水印裁剪或模糊的 AI 放大图。

### 3. 审核片段、定位切点、测试竖屏裁切

```bash
python scripts/clip_sheet.py --out ./clips/sheets ./clips/*.mp4
python scripts/dense_sheet.py clips/dahua_confess.mp4 145.5 148.5 0.25 --out ./sheets
python scripts/crop_test.py clips/dahua_confess.mp4 --out ./crop_tests --points 130:0.36 135:0.50 138:0.70
```

### 4. 核对经典台词时间码（可选但强烈建议）

```bash
/tmp/asr/bin/python scripts/asr_transcribe.py clips/dahua_confess.mp4 --model small --words
```

脚本会先用 FFmpeg 转出 16 kHz 单声道 WAV，绕开部分 faster-whisper 版本的 PyAV 解码兼容问题。

### 5. 配置并渲染

```bash
cp scripts/mv_config.example.py ./mv_config.py     # 按注释修改镜头、卡片、照片、叠加锚点
python scripts/mv_assets.py --config ./mv_config.py
python scripts/render_mv.py --config ./mv_config.py
python scripts/validate_manifest.py ./mv_work/manifest.json --output ./final_mv.mp4
```

常用迭代命令：

```bash
# 只重渲染指定镜头（逗号分隔的镜头 id 或章节名）
python scripts/render_mv.py --config ./mv_config.py --force --only c1a1,c1a2,c2b

# 只重建原声音轨
python scripts/render_mv.py --config ./mv_config.py --audio-only

# 重写清单并重新拼接、合成音轨、叠加、终编码
python scripts/render_mv.py --config ./mv_config.py --finish
```

---

## 脚本一览

| 脚本 | 作用 | 常用参数 |
|---|---|---|
| `bili_search.py` | 通过公开搜索接口搜 B 站视频；带匿名 Cookie 与 HTTP 412 退避重试。 | `关键词...`、`--top`、`--pages`、`--delay`、`--json` |
| `bili_download.py` | 用 yt-dlp 分别下载 AVC 视频与 AAC 音频并记录元数据；音频 SSL EOF 时自动尝试低码率格式。 | `URL或BV...`、`--out`、`--name`、`--mode both\|video\|audio`、`--max-height` |
| `fetch_photos.py` | 360 图片搜索下载（Bing 回退），保留标题与来源页。 | `--out`、`--group SLUG QUERY...`、`--per-query`、`--engine` |
| `photo_sheets.py` | 生成候选照片带编号联系表。 | `--raw`、`--out`、`--slug` / `--all`、`--per-sheet` |
| `clip_sheet.py` | 每个片段生成 ~24 帧带时间码总览。 | 片段路径...、`--out`、`--frames`、`--cols` |
| `dense_sheet.py` | 指定时间范围密集抽帧，精确找切点。 | `clip`、`start`、`end`、`step`、`--out` |
| `crop_test.py` | 预览 9:16 中心裁切与去底部字幕裁切。 | `clip`、`--points TIME[:FOCUS]...`、`--trim` |
| `review_shots.py` | 已渲染镜头的起/中/尾帧检查表。 | `--dir`、`--out`、镜头 id 或 `--all` |
| `final_sheet.py` | 成片等间隔抽帧总览。 | `video`、`out`、`--start`、`--end`、`--step` |
| `asr_transcribe.py` | 本地 faster-whisper 转写，逐句/逐词时间码。 | `input`、`--model`、`--words`、`--language` |
| `mv_config.example.py` | 带注释的配置模板与字段说明。 | 复制为 `mv_config.py` |
| `mv_assets.py` | 生成底部渐变、影片小标、事实卡、片头/片尾/落款 PNG 与 9:16 照片。 | `--config`、`--skip-photos` |
| `render_mv.py` | 逐镜头渲染、音轨合成、拼接、叠加、终编码、写 `manifest.json`。 | `--config`、`--force`、`--only`、`--finish`、`--audio-only`、`--manifest` |
| `validate_manifest.py` | 校验帧连续性、总帧数、源出点、音频来源、成片帧数。 | `manifest`、`--output` |

---

## 渲染管线说明

### 1. 帧级时间线

`mv_config.py` 用整数帧描述每个镜头，`start_frame` 自动顺序累计，并断言总和等于 `TOTAL_FRAMES`。例如 24fps × 218.458333s = **5243 帧**。

### 2. 画面与字幕

- 每个视频镜头按 `focus: [f0, f1]` 做 9:16 裁切（可缓慢平移焦点），Lanczos 放大，按 tone 调色（film / photo / oldphoto / group），再叠两层：
  1. 底部渐变到纯黑，盖住原片烧录字幕并托住文字；
  2. Pillow 生成的透明字幕 PNG（不依赖 `drawtext`）。
- 照片先按焦点裁成 9:16 并放大 1.5×，再用 `zoompan` 做轻微慢推。
- 全部以目标画布（默认 **1080×1920**、24fps）输出 H.264 `yuv420p`，`-frames:v N` 精确卡帧数。

### 3. 原声音轨

音轨单独一次性合成：

- 每个镜头（或合并后的 `audio_group`）按精确时长截取、按音源类型淡入淡出、响度归一到 `I=-18 LUFS / TP=-2 dB`，用 `adelay` 放到帧级起点，再 `amix normalize=0` 混合。
- 照片段自然静音，但前一段声音会先平滑渐弱。
- 不直接用 AAC 拼接，避免各段编码 priming 累计造成音画漂移。

### 4. 最终合成

- 所有镜头规格一致，用 concat demuxer 流拷贝拼接。
- 片头标题、结尾致谢、落款依次以 alpha 淡入叠加。**没有从黑场淡入、也没有向黑场淡出**；落款 PNG 自带半透明黑罩，最后一帧仍是可见画面。
- 音频整体淡入 0.6 秒、淡出最多 2.0 秒，编码 AAC 192kbps / 48kHz 立体声；MP4 使用 `+faststart`。

---

## 配置速查

`mv_config.py` 顶层配置：

| 配置项 | 含义 |
|---|---|
| `FPS`、`W`、`H`、`TOTAL_FRAMES` | 画布与总帧数预算。 |
| `WORK_DIR`、`CLIP_DIR`、`AUDIO_DIR`、`PHOTO_DIR` | 生成目录、片段目录、独立音频目录、照片候选目录。 |
| `OUTPUT_FILE` | 最终 MP4 路径（相对运行目录）。 |
| `AUDIO_MODE` | `original`（保留片段原声，照片静音）或 `silent`（完全无音轨）。 |
| `AUDIO_FADES` | 可选的音源/类别淡入淡出覆盖表。 |
| `OPENING_END_FRAME`、`ENDING_START_FRAME`、`CLOSING_START_FRAME` | 叠加文字的时间锚点（帧）。 |
| `FONT_SONG`、`FONT_SANS`、`GRADIENT_STOPS` | 字体与底部遮罩。 |
| `FILM_CAPTIONS`、`CARDS`、`TEXT_CARDS` | 单行影片小标、事实卡、片头/结尾/落款卡。 |
| `PHOTOS` | `{key: {src, fx, fy, trim_bottom}}` 焦点与可选去水印裁剪。 |
| `SOURCE_LABELS` | 可选，写入 `manifest.json` 的片名/来源字段。 |

镜头字段：

| 字段 | 适用类型 | 含义 |
|---|---|---|
| `id`、`chapter`、`frames` | 全部 | 镜头 id 与精确帧数；`start_frame` 自动计算。 |
| `kind` | 全部 | `video`、`photo` 或 `black`。 |
| `src`、`in` | video | `CLIP_DIR` 中的片段名与源入点（秒）。 |
| `focus: [f0, f1]` | video | 0..1 源画面宽度上的裁切中心；可缓慢平移。 |
| `src`、`zoom: [z0, z1]` | photo | 预处理照片 key 与慢推范围。 |
| `tone` | 全部 | `film`、`photo`、`oldphoto`、`group` 或 `black`。 |
| `caption` | 全部 | `FILM_CAPTIONS` 或 `CARDS` 的 key，或 `null`。 |
| `audio_group` | video | 相邻且同组的镜头合并为一条连续音轨。 |
| `audio_fade_in` / `audio_fade_out` | video | 单镜头覆盖默认淡化时长（秒）。 |

静帧时长参考：

| 卡片类型 | 时长 |
|---|---|
| 年轻照（姓名 + 生卒年） | 2.0 秒（48 帧 @24fps） |
| 晚年照（+ 去世日期 + 年龄） | 2.0 秒（48 帧 @24fps） |
| 歌星纪念卡 | 演唱镜头叠卡 2.5 秒 + 照片 2.5 秒 = 5 秒曝光 |
| 多图共卡（如李小龙 3 图） | 合计 4–5 秒 |
| 卡片叠在镜头上 + 短照片 | 合计约 6 秒曝光 |
| 群像 6 人 | 每人约 1.5 秒（35 帧） |

---

## 验收清单

渲染完成后执行：

```bash
# 流信息、时长、帧数
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,pix_fmt,sample_rate,channels -of json final_mv.mp4

# 完整解码
ffmpeg -hide_banner -loglevel error -i final_mv.mp4 -f null -

# 音量与静音区间
ffmpeg -hide_banner -i final_mv.mp4 -af volumedetect -vn -f null -
ffmpeg -hide_banner -i final_mv.mp4 -af silencedetect=noise=-45dB:d=0.6 -vn -f null -

# 画面复核
python scripts/review_shots.py --dir ./mv_work/shots --out check.jpg --all
python scripts/final_sheet.py final_mv.mp4 overview.jpg --step 5.5

# 清单校验
python scripts/validate_manifest.py ./mv_work/manifest.json --output final_mv.mp4
```

同时人工检查：

- **首帧和尾帧不是纯黑**——抽出第 0 帧和最后一帧检查（或比较平均亮度）。
- **每个镜头的起/中/尾帧**没有黑帧、没有切点串入下一个镜头、没有切掉半张脸、没有残留原字幕/水印、没有分屏拼贴。
- **经典台词完整**——用 ASR 抽检或人工复听。
- **音乐过渡自然**——没有突然的音量断崖；连续段落在画面切点处没有音量凹陷。
- **静帧时长**符合上表，没有照片长时间不动。
- **卡片事实**：姓名、生卒年、去世日期、年龄均经可靠来源核对。

---

## 已验证环境

- macOS（Apple Silicon）、zsh
- Homebrew `ffmpeg` / `ffprobe`（配合 Pillow 渲染 PNG 字幕，不依赖 `drawtext`）
- Python 3.15 虚拟环境 + `yt-dlp 2026.12.12`、`Pillow`
- Python 3.12 虚拟环境 + `faster-whisper 1.2.1`、`numpy` 用于 ASR
- 真实项目：79 个镜头、5243 帧、3:38.458、1080×1920 H.264 + AAC；完整解码通过，清单校验 0 错误

---

## 实战案例

详见 [`references/case-80s-hk-nostalgia.md`](references/case-80s-hk-nostalgia.md)，记录了 80 后港片怀旧 MV 的完整复盘：

- 79 个镜头的最终结构与帧预算；
- 经 ASR 核对的《大话西游》告白时间码（含「剑在咽喉」「一万年」）；
- 如何缩短静帧同时保证能读清；
- 为什么需要 `audio_group` 与分音源淡化；
- 一路踩过的坑（水印、烧录卡拉 OK 字幕、搜错人物照片、尾帧串镜、首尾黑场）与修复方式。

---

## 常见问题速查

| 现象 | 原因 / 处理 |
|---|---|
| `Unrecognized option 'filter_complex_script'` | 精简版 FFmpeg 不支持；改用 `-filter_complex "$(<filter.txt)"`。 |
| `No such filter: 'drawtext'` | FFmpeg 无 FreeType；用 Pillow 生成字幕 PNG 再 overlay（本技能已内置）。 |
| B 站搜索 HTTP 412 | 带 `Referer` 与匿名 `buvid3` Cookie，查询间隔 2–2.5 秒，退避重试（`bili_search.py` 已处理）。 |
| B 站音频下载 SSL EOF | 自动回退音频格式 `30216`（`bili_download.py` 已处理）。 |
| YouTube 要求登录 | 优先用 B 站；确需时仅在用户授权下使用 `--cookies-from-browser`。 |
| 下载的视频没有声音 | 之前只下了视频流；运行 `bili_download.py --mode audio` 单独补音频。 |
| 原字幕重影透出来 | 底部渐变做到 100% 黑（约 0.88H 之后纯黑），或避开画面中部旁白字幕镜头；放大检查。 |
| 尾帧串入下一个镜头 | 用 `dense_sheet.py` 以 0.2 秒步长找切点，提前几帧结束。 |
| 经典台词被截断 | 用 `asr_transcribe.py` 找到完整句子边界；延长该段并重排全片；连续分段用 `audio_group`。 |
| 音乐切换突兀 | 检查各镜头淡化设置；连续段合并 `audio_group`；音乐淡出 0.8–1.0 秒、片尾 2.0 秒。 |
| 首/尾帧是黑的 | 去掉全局 fade in/out；结尾落在画面上；落款 PNG 用半透明黑罩而非纯黑底。 |
| `ffprobe -count_frames` 很久 | 它在完整解码计数，耐心等；或直接读取容器里的 `nb_frames`。 |

---

## 内容版权与免责声明

- 本仓库只包含**代码与文档**，不附带任何电影片段、音乐或明星照片。
- 网络公开可见并不等于取得再创作或传播授权。请记录素材来源，遵守平台规则与权利人要求，发布前确认相应许可。本技能不绕过 DRM、付费墙或登录限制。
- 台词时间码依赖具体片源版本，不同发行的片头、剪辑与时间点可能不同；请始终以自己实际下载的文件为准。
- 人物生卒与年龄请用可靠来源核对；存在争议时在字幕与来源文档中注明。

---

## 参与贡献

欢迎在 `niuwoai` 组织下提交 Issue 或 Pull Request。

1. 先开 Issue 描述遇到的流程缺口或 bug（附操作系统与 FFmpeg 版本）。
2. 脚本保持轻依赖（Python + FFmpeg + Pillow，可选 faster-whisper），并在 docstring 中写清用法示例。
3. 改动渲染管线后，请用一个小型合成素材重跑冒烟流程（`mv_assets.py` → `render_mv.py` → `validate_manifest.py`），并确认首尾帧非黑、帧数准确。
4. 行为或约定变化时，同步更新 `README.md`、`README.zh-CN.md`、`SKILL.md` 与 `CHANGELOG.md`。

---

## 许可证

[MIT](LICENSE) © 2026 niuwoai
