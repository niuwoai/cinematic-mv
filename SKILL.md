---
name: cinematic-mv
description: Create, re-edit, or plan cinematic music videos (MV) from real movie excerpts, footage, photos and original clip audio; includes verified workflows and scripts for Bilibili/image retrieval, local ASR dialogue timing, vertical crop testing, original-audio mixing, rendering and verification.
---

# 电影感 MV 制作

交付的是围绕歌曲/主题建立情绪叙事的可播放电影感视频，不只是插画、幻灯片、分镜文档或套模板。先识别**素材类型、目标观众、歌曲/音频版本和发布平台**，再决定制作手段。

> 本技能附带的 `scripts/` 是经过实战验证的可复用工具：B 站搜索/下载、图片检索与联系表、镜头抽帧与竖屏裁切测试、本地 ASR 台词时间码、配置驱动渲染、清单校验。

## 0. 四条不可违背的硬规则（实战反复确认）

1. **静止照片要短，看清就跳走**
   - 年轻照：约 **2 秒**（姓名 + 生卒年）。
   - 晚年照：约 **4.5–5 秒**（姓名 + 生卒年 + 去世日期 + 享年/年仅），够读完就切走。
   - 歌星单张纪念照：总共给 **5 秒左右曝光**——可把 5 秒拆成「镜头后 2.5 秒卡片 + 照片 2.5 秒卡片」，不要整张停 7–10 秒。
   - 群像：每人约 **1.5 秒**；李小龙这类多图共卡：3 张共 4–5 秒。
   - 用户明确反感一张照片长时间不动；宁可多放电影镜头，也不要靠拉长静帧凑时长。

2. **音乐/原声不能戛然而止**
   - 不要整片静音，也不要每个镜头硬切声音；保留原片经典台词、现场演唱/原声。
   - 演唱/音乐类：淡入约 **0.35–0.4s**，淡出约 **0.8–1.0s**；片尾音乐淡出 **2.0s**。
   - 对白类：淡入约 **0.10–0.15s**，淡出约 **0.45–0.6s**（不要切到台词首尾）。
   - 同一个连续音频被拆成多个分镜（例如一段告白按反应镜头切成 12 段、或同一演唱镜头前后换字幕）时，用 `audio_group` **合并成一条连续音轨**，只在整段首尾淡入淡出，避免每个切点出现音量凹陷。
   - 照片段可以安静，但前一段音乐要先渐弱归零，不要突然截断。

3. **经典台词一句都不能掐断**
   - 切经典片段前必须核对完整台词起止：用 `scripts/asr_transcribe.py`（本地 faster-whisper）或可核验时间码，严禁凭印象截取。
   - 例：《大话西游》至尊宝告白完整段从「曾经有一份真诚的爱情放在我面前」到「我希望是一万年」在 1905 片段里是 **7.5s–52.8s**（1087 帧 @24fps）；其中「你的剑在我的咽喉上割下去吧」在 24.0–27.6s、「不用再犹豫了」28.2–29.5s。只截 25–36s 会把首尾两句都切掉。
   - 宁可重排整片时长分配（压缩其他段落/群像），也要保完整台词。按镜头的反应切换拆成多段时，每段用各自的 `focus` 保证被测人物不被裁掉，同时保持音频连续。

4. **首帧、尾帧不能是纯黑**
   - 不要用整段 `fade=t=in` / `fade=t=out` 把首尾变成黑场；片头第一帧直接显示画面（标题可淡入叠加）。
   - 片尾最后一帧必须保留画面（大漠/城墙/远景），文字叠在**压暗的画面**上：结尾文字卡 PNG 自带半透明黑罩（例如 `rgba(0,0,0,108)`），不要用纯黑底卡作为最后镜头。
   - 验收时抽取第 0 帧和最后一帧，计算平均亮度，确认不是纯黑。

附加视觉规则：
- **全屏竖屏，不要上下/左右拼接、分屏、拼贴或黑边填充**；一个镜头只有一个完整画面。
- **文字少而精**：只留影片小标、人物生卒/去世日期/年龄；不要给每个人写煽情长句。只在片头/片尾画龙点睛。
- 晚年照上必须显示去世日期与享年/年仅。

---

## 1. 确认目标与时间轴

