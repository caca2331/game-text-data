# 绝区零架构说明

绝区零解析层的双源分工、`FileCfg` 推断、上游边界与已踩陷阱。上游实测与证据见 [data-source.md](data-source.md)，产出格式见 [manual.md](manual.md)。

---

## 双源分工与 `FileCfg` 推断

绝区零上游由两类文件清晰分工：

| 来源 | 提供什么 | 解析特点 |
| --- | --- | --- |
| `TextMap/` | **剧情文本本身** | key 是明文语义标识（如 `Main_GalGame_Chapter000_1000003_001`、`QuestName_10010001`），可直接提取并排序 |
| `FileCfg/` | **结构**：场景类型、任务链、短信分支 | 1499/1721 个文件名明文（222 个 hash），**字段名一律混淆**，按文件名当锚点 + 推断字段 |

### 四条推断原语（`src/gametext/zzz/filecfg.py`）

| 原语 | 判据 |
| --- | --- |
| `id_field` | 整数、每行都有、全表唯一 |
| `text_fields` | 取值大量命中 TextMap 明文 key，按 key 前缀命名（同时证明是文本字段与具体语义） |
| `ref_fields` | 取值大量命中已知 id 全集（并联比率与绝对命中数，防旧版本阈值打穿） |
| `order` | 行内字段顺序（来自上游类定义，跨版本比字段名稳定） |

**否决规则（任一失败均为硬失败）**：`Perform` 主键须覆盖 ≥40% 场景 id；`Quest` 须找到 `QuestName_*` 字段；`Message` 须推出 step 字段。

### 三个关键推断结论

1. **`PerformTemplateTb` 主键即长场景 id**（覆盖 81%）：顺带给出资源路径 `.../Perform/Data/<Kind>/<Group>/<name>_<id>.asset`，为 20 647 个场景标出 `Chat` / `Bubble` / `BubbleStory` / `GalGame` 与分组。
2. **任务链方向按 id 序推断**：`QuestConfig` 两字段互为严格逆关系（5903/5903 双向对称），91.9% 的边前置字段指向更小 id，置信度记入 `report.json`。
3. **扫桥表排除表自身主键**：`KnowledgeConfigTemplateTb` 主键与 Perform id 空间偶然重叠 60%（假桥）；联接 Perform 时还要求场景 id 至少 6 位（短号只在本类别内唯一）；桥表两侧的字段都要像逐行引用，单个 id 占命中数 90% 以上的是常量撞上了 id 全集，不收、记进报告（3.4.0 `TrialBattleQuestTemplateTb` 的假桥）。

---

## 上游边界：对话分支拿不到

`PerformTemplateTb` 只给资源路径，**`Data/ScriptConfig/` 不在上游仓库中**。因此：
- **GalGame / Chat 的对话分支与逐行说话人**均在脚本资源里，拿不到；
- **短信**是唯一分支写在 `FileCfg` 里的对话（step、选项、跳转目标齐全，`Option01_*` 全属短信）；
- **场景 → 任务仅连上 409 个场景**：已查证 `MainCityQuestTemplateTb`、`MainCityObject`、`InteractDataTemplateTb` 均无指向 Perform 的字段，且 447 条已知边上场景 id 与任务 id 无编号前缀关系（触发关系同样在缺失脚本里）。`MainCityObject` 虽关联 `CommonDialogue_*` 日常问候，但全库仅 50 条，不单开管线。

上述缺口均记在 [data-source.md](data-source.md) 与 `report.json` 的 `known_gaps` 中。

---

## 踩过的几个点（仍然成立）

1. **`Overwrite` 是覆盖层而非并集**：774 条中 611 条与主表重叠且全为修订版，必须先主表后覆盖，顺序反了会静默拿到旧文本。
2. **`_Name_` 后缀是出场角色表（`cast`），不是逐行说话人**：3.2.0 实测 9438 个带名场景中 9419 个序号为 1..k 连续、9338 个互不重复、7988 个名字数少于台词行数。因此场景只输出 `cast`，行上不配说话人；`_Name_` 行也不进台词正文（第一版把一万多个名字当普通台词混进了正文）。
3. **章节解析不能用 `\w`**：`\w` 含下划线，会把 `Main_Chat_Chapter00` 拆错（影响 12 305 条主线聊天）；改用 `[A-Za-z0-9]*`。
4. **槽位保留原样序号串，不按数值归一**：同一场景中 `_01` 与 `_1` 是两条不同台词（3.2.0 实测 219 组，183 组文本不同）。按数值归一曾导致静默丢行且随 `set` 遍历顺序不确定。现按原样串区分、按数值再按位数确定性排序，输出 `slot` 仍为数值（同场景可重复，**唯一标识一行请用 `key`**，冲突数记 `slot_padding_collisions`）。

