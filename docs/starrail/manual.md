# 使用说明：产出的语料

`uv run gametext starrail all` 产出的东西长什么样、各字段什么意思。怎么跑见 [README](README.md#快速开始)。

每个字段的类型、能否为 null、取值范围以内容契约 [`src/gametext/starrail/contract.py`](https://github.com/caca2331/game-text-data/blob/main/src/gametext/starrail/contract.py) 为准（规则见根架构说明的[内容契约](../architecture.md#内容契约)），本文讲各表的来历与取舍。

## 输出

```
corpus/starrail/
├── missions_{chs,en,jp}.jsonl.zst    任务：元数据 + 按脚本分组的对话事件流
├── dialogues_{chs,en,jp}.jsonl.zst   任务外对话：按来源目录分桶
├── messages_{chs,en,jp}.jsonl.zst    短信
├── sentences_{chs,en,jp}.jsonl.zst   全量台词表：每句一行，带 sources
├── terms_{chs,en,jp}.jsonl.zst       短名词
├── textjoins_{chs,en,jp}.jsonl.zst   玩家起名的占位 {TEXTJOIN#n} 的候选
├── cutscene_captions_{chs,en,jp}.jsonl.zst   过场字幕：一段过场一行，带时间轴
├── readables_{chs,en,jp}.jsonl.zst   阅读面板长文本：书籍正文，一卷一行
├── report.json                          完整性报告
└── manifest.json                        清单（产物包协议）
```

各表各语种行数相同、逐行 id 相同（`--compress none` 出 `.jsonl`）。清单与打包的协议见根[架构说明](../architecture.md#产物包协议gtd-bundle1)：`uv run gametext starrail bundle` 打包进仓库根的 `out/`，发布用 `release`、记进 `releases/starrail/fingerprints.tsv`。

崩铁的本地化是完整的：四语种 TextMap 条目数几乎相同，"上游缺译"计数为 0，各语种未解析率完全一致。

## 对话是有序事件流，带分支

不是一个台词列表 —— 顺序即剧情顺序，选项与跳转都在里面：

```
talk    [受伤的云骑] 帝弓庇佑，你们不是「药王秘传」的人……
talk    [三月七] 你可别再乱动了，让咱看看有什么办法能让你快点好起来。
option  →「（提供治疗）」 trigger=TalkSentence_102120928
option  →「（暂时放弃）」 trigger=TalkSentence_102120930
wait    TalkSentence_102120928        ← 选「提供治疗」走这条
talk    [三月七] 来吧，服下这个，对快速恢复有帮助的。
wait    TalkSentence_102120930        ← 选「暂时放弃」走这条
talk    [三月七] 咱们手头竟然没有可以救急的东西吗？
```

事件按脚本分组（`scripts[].events[]`），四种 `kind`：`talk`（台词）、`option`
（分支选项，带 `trigger` 与 `reply`）、`trigger` / `wait`（控制流锚点）。**分支的边靠
`option.trigger` 与后续 `wait.custom_string` 配对**还原。

台词引用有两种形态：数字字段 `TalkSentenceID`，和编码在自定义字符串里的 `TalkSentence_<数字>`。`option.reply` 就是选项 `TriggerCustomString` 指向的那句回答（"选了之后 NPC 说什么"）；`trigger` / `wait` 事件若编码了台词也一并展开。承载台词的容器有 7 种 `$type`（`PlayAndWaitSimpleTalk` 最多，其次 `PlayOptionTalk`），解析见 [`src/gametext/starrail/script.py`](https://github.com/caca2331/game-text-data/blob/main/src/gametext/starrail/script.py)。

## 全量台词表 `sentences_*`

`TalkSentenceConfig` 的每句台词一行，按 id 排序，带说话人、语音 id 与 `sources`（引用它的脚本，没人引用就是空数组），一句不漏。约三分之一的台词没有任何脚本引用（多是过场演出的配音，为什么见[架构说明](architecture.md#没人引用的台词)），但它们在屏幕上是有的，所以单出这张表（下游 FlowOCR 实测：两段 10 分钟切片里能在语料中找到的屏幕文字，从 47 条涨到 204 条）。

**这张表不做"按 id 连号归到哪个脚本"的推断。** 例子摆在那里：`DS105430507` 先
`PlayTimeline`，时间轴里念的 153050701–703 没人引用，紧接着的选项 153050704–706 引用在
这个脚本里——id 连号，要不要据此归组是下游的判断，这里只保证不漏、并附上已知的引用。

## 任务外对话 `dialogues_*`

`Config/Level` 与 `Story` 下除任务目录之外的全部脚本，加上任务根目录下目录名不是 MainMissionID 的活动 / 教程脚本。没有任务归属，按来源目录分桶（4.5.0 的脚本数）：

| 来源 | 脚本数 | | 来源 | 脚本数 |
| --- | ---: | --- | --- | ---: |
| `Mission`（任务根目录下归不了属的活动/教程目录） | 5103 | | | |
| `MunicipalChatConfig` | 2488 | | `NPC` | 416 |
| `GroupGraph` | 2046 | | `SubLevelGraph` | 316 |
| `PropDialogue` | 1235 | | `Maze` | 141 |
| `Rogue` | 767 | | `LevelInstanceGraph` | 129 |
| `RogueDialogue` | 581 | | `CrowdBubble` | 122 |
| `NPCDialogue` | 578 | | 其余 10 类 | 369 |

### 地点与交互标题

这批对话本来就不属于任何任务，但有两条**查得证**的线索，都不用猜：

| 线索 | 怎么来的 | 覆盖 |
| --- | --- | ---: |
| `location` | 路径里的 `F<FloorID>` 段（`.../MunicipalChatConfig/F10001001/...`）→ `MazePlane` 的 `PlaneName` | 4.7.0：4200 / 14 195 = **29.6%**（活动/教程脚本的路径里没有 FloorID） |
| `interact_title` | `DialogueNPC` / `DialogueProp` 的 **`ActPath` 直接指向脚本文件**，顺带给出交互标题 | 638（产物行数口径） |

```
location=观景车厢 / Parlor Car
   [系统] 您有一条跨星际通讯信息，请及时查收。

interact_title=NPCName_Normal_Adele
   [阿德勒] 又见面了，最近你有没有发现什么新奇的小生物呢？
```

两条线索基本不重叠：带 FloorID 的是场景/城区脚本，带 ActPath 的是 NPC/物件交互。
查不到就留空，不猜。

`{TEXTJOIN#n}`（玩家选的飞船名之类的动态占位符）**只在标签里解**：实测有 449 个区域名就是 `{TEXTJOIN#87}`，用 `TextJoinConfig` 的 `DefaultItem` 替换（87 → 晖长石号）。**对话正文一律保持原样**：占位符本身是信息（玩家的选择），要不要替换是下游的事；候选整张在 [`textjoins_*`](#玩家起名的占位-textjoins_)。

## 短信 `messages_*`

`MessageItemConfig` 等四张表，全明文，不需要推断：

```
组 10002  联系人 黑塔 / Herta
  NPC        嘿，{NICKNAME}，我是黑塔，有好事找你
  NPC        速来我的办公室！等你！
  PlayerAuto ？
  选项        可你就在我旁边啊          ← NextItemIDList 有多个后继就是分支
  选项        你直接说不就行了
  NPC        [自动回复]您好，我现在有事不在，一会也不会和您联系
```

结构是 `MessageGroupConfig`（组 → 联系人 + 分节）→ `MessageSectionConfig`（分节 →
起始消息）→ `MessageItemConfig`（消息 → `NextItemIDList`）。分支就是后继多于一个。

**`OptionText` 只在玩家发的那条上有意义。** NPC / System / PlayerAuto 行也带这个字段，
但 4.6.0 时值是查不到的残留 hash（1157 条），照单全收会凭空造出 26% 的"未解析率"，还会给 NPC
消息安上一个不存在的选项标签。4.7.0 起上游把台词、任务、短信表里查不到文本的 hash 字段都删掉了，这批残留随之消失，非玩家行上只剩 36 条带这个字段；规则照旧只认玩家行。

## 配音标记 `voice`

每句台词（`missions` / `dialogues` 的事件、选项的回答、`sentences` 的每一行）带一个四态字段，
下游用它区分"这句屏幕上的字有没有对应的语音"（比如拿 ASR 结果去重时）：

| 取值 | 判据 |
| --- | --- |
| `voiced` | 语音 id（`VoiceID` 并上 `TalkSentenceMultiVoice` 的多段语音）在 `VoiceConfig` 里查得到，且至少一段是**这句自己的**语音（资源路径非空、类型不是 `NoVoice`、不是泛用语音） |
| `generic` | 有语音，但挂的全是**泛用语音**：几段通用短语配给大量写着不同台词的对话框（支线、广播、生物叫声；JRPG 常见做法），播出来的和字幕内容对不上 |
| `unvoiced` | 没有任何语音 id；或挂着的语音类型全是 `NoVoice` / 路径为空 |
| `unknown` | 挂着语音 id 但 `VoiceConfig` 里一个都查不到；**短信一律 `unknown`** |

**泛用语音**的判据：同一段资源路径被 ≥2 句台词共用，而这些台词的中文去掉 `<…>` 标记、`{…}` 占位符与标点之后，
两两相似度有一对低于 0.6。只数"文本 hash 不同"是不够的——同一句带不带 `<color=…>` 是两个 hash、却是同一句话。
4.5.0 实测 191 段泛用语音、614 句 `generic`（例：`vo_ambient_wX_v420_broadcast_maomaogao_101` 被 27 句毫不相干的台词共用）。

`voice_id` 照旧保留（上游原值）。`unvoiced` 是按"上游只给录了音的台词挂语音"推的，
不是逐句听过；分布见 `report.json` 的 `index.sentence_voice_*`。

## 短名词 `terms_*`

TextMap 里"像名词"的短串逐条照搬，一个 TextMapHash 一行（`{"id": <hash>, "text": ...}`），给下游按屏幕上的字查译名用——
名牌上的人名、称号、任务目标这类短文本，常常不在任何台词的说话人字段里。口径和 genshin 相同：

- **只按形状收**（`emit.is_term`，只看 CHS 那份，所以各语种的行集合天然相同）：CHS ≤ 16 字
  （4.5.0 全量台词表里去重后的说话人中文名 5722 个，长度 P99 = 13）、含汉字或假名、不带句读 / 换行 /
  占位与富文本标记（`{TEXTJOIN#…}`、`<…>`）/ `test`。上游没有"这条是人名"的标记，所以不按"被哪张表引用"去筛。
- **出处**就是 `id`（TextMapHash），配上清单里的上游 commit 可以回查；行上不重复带 `upstream`。
- **不去重、不消歧**：同一个日文串可能对应几个 hash、几种中文，怎么取是下游的事。
- 本语种查不到写 `null`，计进报告的 `terms_missing`（4.5.0：EN 1 / JP 0）。

## 玩家起名的占位 `textjoins_*`

台词里的 `{TEXTJOIN#n}` 是玩家起的名字：宠物、飞船、社团、帖子标题…，游戏给几个候选让玩家选，有的还留一格「自定义名称」。
这张表一个 n 一行：`{"id": 54, "default": 0, "items": ["次元扑满", "扑满", "泡泡", "毛球", "白色恶魔"]}`（日文那份是日文的候选），
`default` 是默认项在 `items` 里的下标，`items` 按上游 `TextJoinItemList` 的顺序（默认项不在列表里时插到最前）。

- **出处**：`ExcelOutput/TextJoinConfig.json`（n → 候选 id 列表 + 默认项）与 `TextJoinItem.json`（候选 id → 文本 hash）。和标签里换默认值用的是同一次读。
- 候选文本原样保留富文本标记（`龙尊MK<unbreak>2000</unbreak>型`）；「自定义名称N」这类是玩家自己起名的那一格的占位文本。
- 本语种查不到写 `null`。4.6.0：676 个候选里 48 个上游本身没有文本 hash（多是任务描述里"还没做选择时什么都不显示"的默认空项，`textjoin_item_no_hash`），
  其余 628 个里 84 个有 hash 但各语种都查不到（`textjoin_item_absent_upstream`，全在 n = 280–285 这 6 个、台词里没有引用）。
- 为什么补它：下游 flowocr 按视频认玩家选的是哪个候选，把台词里的占位换成对应语种的名字；认不出就用默认项。

## 过场字幕 `cutscene_captions_*`

预渲染过场视频（`.usm`）与少数实时过场里烧在画面上的字幕。一段过场一行，`lines` 是按时间排好的字幕：

```json
{"id": "CS_Chap00_Act210", "source": "Config/CutSceneCaption/CS_Chap00_Act210_Caption.json", "video_ids": [8], "cutscenes": [],
 "lines": [{"start": 21.6, "end": 22.366, "text": "啊！", "position": null},
           {"start": 27.216, "end": 28.416, "text": "那是什么！", "position": null}, …], "upstream": {…}}
```

- **出处**：上游 `Config/CutSceneCaption/` 一个文件一段过场（文件名去掉 `_Caption.json` 就是 `id`，与视频文件同名）。
  `video_ids` / `cutscenes` 是反查来的"谁播它"：`ExcelOutput/VideoConfig.json`（预渲染视频）与 `CutSceneConfig.json`（实时过场）的 `CaptionPath`；
  两个都空的是没人引用的字幕文件（4.7.0 有 2 个，照收）。
- **时间**是相对过场开头的秒数，上游原值。上游的 JSON 省略取默认值的字段：文件第一条没有 `StartTime` 的（4.7.0 有 4 条）按 0 写，计进报告的 `index.caption_start_omitted`；
  别处缺时间、不是数、结束早于开始的不伪造，记成解析失败（`build/starrail/unparsed.jsonl`，报告硬失败；4.7.0 没有）。
- **位置**：`position` 是上游的 `Position` 原样，只有 `Center`（画面中央，4.7.0 有 8 条），其余为 `null`，即默认的字幕位置。上游另有 `EaseIn` / `EaseOut`（淡入淡出秒数）不输出。
- 这批文本**不在台词表里**：字幕的 hash 与 `TalkSentenceConfig` 一个都不重合，所以单独出表；各语种逐行 id、每行的 `lines` 条数与时间都相同（时间来自同一个文件）。
- 文本原样保留占位与富文本标记（`{RUBY_B#…}…{RUBY_E#}` 注音、按主角性别取的 `{M#…}{F#…}`）。查不到写 `null`：4.7.0 有 10 条各语种都查不到（`caption_absent_upstream`）。
- **缺口**：上游的这个目录停在 4.0.0，VideoConfig 指向的字幕文件有 **138 个不在仓库里**（主要是第三章后段、第四章后半与第五章的预渲染过场），
  这些过场的字幕这张表里没有。路径与引用者落在 `build/starrail/index/caption_missing.json`，计数是报告的 `index.caption_refs_missing_file`。
  实时过场（时间轴 `.playable`）里念的台词多在[全量台词表](#全量台词表-sentences_)里 `sources` 为空的那批，不在这张表。

## 阅读面板长文本 `readables_*`

阅读界面上的长文本，一行一篇全文，和原神的 `readables_*` 同一种形状与口径（`id`、`source`、`text`）：

```json
{"id": 190101, "source": "LocalbookConfig", "text": "<align=\"center\"><i>每种花背后都有它们独特的故事与花语，…</i></align>\n…"}
```

- **收什么**（4.7.0，共 1144 条）：现在只有书籍，`ExcelOutput/LocalbookConfig.json` 一行是书的一卷（`id` 是 `BookID`，`BookContent` 是整卷正文）。
  系列名（`BookSeriesConfig`）、卷名是短标签，不进这张表，CHS ≤16 字的在[短名词](#短名词-terms_)里。遗器、光锥、角色故事这类别的阅读面板文本还没收；以后加进来时 `source` 是那张配置表名，**唯一标识一行用 `(source, id)`**。
- **全文、不切段**：TextMap 里的字面量 `\n` 换成了真换行，首尾空白去掉；占位、富文本标记（`<align=…>`、`<i>`、`{RUBY_B#…}`）原样保留。切段、清洗是下游的事。
- **已经在台词里的不收**：中文全文与全量台词表或过场字幕里某一句整段相同的不收（4.7.0：0 条），免得下游叠加时两张表抢同一段字；中文没有文本的也不收（4.7.0：0 条）。行集合只看中文，所以各语种逐行 id 相同。收了多少、去掉多少记在报告的 `emit.readables_selection`。
- 其余语种查不到或只有空白写 `null`，计进报告的 `readables_missing`（按原因另有 `readables_missing_unresolved` / `readables_missing_empty`；4.7.0：0）。
  报告另有两道护栏：候选里中文没有文本的超过 1% 告警，上游有书而表是 0 行（又不是全被台词去重掉）算硬失败——上游改了字段名时会这样。

## 语种与压缩

默认出**中英日三语**（`CHS` / `EN` / `JP`，注意日文和韩文沿用上游命名 `JP` / `KR`）、产物 **zstd 压缩**（体积见[磁盘占用](../manual/guide/options.md#磁盘占用)；TextMap 按语种挑取从 868 MB 降到 170 MB）。

完整可用语种（13 种）、`--langs` / `--compress` 用法与 Python 读取示例见[命令行选项、语种、压缩与磁盘管理](../manual/guide/options.md)；压缩取舍依据见根架构说明的[产物格式](../architecture.md#产物格式jsonl--zstd)。