1. 确认目标受众、发布平台、成片时长/画幅、音频策略（内嵌歌曲 / 保留原声供平台配歌 / 全静音）、素材模式（经典电影混剪 / 实拍 / 原创 / 混合）。
2. 检查本地已有文件、历史成片、音轨、镜头表；用 ffprobe 核对真实分辨率、fps、帧数、音频流。
3. 以**整数帧**建时间线。例：24fps × 218.458333s = **5243 帧**；每段 `start_frame` 连续、总和严格相等。
4. 若用户计划在抖音站内配歌：可以保留原片台词/原声而不嵌入整首歌；交付时明确说明哪些段落有声、哪些静音。不要未经许可抓取整首录音。

## 2. 分镜与情绪设计

- 前奏：环境与强识别镜头建立时间、地点、情绪，不要用长片头消耗铺垫。
- 主歌/章节：用视线、动作、色彩、构图做匹配剪辑；动静交替，中远景交代环境，中近景承载情感。
- 高潮：情绪最强而不是画面最杂乱；先铺垫，再放最有辨识度的名场面。
- 尾奏：用离开、回头、相望、远景收束；留白，不堆字。
- 面向特定文化与年龄层要匹配真实记忆（例如中国 80 后：港片经典镜头、已故港星年轻与晚年照片对照），先查真实影片/人物资料再写进字幕；不编造台词、片名或时间码。
- 人物生卒资料以可靠来源核对并写入 `SOURCES.md`；有争议口径要注明（如吴孟达出生 1952/1953 两种说法，李小龙 32 周岁/33 虚岁）。

## 3. 素材检索与下载（本机验证过的路径）

> 公开可访问不等于取得再创作授权；记录每个素材来源，尊重平台规则与权利人要求，不绕过 DRM/登录/付费墙。涉及公开发布时由发布方确认平台审核与授权范围。

### 3.1 环境

```bash
python3 -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt   # yt-dlp, Pillow
ffmpeg -version && ffprobe -version
ffmpeg -hide_banner -filters | grep -E 'drawtext|crop|overlay|zoompan|afade|loudnorm|amix|adelay'
```

- Homebrew 精简 FFmpeg 常常**没有 `drawtext`/`subtitles`**：字幕一律用 Pillow 生成透明 PNG，再由 ffmpeg `overlay` 叠上去。
- 没有 `-filter_complex_script`：用 shell 变量传入 `-filter_complex "$(cat filter.txt)"`（zsh 用 `$(<file)`）。

### 3.2 B 站视频搜索

```bash
python scripts/bili_search.py "大话西游 经典片段" "喜剧之王 我养你啊" "林正英 僵尸先生 片段" --top 8
```

- 接口：`https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=...&page=1`
- 必须带 `Referer: https://search.bilibili.com/` 和一个 `buvid3` Cookie；返回 HTTP 412 就退避重试（3s/6s/9s），查询之间 sleep 2–2.5s。
- 优先选官方频道（如「电影频道1905电影网」「1905电影小院」），其次高播放量片名+场景关键词片段。
- 搜索词模板：`片名 + 经典片段 / 名场面 / 对白`；`演员名 + 角色名 + 片段`；`歌手/乐队 + 歌名 + 现场/演唱会`；`年份 + 现场`。
- 记录 BV 号、标题、作者、链接到来源文档。

### 3.3 下载视频与音频（分轨更稳）

```bash
python scripts/bili_download.py --out ./clips BV1jr4y1A7fu BV1PdtBzqEEs
python scripts/bili_download.py --out ./clips --name dahua_confess BV1PdtBzqEEs
```

脚本行为（经验证）：
- 视频单独下：`-f 'bv*[vcodec^=avc1][height<=1080]'` → `clips/<name>.mp4`（无音轨，避免音视频合并失败）。
- 音频单独下：`-f 'ba[ext=m4a]/ba'` → `clips/audio/<name>.m4a`；B 站音频 CDN 常报 `SSL: UNEXPECTED_EOF_WHILE_READING`，自动回退 `30216`（低码率 AAC）通常可成功。
- 元数据写入 `clips/_download_meta.json`（URL、标题、时长、作者、是否有内嵌音轨、分轨路径）。
- YouTube：搜索/元数据可用，但提取媒体常被「Sign in to confirm you're not a bot」拦截；优先用 B 站或其它可达来源。确有需要时可加 `--cookies-from-browser`（仅在用户授权下）。
- 下载后必查：`ffprobe -select_streams a` 确认哪些片源有音轨；没有音轨的片段必须补下音频，或者明确静音。

### 3.4 图片检索（人物照片/剧照候选）