> **上游两点现实制约**：托管在个人 Gitea（`git.mero.moe`，GitHub 仓已封，HTTP API 需浏览器 UA，存活阈值 30 天）；语言码为 `JA`/`KO`（不同于原神/星铁的 `JP`/`KR`），简体中文无语言后缀。

---

## 流水线

运行时目录均位于仓库根的 `upstream/zzz/`、`build/zzz/`、`corpus/zzz/`：

```text
 snapshot (唯一联网) ──→ upstream/{TextMap,FileCfg} + build/snapshot.json
         ↓
 index ──────────────→ build/index/{scenes,quests,messages,loose}.jsonl + build/unparsed.jsonl
         ↓
 emit ───────────────→ corpus/{scenes,quests,messages,loose,terms}_{chs,en,ja}.jsonl.zst
                       + report.json + manifest.json
```

无独立 `assemble` 阶段（中间层已是「场景 + 文本 key」）；`emit` 同一次遍历写出各语种保证逐行对齐，缺文本写 `null` 并区分上游缺译与上游无此条。不 import `genshin` 代码，仅复用其「锚点推断 + 否决规则 + 缺译分离」方法论与 `gametext.core`。

| 模块（`src/gametext/zzz/`） | 职责 |
| --- | --- |
| `__init__.py` / `textmap.py` | `Upstream` 配置；先主表后 `Overwrite` 装载 TextMap |
| `keys.py` | TextMap key 切分（类别 / 章节 / 场景 / 序号 / 出场角色表） |
| `filecfg.py` / `tables.py` | 四条推断原语；Perform / Quest / Message 锚点推断与桥表扫描 |
| `index.py` / `emit.py` | 场景、任务、短信、散条目中间层与多语种展开 |
| `contract.py` / `report.py` | 内容契约声明、完整性校验与报告 |

---

## 调研与核验记录（按需查阅）

### 交叉校验

绝区零无独立全量第二来源（社区镜像多同源 `ZenlessData`，HuggingFace 无语音台词集），外部校验采用英文玩家维基 `zenless-zone-zero.fandom.com`（`uv run python tools/zzz/crosscheck.py`，回答不了"有没有漏"）：

| 检查项 | 结果 | 结论 |
| --- | --- | --- |
| 委托名 vs 维基 Commissions | **1540 / 1580（97.5%）** | 未命中的 40 条含 9 条类型索引页、31 条限时/探索条目，证明任务名未整批漏提 |
| 角色名 vs 维基 Agents | **58 / 62（93.5%）** | 3 条为维基全名 vs 对话称呼，1 条（`Corin`）属已知未纳入 key 形态（旧逐行 speaker 口径跑，仅证名字表本身） |
| 场景类别 vs FileCfg 资源路径 | **99.69%**（20 633 场景） | 上游内部另一条命名路径（不是独立来源），与之对得上，确认 key 切分无误 |

### 记录在案，不做

| 项 | 规模 | 不做原因 |
| --- | --- | --- |
| `CommonDialogue_*` 日常问候 | 50 条 | 被 3885 个对象复用但全库仅 50 条，不值单开管线 |
| 场景 → 任务更高覆盖 | 409 / 20 647 | 三条路径均查证不通，触发关系在缺失脚本中 |
| GalGame / Chat 分支 | — | `Data/ScriptConfig/` 不在上游仓库 |
| 大小写冲突文件"修复" | 21 组（3.2.0 `e223d18a17`）/ 1 组（3.2.0 `1277ebca4b`、3.3.0 `350db42335`） | 挑一边留属于取舍而非修复，现策略为检测并上报 |
