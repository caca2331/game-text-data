# 崩坏：星穹铁道架构说明

星铁解析层的设计原理、上游陷阱、覆盖率边界与模块结构。上游实测证据见 [data-source.md](data-source.md)，产出格式见 [manual.md](manual.md)。

---

## 明文结构与对话链路

星铁上游**没有字段名混淆**，且带 `$type` 明文类型标记，对话链路三跳全明文：

```text
Story/Mission/<MainMissionID>/Story*.json & Config/Level/...   剧情脚本（含 TalkSentenceID / TalkSentence_<id>）
      ↓
ExcelOutput/TalkSentenceConfig.json                            台词表（说话人 + 64 位文本 hash）
      ↓
TextMap/TextMap<LANG>[_0/_1].json                              多语种文本（收全分片；冗余的 TextMapMain<LANG> 也并入）
```

任务与剧情的归属直接由 `Story/Mission/`、`Story/Discussion/Mission/` 与 `Config/Level/Mission/` 三个来源的子目录名（即 `MainMissionID`）给出，无需反查引用路径。

---

## 上游的坑

均为实测踩坑（证据见 [data-source.md](data-source.md)）：

1. **`Config/Level` 是对话引用主体**：只扫 `Story/` 仅覆盖 6.57% 台词；加上 `Config/Level` 升至 65%（`Config/Level/Mission` 一处贡献 14 万条）。
2. **TextMap 分片必须枚举收全，`TextMapMain<L>` 冗余**：KR / RU / TH 拆成 `_0`/`_1`，只读 `_0` 会静默丢半数文本；`TextMapMain<L>` 仅 1118 条启动器 UI 文本且 key 全在主表。
3. **hash 是 64 位**：不要用 32 位类型截断。
4. **归属按目录名，子任务才用前缀**：台词归属按目录名走（`TalkSentenceID` 前缀仅覆盖 9.21%）；仅 `SubMission` 无 `MainMissionID` 字段，按 `SubMissionID` 前 7 位匹配（99.66%）。
5. **台词引用有两种形态**：除数字字段 `TalkSentenceID` 外，还有编码在自定义字符串里的 `TalkSentence_<数字>`（107 021 处，103 020 处命中台词表）；只认数字字段会让 29 922 个选项对话只剩玩家问、没有 NPC 答。
6. **扫对话来源不列白名单**：`Config/Level` 与 `Story` 下除任务目录外全部扫描，避免上游新增目录静默漏掉（第一版列白名单，覆盖率停在 51.2%；顶层未检出的 `Stages/` 实测引用 0 条）。
7. **任务根目录下归不了属的脚本也要写出**：目录名不是 `MainMissionID` 的活动/教程脚本（666 个目录 / 3.5 万句）作为任务外对话输出。第一版只记了台词 id、脚本没进产物，3.5 万句静默丢失而报告的覆盖率照样是 67.4%——"算进了被引用"不等于"进了产物"。

---

## 流水线

复用四阶段落盘架构（装配保留 hash、`emit` 展开保证多语对齐、区分上游缺译与解析失败、存活检测）；快照、CLI、产物包与契约机制由 `gametext.core` 提供：

| 模块（`src/gametext/starrail/`） | 职责与边界 |
| --- | --- |
| `__init__.py` | `Upstream` 配置与阶段接线 |
| `textmap.py` | 枚举收全分片装载 TextMap |
| `script.py` | LevelGraph 解析器（对话顺序与分支均靠它，禁止退回正则抽 id） |
| `index.py` | 全量台词索引、按目录归属任务、配音标记、悬空引用、过场字幕与书籍索引 |
| `assemble.py` | 装配中间层（文本保持 hash） |
| `emit.py` / `contract.py` / `report.py` | 多语种展开、内容契约声明、完整性校验与报告 |

---

## 覆盖率的边界

4.7.0 被脚本引用的台词占 67.6%（168 127 / 248 808），其中 106 961 条归属到 2208 个任务中的 1344 个。上游常先导出新任务元数据、后续版本再补 `Config/Level` 脚本（如 4.6.0 新增 18 个空脚本任务中 12 个在 4.7.0 补齐；4.7.0 新增两主线 `1054707`/`1054708` 目前仅有 `MissionInfo`）。

### 没人引用的台词

4.5.0 实测 `TalkSentenceConfig` 240 488 条中 78 424 条在全上游搜不到引用，定性为**上游边界**而非漏扫：

| 证据 | 结论 |
| --- | --- |
| 44.8% 语音类型为 `StoryNew`（已引用批仅 5.7%）；58% 带 `VoiceID` | 真实录制的过场演出配音台词，非废稿 |
| 92.5% 的 id 与某条已引用台词同前缀（去后 3 位） | 属于已有场景 |
| 驱动方式为 `PlayTimeline` → `.playable` | **`.playable` 时间轴文件不在上游仓库中**（性质与绝区零缺 `Data/ScriptConfig/` 相同） |

### 悬空引用

脚本引用了 `TalkSentenceConfig` 中不存在的 id（补回活动/教程目录后 6683 个 / 7170 次）。跨版本对照只做在先前数到的 3852 个（4214 次）上，补回活动/教程目录后多出来的 2831 个未做跨版本对照：退回 3.8.0 查这 3852 个 id 一个都不存在，且台词表只增不删（3.8.0→4.5.0 旧有新无 0 条），因此这批样本定性为**上游脚本引用了从未发布的废弃台词**（旁证：43% 的悬空 id 与真实台词共享场景前缀，就嵌在已拿到的场景里）。

明细写入 `build/starrail/index/dangling.json`，**不进 `unparsed.jsonl`**，避免把上游固有属性当解析失败。

---

## 与 genshin 的关系

**禁止 import `genshin` 代码**：星铁无字段名混淆，原神的结构推断完全用不上；两边仅共用 `gametext.core` 的协议与机制，借鉴的是工程做法（分阶段落盘、保 hash 到 `emit`、缺译与失败分离、存活检测）。

---

## 调研与核验记录（按需查阅）

### 交叉校验

星铁无按 id 全量对齐的第二来源（GitHub `StarRailData` 被封、`mrzjy/StarrailDialog` 停在 2.x），外部校验用 HuggingFace [`simon3000/starrail-voice`](https://huggingface.co/datasets/simon3000/starrail-voice)（按 `.wem` 索引、仅中文转录，验不了四语对齐与漏条）：

```bash
uv run python tools/starrail/crosscheck.py --samples 3000
```

抽 2589 条对比（命中句逐字一致，验证 TextMap 解引用无错接）：

| 指标 | 早先（仅数字引用、无任务外对话） | 补齐字符串引用与任务外对话后 |
| --- | ---: | ---: |
| 文本命中 | 891（34.4%） | **1180（45.6%）** |
| 命中者说话人一致 | 782/850（92.0%） | 1027/1138（90.2%，差异全为主角占位表示与短句碰撞） |

### 记录在案，不做

| 项 | 规模 | 不做原因 |
| --- | --- | --- |
| 任务外对话剩余 54.9% 补地点 | 4891 脚本 | 路径无 FloorID（`Rogue`/`NPCDialogue` 等），逐桶深挖收益不确定 |
| `interact_title` 解析为真名 | 767 条 | 上游存明文标签 `NPCName_Normal_Adele`，标签本身可读，解析需另找映射 |
| `MessageItemTextOverride` 条件求值 | 26 条 | 需实现条件求值器，短信取默认正文并记 `known_gaps` |
| 悬空引用逐条追源 | 6683 id | 先前 3852 个样本已定性为上游未发布台词（其余 2831 个未做跨版本对照），明细在 `dangling.json` |