```bash
python scripts/fetch_photos.py --out ./photos/raw --per-query 7 \
  --group yammie "蓝洁瑛 年轻照片" "蓝洁瑛 大时代 剧照" "蓝洁瑛 晚年 照片" \
  --group ngmantat "吴孟达 年轻 剧照" "吴孟达 晚年 照片"
python scripts/photo_sheets.py --raw ./photos/raw --out ./photos/sheets --slug yammie
```

- 主源：360 图片 JSON `https://image.so.com/j?q=...&sn=0&pn=12`；失败时自动回退 Bing Images HTML（`cn.bing.com/images/search` 解析 `iusc` 的 `m=` JSON）。
- 结果带搜索标题、来源页，写入 `meta.json`；用联系表逐张目视确认人物身份，**不要只看搜索词**（搜「午马」可能出葬礼照、搜「吴孟达」会混入 AI 修复模糊图）。
- 选图标准：人脸清晰、无大字/水印遮挡、身份确定；年轻照不必硬找「18 岁」，一张清晰的中年时期照片通常比模糊的 AI 放大图更合适（本项目最终用 `ngmantat2_423` 替换了模糊的 `ngmantat2_407`）。
- 水印在底边时用 `trim_bottom` 裁掉；在左右角时用 9:16 裁切避开；顶部水印镜头避免使用或通过焦点裁切排除。
- 下载器对 403/404/SSL 单张失败会跳过，不必因个别候选失败中断。

## 4. 镜头审核与竖屏裁切

```bash
python scripts/clip_sheet.py --out ./clips/sheets ./clips/*.mp4      # 每个片段 ~24 帧总览
python scripts/dense_sheet.py clip.mp4 145.5 148.5 0.25 --out ./sheets # 精确找切点（0.2–0.5s）
python scripts/crop_test.py clip.mp4 --out ./crop_tests --points 130:0.36 135:0.50 138:0.70
```

- 先总览再密集抽帧：不要凭单帧选片。**切点必须用 0.2s 步长核对**，避免把下一个镜头的头帧带进当前镜头（本项目曾出现 2:27.3 切到女主导致尾帧串镜）。
- `focus` 是源画面宽度 0..1 的裁切中心；`[f0, f1]` 可缓慢横移。每换一个说话人/反应镜头都单独测焦点，竖屏裁切不能把脸切一半。
- 9:16 计算：`cw = 2*round(H*9/32)`, `ch = H`；若源比 9:16 更窄则按宽度反算。4:3 / 3:2 / 720×480 低清素材一样适用。
- 原片烧录字幕/卡拉 OK 大字：
  - 竖向底部字幕：用底部渐变到**纯黑**（约从 0.78–0.83H 开始加深，0.88–0.92H 起 100% 黑）遮住，同时给字幕留暗底；注意只遮到底部，人物脸不要被压暗。
  - 画面中间/中部旁的旁白字幕：直接避开该镜头，或裁掉字幕区；不要让原字幕穿透渐变露出灰影（放大检查）。
- 水印：优先选无台标/无水印版本；台标在边缘可通过焦点裁切排除；顶部居中水印不要用或裁掉。
- 竖屏规则：**全屏单画面，禁止分屏/拼接/黑边**；不要拉伸比例。

## 5. 经典台词时间码（ASR 核对）

```bash
# 一次性：用 Python 3.12 环境（新版本 Python 可能缺 ctranslate2 wheel）
python3.12 -m venv /tmp/asr && /tmp/asr/bin/pip install faster-whisper numpy
/tmp/asr/bin/python scripts/asr_transcribe.py ./clips/dahua_confess.mp4 --model small --words
```

- 脚本先用 ffmpeg 抽 16k 单声道 WAV 再喂给 faster-whisper，绕开部分版本的 PyAV 解码不兼容。
- 实测《大话西游》告白片段（BV1PdtBzqEEs，56.5s）：
  - `0.00–2.00` 你再往前半步 我就把你给杀了
  - `3.00–7.00` 你应该这么做 / 我也应该死
  - `8.00–11.00` 曾经有一份真诚的爱情放在我面前
  - `12.0–13.4` 我没有珍惜
  - `14.2–15.6` 等我失去的时候
  - `16.3–17.9` 我才后悔莫及
  - `19.8–23.1` 人世间最痛苦的事莫过于此
  - `24.6–27.6` 你的剑在我的咽喉上割下去吧
  - `28.2–29.5` 不用再犹豫了
  - `32.1–35.0` 如果上天能够给我一个再来一次的机会
  - `36.1–38.4` 我会对那个女孩子说三个字
  - `40.9–42.0` 我爱你
  - `44.2–46.7` 如果非要在这份爱上加一个期限
  - `50.0–52.4` 我希望是一万年
