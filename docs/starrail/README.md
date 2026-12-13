# 崩坏：星穹铁道（starrail）

从社区解包的游戏数据里离线提取崩铁的任务元数据与对话，输出多语言逐行对齐的 JSONL 语料。

## 现状

**流水线已跑通。** 实测结论见 [data-source.md](data-source.md)。

| 项 | 值 |
| --- | --- |
| 上游 | [`gitlab.com/Dimbreath/turnbasedgamedata`](https://gitlab.com/Dimbreath/turnbasedgamedata)（分支 `main`） |
| 当前快照 | `2c8a218502`，版本 4.7.0，约 1.1 GB（工作区 0.88 + `.git` 0.21） |
| 上游活跃度 | **很高**，几天一次提交（4.7.0 在 2026-11-10 至 11-19 之间提交了六次） |
| 任务 | 各语种 **2208** 个任务、**99 402** 个对话事件（含 34 430 个分支选项）；4.7.0 新增 24 个任务，15 个已有对话；其余 9 个暂无对话：两个新主线任务（1054707、1054708）上游只导出了 `MissionInfo`、还没有对话脚本，7 个支线连任务名和步骤都还没有 |
| 任务外对话 | **14 195** 个脚本 / **115 228** 个事件；4200 个带地点名，638 个带交互标题（含任务根目录下 682 个归不了属的活动/教程目录） |
| 短信 | **789** 组 / **14 010** 条 / **1183** 处分支，联系人 316 |
| 台词覆盖 | **67.6%**（168 127 / 248 808）被脚本引用；**全部 248 808 句**另见全量台词表 |
| 台词未解析率 | **0**（各语种一致）。这不说明没有缺口：4.7.0 起上游把台词、任务、短信表里查不到文本的 hash 字段整个删掉，4.6.0 时查不到的 23 处台词转进了报告里的 `text_no_hash`（114 → 137），任务步骤的 1149 处同样转进 `step_no_hash`；缺文本要看各项 `*_no_hash`，见[改代码之后](dev-guide.md#改代码之后) |
| 短名词 | **124 306** 条（TextMap 里 CHS ≤16 字的名词形短串，见[短名词](manual.md#短名词-terms_)） |
| 玩家起名的占位 | **203** 个 `{TEXTJOIN#n}` 的候选与默认项（`TextJoinConfig` / `TextJoinItem`，见[玩家起名的占位](manual.md#玩家起名的占位-textjoins_)） |
| 过场字幕 | **173** 段过场 / **946** 条字幕（`Config/CutSceneCaption/`）；10 条各语种都查不到文本；上游这个目录停在 4.0.0，视频引用的字幕文件有 138 个不在仓库里，见[过场字幕](manual.md#过场字幕-cutscene_captions_) |
| 阅读面板长文本 | **1144** 卷书籍正文（`LocalbookConfig`，849 个系列），见[阅读面板长文本](manual.md#阅读面板长文本-readables_) |

## 快速开始

在仓库根运行：

```bash
uv sync
uv run gametext starrail all              # 全流程，首次会克隆上游（约 1.1 GB）
uv run gametext starrail all --no-fetch   # 用现有快照重跑，约 25 秒
uv run python tools/starrail/p0_probe.py           # 上游结构诊断
```

产出与字段说明见 [manual.md](manual.md)；打成单文件包对接 FlowOCR 或复现历史版本见[产物包、指纹核对与复现历史版本](../manual/guide/bundle.md)。

## 文档

| 文档 | 内容 |
| --- | --- |
| [manual.md](manual.md) | 产出的语料：事件流与分支、全量台词表、任务外对话、短信、配音标记、短名词、玩家起名的占位、过场字幕、阅读面板长文本、语种与压缩 |
| [architecture.md](architecture.md) | 为什么这样解析：上游的坑、流水线、覆盖率的边界、交叉校验、不做的事 |
| [dev-guide.md](dev-guide.md) | 改代码后怎么验、版本更新（跨版本回归的做法在根开发指南，历次实测在历史记录） |
| [data-source.md](data-source.md) | 上游实测结构、与原神的差异、对话链路、待核实清单 |

代码在 [`src/gametext/starrail/`](https://github.com/caca2331/game-text-data/tree/main/src/gametext/starrail)，必须保持的不变量在它旁边的 [AGENTS.md](https://github.com/caca2331/game-text-data/blob/main/src/gametext/starrail/AGENTS.md)。

许可与用途见根 [README](https://github.com/caca2331/game-text-data/blob/main/README.md#许可)。
