# 工具与命令手册

按[转写底稿与字幕](../SKILL.md)的来源、授权和交付要求选用下列示例。代码片段展示局部做法，其中的占位命令、分片与比对函数需接入实际引擎，不能据此声称已完成转写或校验。

`<输入>` 指有权使用的媒体文件或链接，`<工作区>` 指本次获准使用的独立任务目录，避免覆盖已有文件。内部及受限材料全程本地，受限材料只在用户指定的非共享位置处理，日志和临时文件同样受限。不要写入个人绝对路径、账号或密钥。对外待核记录不复制敏感原文。

---

## 1. 环境自检

```bash
command -v ffmpeg  >/dev/null && echo "ffmpeg ok"  || echo "缺 ffmpeg"
command -v ffprobe >/dev/null && echo "ffprobe ok" || echo "缺 ffprobe"
command -v yt-dlp  >/dev/null && echo "yt-dlp ok"  || echo "缺 yt-dlp"
python3 -c "import faster_whisper; print('faster-whisper ok')" 2>/dev/null || echo "缺 faster-whisper"
python3 -c "import mlx_whisper;    print('mlx-whisper ok')"    2>/dev/null || echo "缺 mlx-whisper（仅 Apple Silicon 需要）"
command -v whisper-cli >/dev/null && echo "whisper.cpp ok" || echo "缺 whisper.cpp（可选）"
uname -m   # arm64 = Apple Silicon，可用 mlx 加速
```

只查本次需要的工具。已有合格字幕时可能用不上识别引擎。安装或下载需在授权范围内，受限环境优先找已有本地替代，不反复重试同一失败操作。

---

## 2. 安装

```bash
# macOS
brew install ffmpeg yt-dlp

# Linux
sudo apt install ffmpeg && pip3 install -U yt-dlp

# Python 侧（选其一即可）
pip3 install -U faster-whisper      # CPU 友好，int8 量化，长音频首选
pip3 install -U mlx-whisper         # Apple Silicon 专用，速度最快
pip3 install -U openai-whisper      # 原始实现，依赖 torch，体积大
```

`whisper.cpp`（无 Python 环境时用）：

```bash
brew install whisper-cpp            # 或按上游 README 自行编译
# 模型需自行下载 ggml-*.bin 放到本地目录
```

模型档位与取舍：

| 档位 | 体积 | 相对速度 | 适用 |
|---|---|---|---|
| tiny | ~40MB | 最快 | 只求"有没有提到" |
| base | ~75MB | 快 | 清晰录音、快速预览 |
| small | ~250MB | 中等 | 默认档，普通话清晰场景 |
| medium | ~770MB | 慢 | 口音明显、术语多 |
| large-v3 / turbo | 1–1.5GB | 最慢 | 多人抢话、最终交付 |

按素材选择档位，用有代表性的片段看差异。没有人工对照稿就不报错字率。体积和速度仅供规划，按实际环境核对。

---

## 3. 复用可靠字幕

```bash
# 看有没有字幕、时长、标题
yt-dlp --dump-json --no-playlist "<输入>" 2>/dev/null | python3 -c "
import json,sys
i=json.load(sys.stdin)
print('标题:', i.get('title'))
print('时长(秒):', i.get('duration'))
print('官方字幕:', list(i.get('subtitles',{})))
print('自动字幕:', list(i.get('automatic_captions',{})))
"
```

```bash
# 有字幕就只下字幕，不下媒体
yt-dlp --write-subs --write-auto-subs \
       --sub-langs "zh-Hans,zh-Hant,zh,en" \
       --skip-download --sub-format vtt \
       -o "<工作区>/%(title)s.%(ext)s" "<输入>"
```

转底稿要保留原时间码。VTT 自带 `00:00:01.000 --> 00:00:03.200`，可按段首时间定位。另出检索纯文本时，按字幕块区分标识符、时间、注释和正文，保留数字独占一行的发言。简单删除所有纯数字行可能丢掉金额或年份。

- 结合关键引文、开场、转折和结尾比对字幕与原声。整段缺失、明显错位或仅覆盖开场时，单独标出受影响范围并补转。没有音频就注明未对音。
- 自动字幕常见问题：无标点、断句碎、专名错。可在底稿中保留，但必须在"待核清单"标注"来自自动字幕，未逐句校对"。

---

## 4. 取音

