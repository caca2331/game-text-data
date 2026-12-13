# 支持的游戏与语料总览

Game Text Data 目前支持三款游戏，都从社区维护的离线解包仓库提取，输出多语言逐行对齐的 JSONL 语料。

## 三款游戏横向对比

| 游戏 | 命令代号 | 上游仓库 | 默认语种（文件后缀） | 产出的表 |
| --- | --- | --- | --- | --- |
| **原神** | `genshin` | [Dimbreath/animegamedata2](https://gitlab.com/Dimbreath/animegamedata2) | `CHS` / `EN` / **`JP`**（共 15 语可选） | `quests`、`reminders`、`terms`、`pronouns`、`readables` |
| **崩坏：星穹铁道** | `starrail` | [Dimbreath/turnbasedgamedata](https://gitlab.com/Dimbreath/turnbasedgamedata) | `CHS` / `EN` / **`JP`**（共 13 语可选） | `missions`、`dialogues`、`messages`、`sentences`、`terms`、`textjoins`、`cutscene_captions`、`readables` |
| **绝区零** | `zzz` | [dimbreath/ZenlessData](https://git.mero.moe/dimbreath/ZenlessData)（Gitea） | `CHS` / `EN` / **`JA`**（共 13 语可选） | `scenes`、`quests`、`messages`、`loose`、`terms` |

当前对应的游戏版本与各表条目数见各游戏的现状页（下面每款的「详细文档」第一个链接）；已发布过的版本与 `rev` 见[指纹表](bundle.md#2-核对指纹与-rev)。

> **注意语言代码差异**：原神和星铁沿用上游命名 `JP` / `KR`，绝区零沿用上游命名 `JA` / `KO`。清单 `manifest.json` 里会统一映射成标准 BCP-47 语言码（`ja` / `ko` / `zh-Hans`）。

---

## 各游戏特点与已知边界

### 原神（`genshin`）

- **涵盖内容**：任务元数据与对话节点图（`quests_*`）、边走边说的语音字幕链（`reminders_*`）、短名词对照（`terms_*`）、按主角性别切换的称谓与日文句尾（`pronouns_*`）、书籍/信件/教程/角色故事等阅读面板长文本（`readables_*`）。
- **特点与边界**：
  - 对话保留扁平节点与 `next` 边，不拍平成线性剧本，避免破坏分支。
  - 任务对话的配音标记 `voice` 从 `BinOutput/Voice/` 事件映射补标（命中的标 `voiced`），其余标 `unknown`（缺映射不等于没有配音）。
  - 废弃或内部任务（`$HIDDEN` / `(test)` 等）保留在语料中，交给下游按需过滤。
- **详细文档**：[原神现状与快速开始](../../genshin/README.md) · [原神语料详解](../../genshin/manual.md) · [字段契约 `contract.py`](https://github.com/caca2331/game-text-data/blob/main/src/gametext/genshin/contract.py)

### 崩坏：星穹铁道（`starrail`）

- **涵盖内容**：任务与有序对话事件流（`missions_*`，含选项分支）、任务外对话（`dialogues_*`，部分带地点名与交互标题）、短信分支（`messages_*`）、全量台词表（`sentences_*`，一句不漏）、短名词（`terms_*`）、玩家起名占位候选（`textjoins_*`，`{TEXTJOIN#n}` 的候选）、过场字幕（`cutscene_captions_*`）、书籍正文（`readables_*`）。
- **特点与边界**：
  - 全量台词表保留所有 `TalkSentenceConfig` 台词（含未被脚本引用的实时过场台词），每句附四态配音标记 `voice`（`voiced` / `generic` / `unvoiced` / `unknown`）。
  - 上游过场字幕目录 `Config/CutSceneCaption/` 停在 4.0.0，之后的预渲染过场视频字幕不在上游仓库里。
  - 阅读面板目前收录书籍正文（`LocalbookConfig`），遗器、光锥、角色故事暂未收录。
- **详细文档**：[星穹铁道现状与快速开始](../../starrail/README.md) · [星穹铁道语料详解](../../starrail/manual.md) · [字段契约 `contract.py`](https://github.com/caca2331/game-text-data/blob/main/src/gametext/starrail/contract.py)

### 绝区零（`zzz`）

- **涵盖内容**：剧情场景与有序台词（`scenes_*`）、任务与前置/后继链（`quests_*`）、短信分支图（`messages_*`）、没进前三表的全部 TextMap 散条目（`loose_*`，含漫画过场、AutoEvent、教程、UI 等）、短名词（`terms_*`）。
- **特点与边界**：
  - 剧情场景行上**没有说话人字段**，只提供该场景的出场角色表 `cast`；GalGame / Chat 的对话选项和跳转分支在上游数据里拿不到。
  - 短信是绝区零里唯一带有完整步骤编号与跳转分支图的对话。
- **详细文档**：[绝区零现状与快速开始](../../zzz/README.md) · [绝区零语料详解](../../zzz/manual.md) · [字段契约 `contract.py`](https://github.com/caca2331/game-text-data/blob/main/src/gametext/zzz/contract.py)

---

## 通用数据约定

三款游戏的语料共用以下约定（细节见[架构说明](../../architecture.md)）：

- **同源逐行对齐**：同一张表在不同语种的文件里行数完全相同、逐行 `id` 完全相同，读取多语种对照时可直接按行号一一对应。
- **缺文本写 `null`**：某条文本在某个语种里查不到时写成 `null` 而不是空字符串，并在 `report.json` 里如实计数。
- **原样保留占位与富文本**：`{NICKNAME}`、`{F#她}{M#他}`、`{TEXTJOIN#n}`、`<color=...>`、`{RUBY_B#...}` 等标记全部原样保留，是否清洗或替换交给下游决定。
- **权威字段定义在代码里**：每张表每个字段的类型、是否允许为 `null`、枚举值范围和表级不变量，唯一权威来源是各游戏模块里的 `contract.py`，每次 `emit` 都会逐行校验，违反即拒绝出包。
