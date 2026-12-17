# 原神架构说明

原神解析层的设计原理、流水线、结构推断判据与否决规则。上游实测事实与完整陷阱清单见 [data-source.md](data-source.md)，产出格式见 [manual.md](manual.md)。

---

## 核心难点：混淆字段名每版全变

原神弃用前身网页爬虫（HoneyHunterWorld 全站 403、图遍历漏爬、四语独立请求不齐、改 parser 需重爬 7 小时），改为基于 [Dimbreath/animegamedata2](https://gitlab.com/Dimbreath/animegamedata2) 的离线全量快照（约 40 秒重跑；上游迁移背景见[开发指南·上游搬过一次家](dev-guide.md#上游搬过一次家)）。

`BinOutput/` 下的 JSON 字段名是逐版本全换的混淆串（抽查 6.3.0 → 7.1.0 的六个版本，同一文件的顶层 key 无一重合，7.1.0 起还开始省略取默认值的字段）。因此**本项目不硬编码混淆字段名，只靠结构特征推断**：
- 6.6.0 → 7.0.0 字段名全变，解析代码未改即零失败通过。
- 7.1.0 省略默认值导致按固定键集合分组的 Quest 推断只认出 319/4417 个任务（报告当场红掉，未静默），改为按连通分量并族后修复，同源的另外四处问题一并改掉（详见 [data-source.md 陷阱清单](data-source.md#陷阱清单)第 11 条与[历史回归记录](../dev-records.md#原神-670-与-710-回归)）。

---

## 流水线与模块

运行时目录均位于仓库根的 `upstream/genshin/`、`build/genshin/`、`corpus/genshin/`：

```text
 snapshot (唯一联网) ──→ upstream/ + build/snapshot.json
         ↓
 index ──────────────→ build/index/{talks,quests,reminders,pronouns,readables}.jsonl
         │             build/index/voices.json + build/unparsed.jsonl
         │             （reminders / pronouns / readables 不经 assemble，emit 直接读）
         ↓
 assemble ───────────→ build/assembled.jsonl（任务树，文本仍保留 TextMapHash）
         ↓
 emit ───────────────→ corpus/{quests,reminders,terms,pronouns,readables}_{chs,en,jp}.jsonl.zst
                       + report.json + manifest.json
```

关键约束：
- **获取与解析分离**：`snapshot` 外禁止联网；每阶段产物落盘，可单独重跑。
- **`assemble` 不解引用文本**：保留 TextMapHash 到 `emit` 一次按多张 TextMap 展开，使各语种逐行对齐成为结构保证。
- **内存控制**：TextMap 只保留用到的 hash 子集，index 阶段流式写 JSONL。

模块边界（快照、CLI、产物包、契约机制在 `gametext.core`）：

| 模块 | 职责与边界 |
| --- | --- |
| `__init__.py` | `Upstream` 配置与阶段接线 |
| `textmap.py` | 合并加载 `TextMap<LANG>` 与 `TextMap_Medium<LANG>` |
| `infer.py` | 纯结构推断（混淆 JSON → 统一 schema），不认识"任务/对话"等业务概念 |
| `index.py` | 遍历 `BinOutput/Talk`、`BinOutput/Quest` 等，产出规范化中间层 |
| `assemble.py` | 装配任务树（`MainQuest`/`Quest`/`CodexQuest`/`Talk`），不碰混淆字段名 |
| `voice.py` / `readable.py` | Voice 触发映射推断；`Readable/` 与阅读配置表读取 |
| `emit.py` / `contract.py` / `report.py` | 多语种展开、内容契约声明、完整性校验与报告 |

---

## 结构推断

核心判据一览（全部可独立验证）：

| 目标字段 / 关系 | 判据 |
| --- | --- |
| 对话数组 | 顶层「元素全为 dict 的数组」，含 `talkRole` 优先，其次最长；空数组合法 |
| 说话人 `talkRole` | 值为 dict 且含 `TALK_ROLE_` 前缀枚举值；`_id` 或 `id` 为 NPC id，缺枚举值按 `TALK_ROLE_NONE` |
| `nextDialogs` | 值为整数数组且出现次数最多的字段 |
| `dialogId` | 与 `nextDialogs` 并集重合度最高（实测 0.90–0.92，低于 0.5 判失败）；无 next 时退回「逐节点唯一且查不到文本」 |
| 正文与附加文本 hash | 按 **覆盖率 × TextMap 命中率** 选正文（全为 0 留空不硬猜）；其余命中率 ≥ 0.5 按覆盖率排为说话人名/头衔 |
| 任务 ↔ talk 引用 | 以已知 `MainQuest` / `talkId` 全集当锚点反查路径，再用贪心集合覆盖挑真引用（新增覆盖 < 0.5% 停） |
| 标题 vs 描述 vs 步骤 | 均命中 TextMap，靠**文本长度中位数**区分（6.6.0 实测：标题 5 字、步骤 9 字、描述 32 字） |

### 对话与任务推断细则

- **对话按 schema signature 聚合**：以顶层 key 集合为单位汇总证据，单节点/空 talk 沿用同组结论（`Talk/Quest` 22 339 个文件只归为 4 种 signature）。正文评分必须同时看覆盖率与命中率（仅看命中率会和覆盖 4.3% 的说话人名打平；仅看覆盖率在 schema 2 命中率 0.71 时会误伤正文）。`DIALOG_UI_*`/`TALK_SHOW_*` 等明文枚举原样保留。
- **扩展至全部 15 个 Talk 子目录**：`FreeGroup`/`NpcGroup` 的 next 跨文件、`NpcOther` 无 next，靠后备 `_id_by_uniqueness`（逐节点唯一且 TextMap 命中率接近 0）兜底，并配合[两道否决](#两道否决)防造垃圾。同一 `talkId` 的多份文件按 `dialog_id` 合并（仅取节点最多的一份曾漏 1465 条台词）。
- **`BinOutput/CodexQuest/` 与 `ExcelBinOutput/`**：前者递归找「hash + 明文语义 tag」二元对象（全量 12 种 tag 见 [data-source.md](data-source.md)）；后者字段基本明文，大多直接按名取；`ReminderExcelConfigData` 的全部字段与 `LocalizationExcelConfigData` 的行 id 在 7.3.0 成了混淆名，改为按值的形状认（行 id 用 `infer.infer_row_id`：每行都有、两两不同的整数字段；Reminder 各角色的判据见 `Indexer._reminder_layout`），每个角色恰好一个候选，否则整表判失败。
- **`BinOutput/Quest` 按家族聚合**：7.1.0 省略默认值导致 4417 个文件拆成 1376 个 signature，改为按「共享任一键」求连通分量并族；不同 schema 混淆名不相交，明文键（`id` 等）会跨 schema 共享，所以主格式里 `mainQuestId` 重复时记非预期失败（7.0.0 主格式与遗留格式仍分属两族，7.1.0 只剩一族）。
- **引用路径用贪心集合覆盖**：仅看命中率曾多收 5748 条假引用；贪心集合覆盖（新增覆盖 < 0.5% 停止）实测只选唯一真路径（`quest_talk_refs == quest_talk_hit == 21960`，零悬空），正确拒绝仅增 42 个 id 的内部分支列表。
- **步骤与标题描述双源回落**：`QuestExcelConfigData` 的 `stepDescTextMapHash` / `guideTipsTextMapHash` 为死字段（17 814 条只有 698 条查得到文本，解出来还是剧情简介而非步骤），步骤文本全取 `BinOutput/Quest`（命中 99.97%，步骤数 31 045）；主任务标题/描述优先用 Excel hash，查不到时回落 BinOutput hash。
- **去重两类上游副本**（6.6.0 实测）：`BinOutput/Quest` 94 个遗留格式文件全与主格式重复且无 talk 引用，整批丢弃；334 组重复 `talkId`（多为 hex + 数字）取文件名等于 `talkId` 的正本（334/334 唯一命中）。

### 两道否决

推断越强越要防"报告全绿但产出垃圾"：

1. **文本得分阈值（`MIN_CONTENT_SCORE = 0.1`）**：低于阈值即判定非对话列表。五个 `*Group` 容器目录得分 < 0.01（早期曾误解出 20 274 节点仅 3 条有正文），真对话目录得分 0.28–0.99。
2. **失败分级**：整个子目录无有效对话记为结论（`failures_expected`）；有效目录内个别文件失败记为事故（`failures_unexpected` > 0 则流水线非零退出），所有失败连同路径与原因落盘到 `build/genshin/unparsed.jsonl`，禁止静默 `except: pass`。

### 显式与推测归属

未获任务显式引用的 talk 按 `talkId` 最长前缀匹配 `mainQuestId`（实测 98.62% 符合前缀规则），严格通过 `attribution: "explicit" | "inferred"` 区分（7.1.0 为 31.7 万显式 / 3.4 万推测，另 1.7 万个 NPC 闲聊等不归属任务）。

### 配音映射

`voice.py` 只读 `BinOutput/Voice/` 的 `Items` 与 `Lut`，按明文枚举 `Dialog` / `DungeonReminder` 找触发字段，按触发字段名聚合 schema，与已知 Talk / Reminder id 集合对照（唯一命中率 ≥ 0.9 才认参数；歧义、无候选或缺源目录均硬失败，不沿用旧索引）。`Items` 另要求对象内含 `.wem` 路径。

两源取并集写 `build/index/voices.json`：任务对话按 `dialog_id` 补标 `voiced`，未命中保持 `unknown`（不推测 `unvoiced`/`generic`）；Reminder 优先按 `reminder_id` 补标 `voiced`，未命中再依 `hasAudio`（含 7.1.0 默认值补全）。任务覆盖按产物 dialog 行计，reminder 补标按原始表行计（不混入链汇合造成的产物重复行）。

### 阅读面板长文本

`readables_*` 含两类来源（上游实测见 [data-source.md 的 Readable 一节](data-source.md#readable阅读面板的正文)）：
- **`Readable/` 目录**：按 `LocalizationExcelConfigData` 同行对齐；不认混淆列名，按取值匹配 `…/Readable/<语种>/<名>` 认语种。同行同语种多文件、整表认不出或任一目标语种缺 `Readable/<语种>/` 目录均记非预期失败（防止稀疏规则漏语种导致整列静默变 `null`）；「语种目录缺失」与「个别文件不存在」分开计数。
- **阅读配置表**（`readable.TABLES`：邮箱信件、教程说明页、活动来信、角色故事）：在 TextMap 命中率 ≥ 0.5 的顶层整数字段中取**文本长度中位数最长**者为正文；中位数 < 20 字则整表判失败。

行集合仅看 CHS：CHS 无文本或过 `readable.normalize` 后与任务对话 / 语音字幕某句整段相同的不收（避免下游叠加抢同一段字）。

---

## 上游的坑

完整清单见 [data-source.md 陷阱清单](data-source.md#陷阱清单)，最核心三条：
1. **双 TextMap 不相交**：`TextMap<LANG>` 与 `TextMap_Medium<LANG>` 必须合并，只查前者漏约 20% 对话正文。
2. **`DialogExcelConfigData.json` 残缺**：不能作对话主源（抽样 31 条 0 命中），对话主源在 `BinOutput/Talk/`。
3. **`QuestExcelConfigData.stepDescTextMapHash` 为死字段**：17 814 条只有 698 条查得到文本（且是剧情简介），真步骤文本在 `BinOutput/Quest/`。

---

## 报告与校验

`corpus/genshin/report.json` 每次 `emit` 生成：
- **硬失败（非零退出）**：任一产物各语种行数或逐行 id 不一致、index 或 assemble 阶段 `failures_unexpected > 0`（含语音字幕推断失败、Voice 映射缺源/歧义、Readable 语种目录缺失、按明文名取的 Excel 字段整表缺失）、输出主任务数少于上游。
- **区分「上游缺译」与「解析失败」**：查不到文本时回查 CHS——CHS 有而本语种无为上游未本地化（多为 `$HIDDEN`/`test`，记录不报警）；全语种均无才值得报警，避免非中文未解析率虚高至 40%（6.6.0 实测：EN 缺的 1665 条标题里 93% 的中文原文就是 `$HIDDEN` / `(test)` / `$UNRELEASED`，EN 这类上游未本地化的有 12 000 余条）。
- **告警项（抓回归，不阻断）**：各语种未命中数、`null` 节点数、悬空 `next`、空对话任务数、未引用 talk 数、悬空 talk 引用数。

---

## 调研与核验记录（按需查阅）

### 与旧爬虫的交叉校验

拿旧爬虫留存的 3818 条独立抓取结果（维护者本机，未入库）运行 `tools/genshin/crosscheck.py`，按 `mainQuestId` / `dialogId` 对齐验证字段与 TextMap 无错接（6.6.0 结果）：

| 共有 dialogId 268 963 条 | 条数 | 占比 |
| --- | ---: | ---: |
| 逐字相同 | 258 834 | 96.23% |
| 去掉富文本标记后相同 | 951 | 0.35% |
| 仅占位符差异（新数据保留 `{NICKNAME}` 更忠实） | 8 729 | 3.25% |
| **真不同**（抽样看基本仍是占位符 / 富文本这类差异，只是判据没切出来） | **449** | **0.17%** |

覆盖面对比：任务旧 3818 / 新 4075（仅旧 27 条全是随机委托，仅新 284 条含 201 条真漏爬）；台词旧 273 864 / 新 318 552（仅新 34 425 条；仅旧 4436 条，其中 2613 条只是归属到了别的任务，真正缺 1823 条占 0.67%）；为旧数据 1117 个空对话任务中的 533 个补回 8961 条台词（World Quests 占 491 个），这就是前身 parser 一句贪婪正则加 `except: pass` 的实际损失面——前身 29% 的任务对话为空，所以本项目禁止静默跳过。

旧爬虫本身的毛病（2026-09-09 实测），是「多语言同源对齐、落原始数据」两条原则的来历：站点全站 403（带完整浏览器头亦然）；5 条任务因单次请求超时被静默丢弃、2 条永久缺日文；chs/en/ko 各 3818 行、ja 只有 3816 行；不落原始 HTML，改 parser 只能重爬。

6.6.0 → 7.0.0 升级时解析代码一行没改：非预期失败仍为 0，对话未解析率 0.05% / 0.79% → 0.04% / 0.82%，与旧爬虫的逐字相同率仍是 96.23%。

### 记录在案，不做

以下均已评估，前提未变前不做：

| 项 | 规模 | 不做原因 |
| --- | --- | --- |
| NPC 随机委托（`RandomMainQuestExcelConfigData`） | 27 个任务 | 随机拼装模板文本，纳入会污染剧情语料 |
| 40 个未混淆文件（文本命中 0.41） | 40 个文件 | 命中率不足以确认文本字段，强纳易出垃圾 |
| 悬空 `next` 引用 | 288 条（0.08%） | 已计数上报，逐条排查收益极低 |
| 版本间 diff 工具 | — | 全量重跑仅 40 秒，需要时直接比两份 `corpus/genshin/` |
| 说话人名反查 `NpcExcelConfigData` | — | 现有说话人字段已够用，补全属于锦上添花 |
| 不归属任务的 talk（NPC 闲聊、Gadget、Coop 等） | 1.67 万 talk / 8.7 万节点 | 留在 `build/genshin/index/talks.jsonl`；拿 FlowOCR 的 5 段直播录像实测，库里找不到的屏幕文字里只多认出 11 条（大半是 UI）；要做 NPC 语料时再出产物 |

### 与社区项目的关系

解析代码全部自写。调研过的社区项目均不适用（仅借鉴了方向：`Grasscutter` 提示 `BinOutput/Quest` 连接点、`Gongzhui` 提示 `CodexQuest` 语义 tag）：

| 项目 | 未采用原因 |
| --- | --- |
| [Grasscutter](https://github.com/Grasscutters/Grasscutter) | 依赖已反混淆资源包，无混淆名映射 |
| [WeedwackerPS/DataParser](https://github.com/WeedwackerPS/DataParser) | 停更于 2022 年 |
| [Gongzhui/genshin-archon-quest-extractor](https://github.com/Gongzhui/genshin-archon-quest-extractor) | 仅覆盖魔神任务，硬编码 5.5.0 混淆名 |
| [theBowja/GenshinData-scripts](https://github.com/theBowja/GenshinData-scripts) | 只处理明文 `ExcelBinOutput`，不碰 `BinOutput` |
| [mrzjy/GenshinDialog](https://github.com/mrzjy/GenshinDialog) | 作者自述已过时 |