```bash
mkdir -p "<工作区>"

# 在线源：只下音频
yt-dlp -x --audio-format wav --no-playlist \
       -o "<工作区>/%(title)s.%(ext)s" "<输入>"

# 本地文件：抽音轨，统一 16kHz 单声道 PCM
ffmpeg -i "<输入>" -vn -ac 1 -ar 16000 -c:a pcm_s16le "<工作区>/audio.wav" -y

# 校验：能读出时长与采样率才算成功
ffprobe -v error -show_entries format=duration:stream=sample_rate,channels \
        -of default=nw=1 "<工作区>/audio.wav"
```

仅在已获授权的会话和平台允许的范围内获取素材。不索取密码或导出登录凭据，不绕过付费、地区或 DRM 限制。无法访问时按第 11 节说明替代来源。

---

## 5. 转写引擎

### 更换引擎时核对什么

把语言、词表、允许处理的片段及其原始起点给选定的引擎。授权只覆盖一段时，不传整份文件。远程服务仅适用于下文允许的公开素材。先确认模型和依赖可用，严格离线环境请预置模型，用本地路径加载，不能把首次自动下载当成离线运行。

| 工具返回 | 怎样接回 |
|---|---|
| 任务号、排队或超时 | 按原标识查询。未取得可核对的内容时不报转写成功 |
| 分段文字与时间码 | 保留来源与工具版本，核对单位、起点和是否已还原原始偏移，再按第 7、9 节核对接缝与覆盖 |
| 只有文字 | 可以与已有底稿对照措辞。需要定位时另核原声，未对齐不编造字幕时间 |
| 识别失败或缺段 | 按原时间轴保留已有区间，补转受影响范围。更换引擎后重新抽核数字、专名和接缝，两套引擎的分值不直接换算 |

例如源片从第 720 秒开始，工具甲标片内第 2 秒，工具乙标原声第 722 秒。两者都指向 12:02。把偏移加两次会误引到 24:02。

### 5.1 faster-whisper（推荐，CPU 也能跑长音频）

```python
from faster_whisper import WhisperModel

model = WhisperModel("small", device="cpu", compute_type="int8")
segments, info = model.transcribe(
    "audio.wav",
    language="zh",                 # 显式指定，不要留 None
    beam_size=5,
    vad_filter=True,               # 过滤静音，压制复读
    vad_parameters={"min_silence_duration_ms": 500},
    condition_on_previous_text=False,  # 降低循环幻觉
    initial_prompt="<专有名词1>、<专有名词2>",
)
print("language:", info.language, "duration:", info.duration)
for s in segments:
    print(s.start, s.end, s.text.strip())  # 预览。正式底稿按第 8 节格式化
```

### 5.2 mlx-whisper（Apple Silicon 首选）

```bash
mlx_whisper "<工作区>/audio.wav" \
  --model mlx-community/whisper-large-v3-turbo \
  --language zh \
  --output-format json \
  --output-dir "<工作区>/out"
```

### 5.3 whisper.cpp（无 Python / 内存紧张）

```bash
whisper-cli -m <models>/ggml-small.bin -l zh -f "<工作区>/audio.wav" -oj -of "<工作区>/out/audio"
# 旧版本二进制名为 main，参数一致
```

### 5.4 云端 ASR（可选，非必需）

仅在素材公开、用户明确同意使用该服务、平台允许且网络可用时考虑。内部、受限、机密材料均不得走云端。密钥从环境变量读取，禁止写进脚本或交付物。

```bash
# 由运行环境注入；未设置就明确失败并转本地链路，不要写死密钥
: "${ASR_API_KEY:?未设置 ASR_API_KEY，改走本地链路}"
```

云端不可用不是故障：本技能默认本地链路即可闭环。

### 5.5 中文原生引擎（Whisper 中文错字明显时的上调路径）

不同厂商的测试集、文本规范和噪声条件可能不同。不能用其他测试集上的字错率（CER）替本次录音报结果。

```bash
pip3 install -U funasr        # 首次运行会下载模型，先报体积与耗时的量级
```

```python
from funasr import AutoModel

model = AutoModel(model="paraformer-zh", vad_model="fsmn-vad", punc_model="ct-punc")
res = model.generate(input="<工作区>/audio.wav", batch_size_s=300)
print(res[0]["text"])
```