- 用法：从 7.5s 到 52.8s 完整保留（1087 帧）；开头多留 0.5s、结尾多留 0.4s 防吞字。按画面反应镜头（紫霞/至尊宝交替）拆成 12 个分镜并给各自 `focus`，全部标同一个 `audio_group` 保证声音连续。

## 6. 文字与字幕规范（少字、画龙点睛）

- 画面内**不要**出现需求说明、元数据、长句煽情文案。
- 影片镜头：底部只放一行小标，如 `《大话西游》1995`（34px，白/暖金，带阴影），不加副标题/台词复述。
- 年轻照卡片：仅 姓名 + 生卒年（两行）。
- 晚年照卡片：姓名 + 生卒年 + 去世日期 + 享年/年仅（四行；`old_` 卡自动加细金线分隔）。
- 歌星：卡片（姓名/生卒/去世日期/年仅）可先叠在演唱镜头后 2.5s，再切到照片 2.5s，共 5s 曝光，既短又能读清。
- 群像：姓名 + 生卒年 + `去世日期 · 享年/年仅 X 岁` 一行，约 1.5s/人。
- 片头：极简标题（如「致八零后 / 那年·银幕」），可叠在第一个镜头上淡入，不加长副标题。
- 片尾：一句点睛（如「谢谢你们 / 陪我们长大」），随后在**压暗的画面**上显示两行落款；不要纯黑底。
- 字体：Pillow 读取 macOS `Songti.ttc`（标题）/ `STHeiti Medium.ttc`（信息）；Linux 可换 Noto Serif/Sans CJK。ImageMagick 用字体名而不是路径（如 `Heiti-SC-Medium`）。
- 字幕安全区：底部最后约 17% 压在黑/暗区；文字放 0.62–0.84H 一带，避免抖音底部 UI 遮挡。
- 事实核对：出生/去世/年龄查可靠来源；有争议写注记，不要把估计当事实。

## 7. 配置驱动的可重渲染工程

`mv_config.py` 是唯一时间线事实来源（模板见 `scripts/mv_config.example.py`）：

- 全局：`FPS/W/H`、`TOTAL_FRAMES`、`WORK_DIR`、`CLIP_DIR`、`AUDIO_DIR`、`PHOTO_DIR`、`OUTPUT_FILE`、`AUDIO_MODE`（`original`/`silent`）。
- 覆盖时间锚点：`OPENING_END_FRAME`、`ENDING_START_FRAME`、`CLOSING_START_FRAME`。
- 字体/渐变：`FONT_SONG`、`FONT_SANS`、`GRADIENT_STOPS`。
- 文案：`FILM_CAPTIONS`（单行）、`CARDS`（事实卡）、`TEXT_CARDS`（title/ending/closing）。
- 照片：`PHOTOS = {key: {src, fx, fy, trim_bottom}}`。
- 镜头 `SHOTS` 字段：
  - `id/chapter/kind`（`video`/`photo`/`black`）、`frames`、`start_frame`（自动累计）
  - `src`、`in`（源秒）、`focus:[f0,f1]`（video 裁切中心）、`zoom:[z0,z1]`（photo）
  - `tone`：`film` / `photo` / `oldphoto` / `group`
  - `caption`：`FILM_CAPTIONS` 或 `CARDS` 的 key
  - `audio_group`：同组连续镜头合并为一条连续音轨（经典台词分段/换字幕分段必用）
  - `audio_fade_in` / `audio_fade_out`：单镜头覆盖默认淡化时长

**分段示例（完整告白 12 段，共 1087 帧）**

```python
c1a1 in=7.5000  f=15  focus=[0.23,0.23]  audio_group="monologue"  # 紫霞举剑
c1a2 in=8.1250  f=115 focus=[0.62,0.64]  audio_group="monologue"  # 至尊宝：曾经有一份真诚的爱情…
c1a3 in=12.9167 f=72  focus=[0.34,0.36]  audio_group="monologue"  # 紫霞反应
...
c1a12 in=44.1250 f=208 focus=[0.62,0.48] audio_group="monologue"  # 如果要加期限…一万年
```

**静帧时长参考**

