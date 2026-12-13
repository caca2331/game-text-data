# Game Text Data 使用手册

欢迎使用 Game Text Data。它能把原神、崩坏：星穹铁道、绝区零的社区解包数据，离线提取成结构化、多语言逐行对齐的 JSONL 语料，或打包成 [FlowOCR](https://github.com/caca2331/FlowOCR) 可直接读取的单文件文本包。

> **关于版权与分发**：本仓库只提供提取代码，不分发任何游戏文本和文本包。文本版权归原权利人所有，打出的包仅限个人研究使用，不得公开再分发。

> **从旧版升上来**（各版本变化见[更新日志](https://github.com/caca2331/game-text-data/blob/main/CHANGELOG.md)）：
> - 升级代码后，如果新增了上游 sparse 目录（如原神 0.2.0 起新增 `BinOutput/Voice/`、`Readable/<语种>/`；星铁 0.3.0 起新增 `Config/CutSceneCaption/`），已有快照需要带联网跑一次 `snapshot` 或 `all`，直接 `--no-fetch` 会报硬失败。

手册分成**两级**，按你现在的阶段直接挑着看就行：

- **第一次用？** 先看[第一级：快速上手](#第一级快速上手)，不堆参数，几步跑通。
- **已经跑通、想按需定制或排查问题？** 直接查[第二级：完整指南](#第二级完整指南)。
- **想看某款游戏具体包含哪些表和字段取舍？** 直接看[各游戏语料详解](#各游戏语料详解)。

---

## 你想做什么？

| 你的目标 | 需要准备什么 | 推荐阅读路线 |
| --- | --- | --- |
| **给 FlowOCR 生成游戏文本包** | Git、uv、能访问上游仓库的网络 | [安装与环境](quickstart/install.md) → [第一次跑通](quickstart/first-run.md) → [给 FlowOCR 生成文本包](quickstart/workflows.md#路线一给-flowocr-生成文本包) |
| **复现某个已发布的游戏版本包**（如匹配旧录像） | 对应版本的上游 commit（在指纹表里查） | [复现已登记的指定版本包](quickstart/workflows.md#路线二复现已登记的指定版本包) → [产物包与复现历史版本](guide/bundle.md) |
| **导出多语言 JSONL 语料自己分析** | Git、uv、Python（读 `.jsonl.zst` 时） | [安装与环境](quickstart/install.md) → [第一次跑通](quickstart/first-run.md) → [命令行、语种与磁盘管理](guide/options.md) → [支持的游戏与语料总览](guide/games.md) |

---

## 第一级：快速上手

只讲最短的跑通路径，不堆可选参数。

- [安装与环境](quickstart/install.md) — 系统要求、安装 Git 与 uv、克隆仓库。
- [第一次跑通](quickstart/first-run.md) — 挑一款游戏，走完拉取快照、提取语料、打包 zip。
- [三种常见用法](quickstart/workflows.md) — 给 FlowOCR 打包、复现历史发布版本、直接读取多语言 JSONL 语料。

## 第二级：完整指南

覆盖全部面向用户的开放功能与排错，按需查阅。

- [支持的游戏与语料总览](guide/games.md) — 原神、崩坏：星穹铁道、绝区零横向对比、表清单与通用数据约定。
- [产物包、指纹核对与复现历史版本](guide/bundle.md) — `bundle` 打包、接入 FlowOCR、核对指纹表与 `rev`、复现指定历史版本、内容契约版本。
- [命令行选项、语种、压缩与磁盘管理](guide/options.md) — 全部子命令、三款游戏可用语种列表与代码差异、zstd 压缩、`--no-fetch` 与 `--purge` 省磁盘。
- [常见问题与排错](guide/faq.md) — 按常见报错和现象快速定位解决办法。

## 各游戏语料详解

每款游戏的现状数字、各表来历与字段取舍分别记在各自目录下：

- **原神（`genshin`）**：[现状与快速开始](../genshin/README.md) · [语料详解](../genshin/manual.md)
- **崩坏：星穹铁道（`starrail`）**：[现状与快速开始](../starrail/README.md) · [语料详解](../starrail/manual.md)
- **绝区零（`zzz`）**：[现状与快速开始](../zzz/README.md) · [语料详解](../zzz/manual.md)

---

> 想了解内部架构、修改解析代码、更新上游版本或接入新游戏，请看[开发指南](../dev-guide.md)与[架构说明](../architecture.md)。