可取一段能代表口音、噪声和专名的样本与现用引擎对比。若新输出缺可靠时间码，就用作文字交叉比对。字幕仍需能对齐原声的时间信息，自带标点也要按实际语义核对。

---

## 6. 参数决策表

| 现象 | 参数 | 说明 |
|---|---|---|
| 中英混说被判成英文 | `language="zh"` | 显式指定主语言，比自动检测稳 |
| 静音处复读同一句 | `vad_filter=True`、`condition_on_previous_text=False` | 仍复读则截断该段 |
| 专名反复错 | `initial_prompt` 放专名词表 | 只放词，不放整句指令 |
| CPU 太慢 | `compute_type="int8"` + 降档 | 质量略降，速度提升明显 |
| 显存不足 | `device="cpu"` | 不要反复试 cuda |
| 多人抢话、切分混乱 | 试用更大模型或调整 `beam_size` | 对照正文的分段要求和说话人边界 |
| 输出繁体 / 术语翻译 | 指明语言 + 词表 | 不改写内容，只纠正转写 |

---

## 7. 长音频分片与偏移合并

按内存和音频内容选择片长，例如 10–15 分钟。切点尽量落在静音处，避免切断词。

```bash
# 1) 找静音点（噪声阈值按素材调整）
ffmpeg -i "<工作区>/audio.wav" -af silencedetect=noise=-35dB:d=0.6 -f null - 2>&1 \
  | grep silence_start
```

```python
# 2) 把上面 grep 到的 silence_start 填进 silences（秒），生成片文件
import subprocess as sp

# 下列数值为示例，非真实数据；total 用 ffprobe 实测值替换
src, total, target = "audio.wav", 1830.0, 900
silences = [60.2, 912.5, 1801.3]          # 从 silencedetect 输出抄入
cuts, pos = [0.0], 0.0
while pos + target < total:
    goal = pos + target
    near = [s for s in silences if goal - 120 < s < goal + 120 and pos + 60 < s < total]
    pos = min(near, key=lambda s: abs(s - goal)) if near else goal
    cuts.append(pos)
cuts.append(total)

for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
    # 每片尾部多留 0.5 秒作重叠区，合并时去重
    sp.run(["ffmpeg", "-ss", str(a), "-t", str(b - a + 0.5), "-i", src,
            f"part_{i}.wav", "-y"], check=True)
```

```python
# 3) 片段按原切点顺序排列。示意用字典接收各片识别结果。
for i, part in enumerate(parts):
    offset = cuts[i]  # 用原切点。不要累计包含重叠区的实际片长。
    segs = transcribe(part)
    for s in segs:
        s["start"] += offset
        s["end"] += offset
```

单独记录每片的原始起止和偏移。此例在尾部多留 0.5 秒，合并时对齐接缝文字和时间，去掉重复识别，保留真实重复发言。时间戳回到原轴后，检查单调性、全部接缝和覆盖区间的并集（见第 9 节）。

---

## 8. 后处理：分段与时间戳

段界来源：引擎给了句级切分就直接用；没给时取 >1.5 秒静音点作为候选段界。

```bash
ffmpeg -i "<工作区>/audio.wav" -af silencedetect=noise=-35dB:d=1.5 -f null - 2>&1 \
  | grep silence_start
```

底稿可先按约 60 秒或 200 个中文字试分段，再结合停顿、回听便利和说话人切换选界。极短片段若与前一句连续且同属一人，可以合并。不同人的“对”“好”或独立数字要保留，合并后重查长度。

```python
def fmt(t, with_hour=False):
    t = int(t)
    h, m, s = t // 3600, (t % 3600) // 60, t % 60
    return f"[{h}:{m:02d}:{s:02d}]" if with_hour or h else f"[{m:02d}:{s:02d}]"

```

### 8.1 字幕行宽与阅读速度校验

以下为本技能默认规格，若交付平台另有约定就按适用要求核对。每条最多两行，阅读速度按整条文字总量计算，行宽逐行核对。

| 语言 | 每行硬上限 | 建议值 | 阅读速度上限 |
|---|---|---|---|
| 中文 | 16 字（SDH 18） | ≤14 字 | ≤9 字/秒（SDH ≤11） |
| 西文 | 42 字符 | ≤37 字符 | ≤20 字符/秒 |
| 中英混排 | 32 显示宽 | ≤28 显示宽 | 依目标规格，未指定时按较严上限检查 |

