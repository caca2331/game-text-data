# 文档地图

公开文档每份一行：主题和状态。状态的含义：

| 状态 | 含义 |
| --- | --- |
| 规范 | 现行行为契约、使用说明与开发规矩，改行为前先读 |
| 含实测 | 带上游结构实测读数，数字随游戏版本更新 |

单份文档的现状以它自己开头的说明为准。agent 按任务找入口看 [AGENTS.md](https://github.com/caca2331/game-text-data/blob/main/AGENTS.md)。

计划与核验报告是维护者的过程记录，不在公开仓库里；需要的结论已经写进正文。

## 使用手册（面向使用者）

| 文档 | 主题 | 状态 |
| --- | --- | --- |
| [manual/README.md](manual/README.md) | 使用手册首页：按目标选路线、两级目录与各游戏入口 | 规范 |
| [manual/quickstart/install.md](manual/quickstart/install.md) | 第一级·快速上手：系统要求、安装 Git 与 uv、克隆仓库 | 规范 |
| [manual/quickstart/first-run.md](manual/quickstart/first-run.md) | 第一级·快速上手：第一次跑通（提取语料、自检与打包 zip） | 规范 |
| [manual/quickstart/workflows.md](manual/quickstart/workflows.md) | 第一级·快速上手：三种常见用法（给 FlowOCR 打包 / 复现历史版本 / 读取 JSONL） | 规范 |
| [manual/guide/games.md](manual/guide/games.md) | 第二级·完整指南：支持的游戏横向对比、表清单与通用数据约定 | 规范 |
| [manual/guide/bundle.md](manual/guide/bundle.md) | 第二级·完整指南：产物包 `gtd-bundle/1`、指纹核对、复现历史版本与契约版本 | 规范 |
| [manual/guide/options.md](manual/guide/options.md) | 第二级·完整指南：子命令、三款游戏可用语种、`--compress`、磁盘占用与 `--purge` | 规范 · 含实测 |
| [manual/guide/faq.md](manual/guide/faq.md) | 第二级·完整指南：常见问题与排错 | 规范 |

## 各游戏语料说明（面向使用者与下游）

| 文档 | 主题 | 状态 |
| --- | --- | --- |
| [genshin/README.md](genshin/README.md) | 原神：当前版本现状、快速开始与复现 7.2.0 打包命令 | 规范 · 含实测 |
| [genshin/manual.md](genshin/manual.md) | 原神语料详解：任务、语音字幕、短名词、称谓、阅读面板长文本 | 规范 · 含实测 |
| [starrail/README.md](starrail/README.md) | 崩坏：星穹铁道：当前版本现状与快速开始 | 规范 · 含实测 |
| [starrail/manual.md](starrail/manual.md) | 崩坏：星穹铁道语料详解：事件流、全量台词、任务外对话、短信、配音、过场字幕与书籍 | 规范 · 含实测 |
| [zzz/README.md](zzz/README.md) | 绝区零：当前版本现状与快速开始 | 规范 · 含实测 |
| [zzz/manual.md](zzz/manual.md) | 绝区零语料详解：剧情场景、任务、短信分支、散条目与短名词 | 规范 · 含实测 |

## 常用开发文档（架构与开发指南）

| 文档 | 主题 | 状态 |
| --- | --- | --- |
| [dev-guide.md](dev-guide.md) | 全仓库开发指南：上游快照机制、worktree 槽、跨版本回归、发布与文档检查 | 规范 |
| [architecture.md](architecture.md) | 全仓库架构说明：设计取向、`core` 与游戏模块、JSONL+zstd、`gtd-bundle/1` 与内容契约 | 规范 · 含实测 |
| [genshin/architecture.md](genshin/architecture.md) | 原神解析架构：结构推断、两道否决、配音与阅读面板、报告校验 | 规范 · 含实测 |
| [genshin/dev-guide.md](genshin/dev-guide.md) | 原神开发指南：常用命令、改代码检查清单、版本更新与上游迁移 | 规范 |
| [starrail/architecture.md](starrail/architecture.md) | 崩坏：星穹铁道解析架构：对话链路、上游陷阱、覆盖率边界与模块结构 | 规范 · 含实测 |
| [starrail/dev-guide.md](starrail/dev-guide.md) | 崩坏：星穹铁道开发指南：常用命令、改代码检查清单与版本更新 | 规范 |
| [zzz/architecture.md](zzz/architecture.md) | 绝区零解析架构：双源分工、FileCfg 推断、上游边界与已踩陷阱 | 规范 · 含实测 |
| [zzz/dev-guide.md](zzz/dev-guide.md) | 绝区零开发指南：常用命令、改代码检查清单、确定性验证与快照完整性 | 规范 |

## 实测附录与历史记录（按需查阅）

| 文档 | 主题 | 状态 |
| --- | --- | --- |
| [dev-records.md](dev-records.md) | 全仓库历史记录与调研台账：2026-09 三款跨版本回归实测、自解包备选路线 | 含实测 |
| [genshin/data-source.md](genshin/data-source.md) | 原神上游实测附录：目录结构、字段样本、质量数字与陷阱清单 | 含实测 |
| [starrail/data-source.md](starrail/data-source.md) | 崩坏：星穹铁道上游实测附录：目录结构、对话链路与待核实清单 | 含实测 |
| [zzz/data-source.md](zzz/data-source.md) | 绝区零上游实测附录：key 形态、Overwrite 语义与 FileCfg 身份 | 含实测 |