| 卡片 | 时长 |
|---|---|
| 年轻照（姓名+生卒年） | 2.0s（48 帧 @24fps） |
| 晚年照（+去世日期+年龄） | 4.5–5.0s（108–120 帧） |
| 歌星卡 | 镜头后 2.5s + 照片 2.5s = 5s 曝光 |
| 李小龙 3 图共卡 | 4–5s 总曝光 |
| 翁美玲等可叠卡镜头 | 卡片叠在 2–2.5s 镜头上再切 1.5s 照片，共 6s |
| 群像 6 人 | 每人约 1.5s（35 帧） |

## 8. 渲染与合成

```bash
python scripts/mv_assets.py --config ./mv_config.py           # 渐变、字幕 PNG、标题卡、9:16 照片
python scripts/render_mv.py --config ./mv_config.py --only c1a1,c1a2   # 只重渲染指定镜头
python scripts/render_mv.py --config ./mv_config.py --finish  # concat + 音轨 + 标题/结尾叠加 + 终编码
python scripts/render_mv.py --config ./mv_config.py --audio-only
python scripts/validate_manifest.py ./mv_work/manifest.json --output ./final.mp4
```

渲染管线要点：
1. **逐镜头**：`crop`（动态 x 焦点）→ `scale=W:H:flags=lanczos` → `setsar=1` → 调色（film/photo/oldphoto/group，含 vignette/noise/unsharp）→叠加渐变→叠加字幕 PNG；`-frames:v N` 精确帧数；每镜头立即 ffprobe 校验 `nb_frames == N`。
2. **照片**：Pillow 先按焦点裁成 9:16 并缩放到 1.5×，ffmpeg `zoompan` 做 1.0→1.06 慢推；低分辨率老照片加轻微柔化，避免锐利放大噪点。
3. **拼接**：统一参数（H.264/yuv420p/CRF16/24000 timescale/无音轨）后用 concat demuxer `-c copy`，核对 `nb_frames=5243`。
4. **音轨（单独构建，避免 AAC 拼接漂移）**：每段音源取对应 `in/dur`，`aresample=48000 → apad → atrim → afade → loudnorm I=-18:TP=-2 → adelay=start_ms → amix normalize=0`；连续组先合并。照片段自然静音。
   - 默认淡化表：演唱 0.40/1.00；音乐 0.30/0.80；对白 0.12/0.45（可用 `AUDIO_FADES` 或镜头字段覆盖）；片尾镜头 `audio_fade_out=2.0`。
   - 最终再整体 `afade in 0.6s / out 2.0s`。
5. **最终叠加**：不导出黑场淡入淡出；标题/fade、结尾文字、落款（自带压暗底）依次 `overlay`；`-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac 192k 48k stereo -movflags +faststart`，精确 `-frames:v TOTAL_FRAMES -t duration`。
6. 性能：77 个镜头全渲染约 8–12 分钟（后台运行）；终编码和 `ffprobe -count_frames` 可能再占数分钟，不要误判卡死。

## 9. 自审与验收清单

```bash
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,nb_frames,pix_fmt,sample_rate,channels -of json final.mp4
ffmpeg -hide_banner -loglevel error -i final.mp4 -f null -          # 完整解码
ffmpeg -hide_banner -i final.mp4 -af volumedetect -vn -f null - | grep volume
ffmpeg -hide_banner -i final.mp4 -af silencedetect=noise=-45dB:d=0.6 -vn -f null -
python scripts/review_shots.py --dir ./mv_work/shots --out check.jpg --all
python scripts/final_sheet.py final.mp4 overview.jpg --step 5.5
python scripts/validate_manifest.py ./mv_work/manifest.json --output final.mp4
```

必查项：
- 技术：分辨率/画幅/fps/实际帧数/总时长/视频+音频流/pix_fmt；完整解码无报错；音量峰值不爆（如 ≤ -2dB）。
- 首尾帧：第 0 帧和最后一帧平均亮度不为 0（可抽 PNG 用 PIL `ImageStat` 检查）；首帧直接是画面，尾帧保留画面+落款。
- 台词：关键台词完整（ASR 或人工复听）；`silencedetect` 静音区间与照片段/结尾对齐；无突然静音/爆音；分段告白/演唱内部无淡化凹陷。
- 画面：每个镜头起/中/尾帧（`review_shots`）无黑帧、无串镜、无切脸、无残留原字幕/水印、无拼接分屏；人物照身份正确、卡片文字正确。
- 静帧长度：对照上表；任何照片停留 >5s 都要重新评估。
- 清单：帧坐标连续、总帧数一致、视频出点不超过片源时长、音频来源存在且足够长。
- 交付：成片 MP4、封面 JPG、`manifest.json`、`SOURCES.md`；明确音轨策略（哪些有声、哪些静音、是否可站内配歌）。