```python
import unicodedata

def width(s):
    # W/F 为全角与宽字符，歧义字符还需对照渲染
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in s)

def cue_ok(text, start, end, lang="zh", sdh=False):
    dur = end - start
    lines = text.splitlines()
    if not (1.0 <= dur <= 7.0 and 1 <= len(lines) <= 2 and all(x.strip() for x in lines)):
        return False
    cps = sum(len(line) for line in lines) / dur
    if lang == "zh":
        return max(map(len, lines)) <= (18 if sdh else 16) and cps <= (11 if sdh else 9)
    if lang == "mixed":
        return max(map(width, lines)) <= 32 and cps <= 9
    return max(map(len, lines)) <= 42 and cps <= 20  # 西文
```

超速时按语义重新分条，结合实际停顿调整显示窗口。仅拆条而没有增加可读时间，可能仍然超速。不得靠字幕漂移或删除关键内容达标。字幕另查序号、时间格式和同步，SRT 从 1 编号，VTT 以 `WEBVTT` 开头，底稿用原始起点定位。

---

## 9. 怎样核对结果

结构、模型信号、交叉比对、人工回听各自能发现不同问题。按实际执行范围记录，不把其中一种检查写成全部验证。

### 9.1 结构检查

```python
segs = [{"start":0.0,"end":3.2,"text":"..."}]  # 转写结果（示例，非真实数据）
total = 1830.0                                  # ffprobe 读到的时长（示例）

bad   = [i for i in range(1,len(segs)) if segs[i]["start"] < segs[i-1]["start"]]          # 回退
gap   = abs(total - segs[-1]["end"]) if segs else None                                    # 尾部差，不能代表中间覆盖
dup   = [i for i in range(1,len(segs)) if segs[i]["text"].strip() == segs[i-1]["text"].strip()]  # 复读
noise = [i for i,s in enumerate(segs) if len(s["text"].strip()) <= 2]                     # 空转

print("时间戳回退:", bad, "| 尾部差(秒):", gap, "| 重复候选:", dup, "| 短答:", noise)
```

有时间回退就修正。核对最后有声段是否已经结束，尾差超过 30 秒可优先排查。尾差小也可能丢话，片尾静音不算漏转。另按实际处理区间去重，检查中间缺段和接缝。短答和重复可能来自真实发言，不能按字数删除。

### 9.2 置信度标记

若引擎返回 `avg_logprob` 与 `no_speech_prob`，可参考下面的疑点筛选示例。按实际对象或字典取值，保留原结果。

```python
for s in segments:
    if s.avg_logprob < -1.0:
        reason = "疑似静音幻觉" if s.no_speech_prob > 0.6 else "低置信 [?]"
        print(s.start, reason)
```

- 两个条件同时成立才按疑似静音幻觉核实。确认是音乐可标 `[音乐]`，无法辨明时标 `[听不清]`。仅凭静音概率高或文字短，会误删“好”“对”这类正常应答，也可能漏掉模型自信编造的长段落。
- 阈值是经验值，可按素材调整（如 -1.2 / 0.5）。若据此批量筛选待核段，记下采用的参数，便于复查。
- whisper.cpp 默认不输出置信度：跳过本层，记录写"该引擎无置信度输出"。
- 标了 `[?]` 的段必须同时进待核清单，不能只在正文加个问号。

### 9.3 交叉复核

用第二档模型或第二引擎重跑同一音频，按时间窗口对齐后逐段比对。下面只演示已配对文本的初筛。未配对的段落另列为缺段候选，数字、否定和专名即使整体文字相似也要单查。

```python
import difflib

def ratio(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()

suspect = []
for p, q in zip(primary, secondary):              # 两路结果按起点对齐后配对
    if ratio(p["text"], q["text"]) < 0.8:
        suspect.append((p["start"], p["text"], q["text"]))
```

- 差异段全部进待核清单，来源列写"交叉"。
- 第二引擎优先选**异族**（Whisper ↔ 中文原生引擎，见 §5.5）；同引擎不同档位也算交叉，但属弱交叉，记录里注明。
- 有内嵌字幕时，用字幕做第三方比对面，效果更好。
- 仅有主引擎时写“单引擎，未交叉复核”。没有可用结果时说明未转写。

