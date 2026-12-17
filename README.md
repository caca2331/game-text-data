<div align="center">

# Game Text Data

**从社区解包数据离线提取游戏剧情、对话、短信与阅读长文本——多语言同源逐行对齐、自带契约校验与内容指纹，一键打包对接 FlowOCR。**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-GPL--3.0--or--later-2563eb)](LICENSE)
[![CI](https://github.com/caca2331/game-text-data/actions/workflows/ci.yml/badge.svg)](https://github.com/caca2331/game-text-data/actions/workflows/ci.yml)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-475569)](docs/manual/quickstart/install.md)

[快速上手](docs/manual/quickstart/install.md) ·
[使用手册](docs/manual/README.md) ·
[支持的游戏](docs/manual/guide/games.md) ·
[常见问题](docs/manual/guide/faq.md) ·
[更新日志](CHANGELOG.md)

</div>

---

## 为什么用 Game Text Data

把游戏剧情和台词整理成多语言语料时，网页爬虫容易漏页、丢分支，而且各语种分开抓取很难保证一一对应。Game Text Data 直接基于社区维护的离线解包仓库构建：

- **离线完整快照，不抓网页**：上游是完整的 git 快照，不存在"漏爬"；游戏更新后只需增量拉取再重跑。
- **多语言同源逐行对齐**：各语种从同一条上游记录的同一个 key 取值，默认中英日三语（可扩展到十余种语言），行数与逐行 `id` 严格一致。
- **认结构不认混淆字段名**：针对逐版本变化字段名的混淆数据，通过结构推断与否决规则定位字段，避免版本更新后"静默解析出垃圾"。
- **自带完整性报告与内容契约**：每次提取都会逐行校验字段类型与枚举值，输出缺文本统计和内容指纹，拒绝把坏数据打进包里。
- **单文件文本包直接对接 FlowOCR**：`bundle` 命令按 `gtd-bundle/1` 协议打包成自描述 zip，放进 FlowOCR 即可用于录像原文匹配。

## 工作流一览

<p align="center">
  <img src="docs/assets/pipeline-flow.svg" alt="Game Text Data 四阶段工作流" width="100%">
</p>

获取与解析完全分离：先把上游稀疏快照落盘，之后的解析、换压缩和打包全部在本地完成（只有新增语种需要再取一次数）。

## 支持的游戏

| 游戏 | 命令代号 | 上游数据源 | 现状 |
| --- | --- | --- | --- |
| [原神](docs/genshin/README.md) | `genshin` | [Dimbreath/animegamedata2](https://gitlab.com/Dimbreath/animegamedata2) | **已跑通**。当前 7.3.0，4572 个任务 / 36.6 万个对话节点 + 1.36 万条语音字幕链 + 6872 条阅读面板长文本，多语言逐行对齐（默认中英日） |
| [崩坏：星穹铁道](docs/starrail/README.md) | `starrail` | [Dimbreath/turnbasedgamedata](https://gitlab.com/Dimbreath/turnbasedgamedata) | **已跑通**。当前 4.7.0，2208 个任务 / 9.9 万个对话事件（含分支）+ 14 195 个任务外对话脚本 + 789 组短信 + 全量台词表 24.9 万句 + 946 条过场字幕 + 1144 卷书籍正文，多语言逐行对齐（默认中英日） |
| [绝区零](docs/zzz/README.md) | `zzz` | [dimbreath/ZenlessData](https://git.mero.moe/dimbreath/ZenlessData)（Gitea） | **已跑通**。当前 3.4.0，3.6 万个场景 / 26.1 万条台词 / 1.5 万个任务 / 997 组短信分支 + 15.0 万条散条目，多语言逐行对齐（默认中英日） |

每款游戏的产出表清单、字段取舍与横向对比见[支持的游戏与语料总览](docs/manual/guide/games.md)。

## 快速开始

### 1. 安装 Git 与 uv 并克隆仓库

先安装 `git` 和 [uv](https://docs.astral.sh/uv/)（Windows 可直接 `winget install Git.Git` 与 `winget install astral-sh.uv` 后重开终端），然后克隆仓库并同步依赖：

```bash
git clone https://github.com/caca2331/game-text-data.git
cd game-text-data
uv sync
```

> Linux / macOS 安装与详细环境要求见[安装与环境](docs/manual/quickstart/install.md)。

### 2. 提取语料并打包

把下面的 `genshin` 换成 `starrail` 或 `zzz` 即可提取对应游戏：

```bash
uv run gametext genshin all       # 首次稀疏克隆上游到 upstream/genshin/；语料出在 corpus/genshin/
uv run gametext genshin bundle    # 打成单文件文本包 out/genshin-<版本>-<指纹>.zip
```

接下来按你的目标选路线（都在[三种常见用法](docs/manual/quickstart/workflows.md)里）：

- **给 FlowOCR 做录像原文匹配** → 直接把 `out/*.zip` 放进 FlowOCR 数据目录的 `gametext/`，不用解压
- **复现某个已发布的历史版本包** → 查对应游戏的指纹表并用独立目录检出指定 commit，见[产物包与复现历史版本](docs/manual/guide/bundle.md)
- **直接导出 JSONL 语料自己分析** → 用 `--langs` 挑语种、`--compress none` 出未压缩 `.jsonl`，见[命令行、语种与磁盘管理](docs/manual/guide/options.md)

<details>
<summary>环境要求与磁盘占用</summary>

| 项目 | 说明 |
| --- | --- |
| 运行环境 | Windows 10 / 11、Linux、macOS；只需 `git` 和 `uv`（Python 3.12 由 `uv` 自动管理），无需 GPU |
| 磁盘占用 | 单款游戏 GB 级，大头是上游快照，压缩后的语料只有几十 MB；跑完后可加 `--purge git` 或 `--purge all` 释放快照空间，各款明细见[磁盘占用](docs/manual/guide/options.md#磁盘占用) |
| 首次速度 | Windows 首次拉完快照后第一遍解析会因 Defender 扫描数万小文件慢几分钟，第二遍起仅需几十秒 |

</details>

## 文档

手册分成两级——**快速上手**只讲最短路径，不堆参数；**完整指南**展开全部开放选项与排错。

| 板块 | 入口 | 适合什么时候看 |
| --- | --- | --- |
| **第一级 · 快速上手** | [安装与环境](docs/manual/quickstart/install.md) · [第一次跑通](docs/manual/quickstart/first-run.md) · [三种常见用法](docs/manual/quickstart/workflows.md) | 第一次接触，想用最少步骤跑出语料或文本包 |
| **第二级 · 完整指南** | [支持的游戏](docs/manual/guide/games.md) · [产物包与历史复现](docs/manual/guide/bundle.md) · [命令行与磁盘管理](docs/manual/guide/options.md) · [常见问题](docs/manual/guide/faq.md) | 需要多语种、核对指纹、复现旧版本、省磁盘或排错时 |
| **各游戏语料详解** | [原神](docs/genshin/manual.md) · [崩坏：星穹铁道](docs/starrail/manual.md) · [绝区零](docs/zzz/manual.md) | 想查看某款游戏具体包含哪些表、字段语义和边界时 |
| **开发文档** | [开发指南](docs/dev-guide.md) · [架构说明](docs/architecture.md) · [文档地图](docs/README.md) · [AGENTS.md](AGENTS.md) | 想了解内部原理、修改解析代码、更新上游或接入新游戏时 |

## 相关项目

- **[FlowOCR](https://github.com/caca2331/FlowOCR)**：把视频里出现过的所有文字带帧级时间戳读出来。它读取本仓库打出的文本包，将游戏录像里 OCR 识别到的对白替换成精准原文并附上官方译文（[产物包协议 `gtd-bundle/1`](docs/architecture.md#产物包协议gtd-bundle1) 是两边唯一的接口）。

## 问题与反馈

- 遇到提取报错、上游字段变动、报告告警或想建议支持新游戏，欢迎提交 [Issue](https://github.com/caca2331/game-text-data/issues)。
- 外部 Pull Request 请以 `main` 分支为目标。

## 许可

提取代码以 **[GPL-3.0-or-later](LICENSE)** 开源。

上游为社区解包数据，游戏文本的版权归原权利人所有；`upstream/`、`build/`、`corpus/`、`out/` 均不入库、不公开分发，产物包仅供个人研究时私下传递，包内的 `NOTICE.txt` 写明此条。

公开仓库只有 `main` 分支，由 `dev_tools/publish.py` 从开发分支生成，每次发布一个快照提交。