## 10. 常见故障速查

| 现象 | 原因 / 处理 |
|---|---|
| `Unrecognized option 'filter_complex_script'` | 该 ffmpeg 构建不支持；改用 `-filter_complex "$(<filter.txt)"` |
| `No such filter: 'drawtext'` | 无 freetype；改用 Pillow 生成透明 PNG，再 overlay |
| `magick: unable to read font /System/...ttc` | ImageMagick 用字体名（`Heiti-SC-Medium`）或换 PIL |
| B 站搜索 412 | 加 Referer + buvid Cookie，sleep 2–2.5s，指数退避重试 |
| B 站音频 SSL EOF | 用 `30216` 低码率；或视频-only + 单独音频；`bili_download.py` 已内置 |
| YouTube 要求登录 | 优先 B 站；或用户授权后 `--cookies-from-browser` |
| 下载的视频没声音 | 之前用了 video-only 格式；检查 `ffprobe -select_streams a`，用 `bili_download.py --mode audio` 补下 |
| 原大字幕/歌词透出来 | 底部渐变做到 100% 黑（从约 0.80H 起渐深、0.88H 后纯黑）；避开中部旁白字幕镜头；放大检查 |
| 尾帧串入下一镜头 | 用 `dense_sheet` 0.2s 找切点；缩短 frames；检查 `review_shots` 的 E 帧 |
| 经典台词被截断 | ASR 定位完整句子起止；延长该段/重排全片；分段镜头用 `audio_group` 保持连续 |
| 音乐切换突兀 | 检查是否每镜头都在 0.1s 硬淡出；改 `AUDIO_FADES`；连续段合并 `audio_group`；音乐淡出 0.8–1.0s、片尾 2s |
| 照片停留太久 | 按“静帧时长参考”表缩短；歌星卡拆成镜头+照片两段曝光 |
| 首/尾帧黑 | 删掉全局 fade in/out；结尾落在画面上；closing PNG 加半透明黑罩而非纯黑底 |
| 放大后人物脸被切 | 每个反应镜头单独测 `focus`；用 `crop_test.py`；`focus` 线性平移只在同镜内缓慢变化 |
| ffprobe 最后卡很久 | 正常：`-count_frames` 要完整解码；耐心等或改读 `-show_entries stream=nb_frames`（不逐帧计数） |

## 11. 脚本清单（`scripts/`）

| 脚本 | 用途 |
|---|---|
| `bili_search.py` | B 站视频搜索（缓存/重试 412），输出 BV 号/标题/时长/播放量 |
| `bili_download.py` | yt-dlp 封装：AVC 视频 + 独立音频（含 B 站 30216 回退）、元数据 |
| `fetch_photos.py` | 360 图片搜索下载（Bing 回退），带标题/来源页元数据 |
| `photo_sheets.py` | 候选照片 labeled 联系表 |
| `clip_sheet.py` | 每个视频片段 24 帧总览联系表 |
| `dense_sheet.py` | 指定时间范围密集抽帧，精确定位切点 |
| `crop_test.py` | 9:16 中心/去底部字幕两种裁切预览 |
| `review_shots.py` | 已渲染镜头起/中/尾帧检查表 |
| `final_sheet.py` | 成片全时间轴抽帧总览 |
| `asr_transcribe.py` | 本地 faster-whisper 台词转写+词级时间码（核对经典台词） |
| `mv_config.example.py` | 配置模板（镜头/卡片/照片/叠加时间点） |
| `mv_assets.py` | 生成渐变、影片小标、事实卡、片头/片尾/落款 PNG、9:16 照片 |
| `render_mv.py` | 逐镜头渲染、原声音轨（分组+淡化）、拼接、叠加、终编码、manifest |
| `validate_manifest.py` | 校验帧连续性、出点、音频来源、成片帧数 |

## 12. 交付

交付时给出：
- 成片 MP4 路径、分辨率、fps、时长、编码、音轨策略与明确的制作方式；
- 封面图（可选）、`manifest.json`、`SOURCES.md`、可重渲染的 `mv_config.py` 与脚本；
- 明确区分已渲染成片、可执行工程、候选片单与未取得素材；有授权/平台限制如实说明，不夸大。

**核心判断：** 让歌曲/主题推动叙事、让镜头推动情绪、让实际素材与技术能力决定承诺；真实可播放且经复核的影片优于华丽的制作过程描述。