分片交付时另做**接缝复核**。例如在原音源范围内取接缝前后各 5 秒重转，或用可靠字幕和人工记录对照主稿。

```python
for seam in cuts[1:-1]:                     # 只检查内部接缝
    start = max(0, seam - 5)
    clip = extract(start, min(total, seam + 5))
    again = transcribe(clip)
    for s in again:
        near = nearest_seg(s["start"] + start)
        if not near or ratio(s["text"], near["text"]) < 0.8:
            suspect.append((seam, "无对应段" if not near else "文字有差异"))
```

接缝处的缺字与复读都记"交叉"，并在校验记录里列出接缝时间点。

### 9.4 回听清单

按原时间标明重要引文、金额、日期、专名、说话人切换、低置信与接缝分歧。说明疑点来源及需要核实的细节，受限素材不抄原文。获得人工回填时，按实际样本记录哪里有误。计算字错率还需要对应的人工参考文本、统一规范和分母，不能把专挑疑点的片段外推到整份素材。

用户没回填：交付物写"未人工复核"，不给错字率，也不得写"抽样校验通过"。

---

## 10. 故障对照

| 现象 | 处理 |
|---|---|
| `Video unavailable` / `HTTP 403` | 核实授权和链接是否可用，不绕过访问限制。可改用已获授权的导出文件 |
| 地区限制 | 不绕过，告知不可获取 |
| 下载到一半中断 | 检查网络、存储和已取得的区间，按授权续取或改用本地文件 |
| `PytorchStreamReader failed` | 核实失败时实际读取的文件和模型是否完整，不据此断言音频损坏或删除原件 |
| CUDA / 显存 OOM | 改 `device="cpu"` + `compute_type="int8"` + 降档，不重复重试 cuda |
| 转写结果整段复读 | 开 VAD、关 `condition_on_previous_text`，截断复读段 |
| 大量无意义标点 / 歌词 | 核实原声，确认音乐才标 `[音乐]`，不确定则标疑点 |
| 语言判错 | 显式 `language=`，混语按段标 |
| 时间戳整体偏移 | 分片未加偏移，回到合并逻辑修 |
| 字幕文件乱码 | 换 `--sub-format vtt` 重下；仍乱码则放弃字幕走 ASR |
| 字幕与音频对不上 | 判为不可用，走 ASR |

---

## 11. 不可获取的源

- DRM 保护的流媒体：不做解密。
- 付费订阅音频：不做账号共享或破解。
- 加密会议回放：请用户导出本地录音文件。

交付时写清"不可获取 + 原因 + 替代方案（导出录音 / 提供文字稿 / 换用公开版本）"。

---

## 12. 说话人分离（默认关闭）

分离错误会污染引用，还可能增加额外耗时。只需要检索原话时通常可以省去。

多人材料需要区分发言时，按委托范围考虑本地说话人分离。分出轮次不能证明真实身份。

### 12.1 本地 diarization（pyannote）

```bash
pip3 install -U pyannote.audio
# 模型页需先接受用户协议，token 从环境变量读取，不写进脚本
: "${HF_TOKEN:?未设置 HF_TOKEN，改走问答结构人工粗标}"
```

```python
from pyannote.audio import Pipeline

pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization-3.1", use_auth_token=True)
diarization = pipeline("<工作区>/audio.wav")
for turn, _, speaker in diarization.itertracks(yield_label=True):
    print(f"{turn.start:.1f} {turn.end:.1f} {speaker}")
```

接口随版本变化，失败时查上游 README，不要反复重试。首次运行会下载模型，先报体积与耗时的量级。

### 12.2 与转写结果对齐

取每个转写段与 diarization 区间的时间交集，算各说话人占比：

- 可把某人占段时长超过 60% 作为候选线索，切换和重叠处另核实，不能把整段都归给时长最长者。
- 同时发言时可标 `[多人重叠]`。轮次或归属存疑时标未区分，不强行指派。
- 标签统一为「说话人 1 / 2 / 3」，不做性别、身份推断。
- 字幕交付且已区分说话人时，同一句话由两人接续说完，可用 `- ` 前缀分两行，不做逐字对齐。

### 12.3 不可靠时的处理

- 机器分离结果标“机器分离，可能有错”，关键归属要列入待核。人工核对看实际回填，未核不声称已核。
- 连续发言时频繁换标签、与问答结构明显矛盾、重叠发言过多，都提示归属可能不可靠。受影响处退回未区分，若贯穿全稿则不交说话人标签，说明依据。
- 装不上、无 token、素材太吵导致轮次混乱 → 放弃分离，声明"未区分说话人"。
- 双人访谈可用问答结构粗标（提问方 / 回答方），但必须注明"按结构推断，非声纹"。宁可粗标，不可乱猜。

---

## 13. 词表持久化

### 13.1 位置与格式

可读取已获准的 `<工作区>/glossary.txt`。没有词表时可临时整理术语。创建、持久化或跨任务复用要有用户确认，不能把私有词表写进技能或共享目录。

```text
# 一行一词；# 开头为注释
# 可选：用 <- 标注常见误写，供后处理替换
李彦宏
火山引擎
Seedance <- Seed Dance, seeddance
上下文工程
```

### 13.2 读取：拼进 initial_prompt

```python
import os

def load_glossary(path, limit=30):   # 显式传 "<工作区>/glossary.txt"，不依赖当前目录
    if not os.path.exists(path):
        return ""
    terms = [l.strip() for l in open(path, encoding="utf-8")
             if l.strip() and not l.startswith("#")]
    terms = [t.split("<-")[0].strip() for t in terms]
    return "、".join(terms[:limit])      # 按实际引擎和可用上下文调整示例上限
```

只放词，不写成句子；提示词越长，模型顺着编内容的风险越大。

### 13.3 增量回写

转写结束后，从待核清单与 `[?]` 段里挑出**反复出现且已确认正确**的专名，建议追加。必须经用户确认后再写文件——不能把听错的名字自动固化进词表。

### 13.4 后处理替换（保守）

下例只生成候选更正稿，按已标注的误写过滤短词。保留原稿，结合语境核对后再采用，不能对引文盲目批量替换。

```python
import os

def apply_fixes(text, path="glossary.txt"):
    if not os.path.exists(path):
        return text
    for line in open(path, encoding="utf-8"):
        if "<-" not in line or line.startswith("#"):
            continue
        right, wrongs = line.split("<-", 1)
        for w in wrongs.split(","):
            w = w.strip()
            if len(w) >= 3:
                text = text.replace(w, right.strip())
    return text
```

替换了几处、用了哪几对，写进校验记录，便于回溯。

---

## 14. 耗时估算基准

### 14.1 量级参考（非承诺）

RTF = 转写耗时 ÷ 素材时长。下表为历史估算示例，缺可回查的实测环境，不当作本次测速。机器、音频质量、语言都会让结果浮动。

| 引擎 / 档位 | 硬件 | RTF 量级 | 1 小时音频约需 |
|---|---|---|---|
| faster-whisper small | CPU int8 | 0.3–0.8 | 20–50 分钟 |
| faster-whisper medium | CPU int8 | 1.0–1.5 | 60–90 分钟 |
| faster-whisper large-v3 | CPU int8 | 2–4 | 2–4 小时 |
| mlx-whisper large-v3-turbo | Apple Silicon | 0.05–0.15 | 3–9 分钟 |
| whisper.cpp small | Apple Silicon | 0.2–0.4 | 12–25 分钟 |

首次运行可能另有模型下载时间，取决于缓存、网络和模型体积。

### 14.2 报耗时公式

```text
基础耗时 ≈ 素材时长 × RTF + 分片合并开销 + 实际下载开销
串行交叉复核另加相应区间时长 × 第二引擎 RTF 和比对开销
```

对耗时不确定的长任务给区间和估算依据，按首片实际速度更新。

### 14.3 实测校准（更准，优先用）

例如取 60 秒有代表性的音频计时，避开长片头静音：

```bash
ffmpeg -ss 0 -t 60 -i "<工作区>/audio.wav" "<工作区>/probe.wav" -y
/usr/bin/time -p <转写命令> "<工作区>/probe.wav"
```

用 `real` 秒数除以样本实际秒数得到该片段的 RTF，再估算总时长。注明预热和模型加载是否计入。换硬件、语言或模型时重新判断能否沿用。

### 14.4 容易低估的情况

- 多人抢话、背景音乐重，静音检测可能反复触发。
- 分片过碎，每片都需要额外启动和合并时间。
- 交叉复核模型档位不同，第二遍可能比第一遍更慢。
