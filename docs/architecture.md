# 架构说明

全仓库的设计取向、代码结构、产物格式、产物包协议与内容契约。各款游戏解析细节见 `docs/<游戏>/architecture.md`；面向使用者的安装、打包与排错见[使用手册](manual/README.md)。

---

## 设计取向

核心原则是**离线数据源优先于网页爬虫**（仅在完全没有离线源时才考虑抓站，且必须落原始响应）：

- **完整快照**：解包仓库是全集，不存在"漏爬"概念。
- **天然多语言对齐**：各语种从同一条记录的同一个 key 取值，避免分语言抓站导致的静默缺口。
- **增量更新成本低**：版本更新退化为 `git pull` + 本地重跑。
- **获取与解析分离**：快照落盘后，解析随时可离线重跑，改 parser 永不触发重新下载。

实战中总结出的四条工程原则：

1. **混淆字段名认结构不认名，同时防"成功解析出垃圾"**：原神抽查 6.3.0–7.1.0 的六个版本，混淆键名无一重合；推断越强越需要否决规则，否则报告全绿但产出垃圾。
2. **主动做上游存活检测**：原神原仓库曾因超限弃用只留一行 README 迁移说明，每款游戏都检查 README 迁移标记与数据提交年龄。
3. **核实多张 TextMap 的合并语义**：原神 `plain`/`Medium` 是不相交并集，星铁 `TextMapMain` 完全冗余，绝区零 `Overwrite` 是覆盖层——搞错语义会静默丢文本或拿旧文本。
4. **阈值判据并联不同量纲并做跨版本回归**：单靠比率门槛容易被版本变化击穿（如绝区零桥表命中率从 0.32 降到 0.20），应并联绝对数并定期用旧版快照回归（见[跨版本回归](dev-guide.md#跨版本回归)）。

### 三款数据的形态差异

同一作者维护的三份上游形态完全不同，这是**协议进 `core`、解析层各写各的**的实证依据：

| 维度 | 原神（`genshin`） | 崩铁（`starrail`） | 绝区零（`zzz`） |
| --- | --- | --- | --- |
| 顶层目录 | `BinOutput` / `ExcelBinOutput` / `TextMap` | `Config` / `ExcelOutput` / `Story` / `TextMap` | `Data` / `FileCfg` / `TextMap` |
| 字段名 | 混淆，逐版本全变 | **明文**，带 `$type` | 混淆 |
| 文件名 | 明文目录 | 明文 | 大多明文（1499/1721），222 个 hash |
| TextMap key | 32 位数字 hash | 64 位数字 hash | **明文路径字符串** |
| 核心解析手段 | 约 510 行结构推断 | 直接按明文字段解析 | TextMap 直接抽正文 + 命中明文 key 反推 `FileCfg` |

---

## 代码结构：core 与游戏模块

单一 Python 包 `gametext`（`src/gametext/`）。**边界规则**：游戏模块之间互不 import，只依赖 `core`；`core` 不 import 游戏模块，CLI 按名称动态加载 `gametext.<游戏>.GAME`。

| `core` 提供的机制 | 游戏模块提供的配置与实现 |
| --- | --- |
| `snapshot`：稀疏浅克隆、增量取数、purge、origin 校验与重建、加深历史、完整性检查、存活检测 | `__init__.py` 的 `Upstream`：仓库与分支、sparse 目录、TextMap 规则、版本正则、存活阈值、`own_repos` / `legacy_repos` |
| `contract`：声明式字段校验、逐行检查、分布摘要与偏移对比 | `contract.py`：各表字段声明与主版本 |
| `bundle`：清单、确定性 zip 打包、`release`、指纹表与分布基线 | 游戏名、标题、产物表清单 |
| `report`：提取代码版本（`extractor`）、契约结果入报、缺文本计数对比 | `report.py`：游戏特有判据、阈值与摘要 |
| `cli`：统一参数与阶段调度；`jsonl`：透明读写 `.jsonl`/`.jsonl.zst` | 各解析阶段（`genshin`/`starrail` 有 `assemble`，`zzz` 无）与 `emit` |

- **origin 重建判定**：读不到 origin、命中 `legacy_repos`，或 `own_repos` 非空且均不匹配时重建快照，其余接受。原神 `own_repos` 为空，仅在 `legacy_repos` 列出旧仓与 GitHub 镜像（其 `master` 为旧仓残留）。
- **`extractor.dirty` 范围**：只检查会影响当前游戏产出的路径（`core/`、该游戏模块、`paths.py`、`__init__.py`、`pyproject.toml`、`uv.lock`），别的游戏有改动不算脏。
- **路径解析**：所有运行时路径统一经 `gametext.paths` 相对当前 checkout 根解析。
- **依赖只有两个**：`orjson`（TextMap 单文件 20–25 MB、多语种反复装载，标准库 `json` 慢一个量级）与 `zstandard`。

---

## 产物格式：JSONL + zstd

```bash
uv run gametext zzz all --compress zstd   # 默认（*.jsonl.zst）
uv run gametext zzz all --compress none   # 原始 *.jsonl
```

产物为 UTF-8 JSONL（一行一个 JSON 对象，中文不转义）。下表是 2026-09 选定压缩方案时的实测（当时表比现在少；现在的体积见[使用手册·磁盘占用](manual/guide/options.md#磁盘占用)）：

| 游戏 | 四语未压缩 | 三语 + zstd（level 3） |
| --- | ---: | ---: |
| `genshin` | 391 MB | **41 MB** |
| `starrail` | 234 MB | **21 MB** |
| `zzz` | 227 MB | **28 MB** |
| **合计** | **852 MB** | **90 MB** |

三项实测取舍：
- **zstd level 3**：851 MB → 118 MB（14%）；`-1` 为 16%，`-9` 为 12% 但慢四倍，`gzip -1` 更大更慢。
- **语料目录逐文件压缩**：整包 `tar.zst` 反而大 0.22%（tar 头开销抵消上下文收益），逐文件压缩保留按语种随机访问；对外搬运另走[产物包协议](#产物包协议gtd-bundle1)。
- **读端透明且自动清旧**：读端统一走 `gametext.core.jsonl.open_read`（优先 `.zst` 再找 `.jsonl`）；切换压缩形态时会删掉另一种后缀旧产物，防止下游误读旧文件。

---

## 产物包协议（gtd-bundle/1）

语料不公开分发，私下传递时通过 `bundle` / `release` 将 `corpus/<游戏>/` 打成自描述单文件 zip 放进根 `out/`（文件名 `<游戏>-<版本>-<指纹前12位>.zip`），协议为 `gtd-bundle/1`（实现在 `gametext.core.bundle`）。

### 清单 `manifest.json` 关键字段

`emit` 结束自动写出清单，`manifest` 子命令只从现有语料重算（不碰上游）：

| 字段 | 说明 |
| --- | --- |
| `schema` / `game` / `title` | 固定 `gtd-bundle/1`、游戏代号、多语标题 |
| `fingerprint` / `rev` | 内容指纹与提取行为版本（见[指纹表与 rev](#指纹表与-rev)） |
| `upstream` | `repo`、`commit`、`commit_date`、`version`、`version_subject`、`integrity_checked` |
| `extractor` | `subproject`（= 游戏名，有意保留键名供 FlowOCR 抄入出处记录）、`git_head`、`dirty` |
| `langs` / `base_lang` | BCP-47 → 文件后缀映射（文件名保留上游 `jp`/`ja` 命名）、基准语种 |
| `tables` | 各表行数与[内容契约](#内容契约)版本（如 `{"rows": 12703, "contract": "genshin.reminders/1"}`） |
| `files` | 语料目录除清单外的全部文件，含存储字节 `sha256` 与解压后 `content_sha256` |

### 哈希、指纹与打包约束

- **双哈希**：`sha256` 校验存储字节传输完整性；`content_sha256` 按解压后 JSONL 算内容身份。
- **指纹公式**：对按 `(table, lang)` 排序的 `"<table>\t<lang>\t<content_sha256>\n"` 串接求 `sha256`。换压缩档位、改文件名、`report.json` 多条告警都不改变指纹。
- **生成时校验**：校验各语种行数一致、与 `report.json` 计数一致；发现目录里有未知文件或残留旧语种即拒绝出清单。
- **确定性打包**：包内目录为 `<game>/`（含清单、`report.json`、数据文件与版权声明 `NOTICE.txt`），成员不二次压缩，排序/时间戳/属性固定——同一语料两次打包逐字节一致；打新包自动删同游戏旧包。
- **校验边界**：包内哈希只防拷坏与版本错位，确认是否为维护者正式发布版本须核对[指纹表](#指纹表与-rev)。

### 指纹表与 `rev`

`releases/<游戏>/fingerprints.tsv`（追踪并随公开仓库发布）记录每次正式发布的语料：`rev`、上游版本、上游 commit、语种（BCP-47 逗号分隔）、完整指纹、发布日期、说明。

| 维度 | 指纹已登记在表里 | 指纹未登记（本地迭代） |
| --- | --- | --- |
| `rev` 格式 | 整数（如 `3`；只要指纹在表里，无论 `release` 还是用当前代码本地 `bundle` 复现均为整数） | `<上次发布 rev>+<指纹前8位>`（如 `3+0a1b2c3d`） |
| 登记进指纹表 | 是（由 `release` 写入） | 否 |
| 递增规则 | `release` 默认沿用上次 `rev`；提取行为改了、同一份上游上产出会不同才 `--bump --note "<原因>"`，只因换上游而产出不同不加 | 自动由指纹前缀区分 |

- **`rev` 标识提取行为版本而非代码版本**：改文档、重构、改报告字段不改产出，`rev` 不变（代码 commit 仍记在清单与报告中）。
- **防误发护栏与上游切换边界**：同一上游 commit + 同组语种 + 同 `rev` 已登记过不同指纹、提取代码有未提交改动、或语料非当前 `HEAD` 产出，均拒绝 `release`。**上游也换了的那次护栏判不出产出变没变**，由维护者判断是否需要 `--bump`，必要时拿旧上游重跑一次确认。
- **与契约版本各管各的**：`rev` 管"同一上游出同一份内容"，契约版本管"字段是什么意思"。只改契约、内容不变的两份包指纹相同，区别只在清单的 `contract`。
- 表中不记 zip 本身 `sha256`（仅换 commit 重打包会改 zip 哈希但不改内容指纹）。

### 内容契约

**内容契约**定义每张表各字段的类型、可空语义、取值域（封闭枚举 / 开放枚举 / 自由）与表级不变量（各语种行数与逐行 `id` 一致、`id` 唯一性）。

- **唯一权威来源**：各游戏模块的 `contract.py`，机制在 `gametext.core.contract`；文档不另抄字段表。
- **逐行检查**：`emit` 写出前逐行校验。类型不符、非空字段出现 `null`、封闭枚举外的值、未声明键或缺键均为**硬失败**（拒绝出包）；开放枚举出现新值只告警。清单里的契约版本取自 `report.json` 实际检查记录，与当前代码不一致则不出清单。
- **版本规则**（`<游戏>.<表>/<主版本>`，无次版本；下游不认识主版本须拒绝）：

| 变更类型 | 主版本变化 |
| --- | --- |
| 删字段、改字段名/类型/含义、非空变可空、封闭枚举加值、表级不变量变化 | **主版本 +1**（写 `CHANGELOG.md` 并通知下游） |
| 新增可选字段、新增表、开放枚举出现新值 | 不变 |

- **分布偏移检测**：`emit` 按「表 × 语种」记录行数、嵌套列表元素数、null 率与枚举占比进 `report.json`；`release` 与追踪的 `releases/<游戏>/profile.json` 对比，任一 null 率或枚举占比变动 **> 5 个百分点**、行数/元素数相对变动 **> 10%**、或表/语种仅单边出现，均须 `--accept-drift "<原因>"` 才放行。本地 `all`/`bundle` 不做此对比。
- **缺文本计数变化对比**：三款查文本时把"没有 hash 字段"计成 `*_no_hash`（原神字段在、值为 0 的另计 `*_zero`，不在 `GAP_SUFFIXES` 对比里）、查不到计成 `*_unresolved`。对比 `per_lang` 中后缀为 `_unresolved`、`_no_hash`、`_absent_upstream`、`_untranslated`、`_missing` 的计数并附同类 `_lookups` 查询数，仅打印不判好坏、不拦流水线。执行两次：`emit` 末尾与上次 `report.json` 比（自查），`release` 时与 `profile.json` 的 `gaps` 基线比。

| 缺文本变化现象 | 常见原因与排查方向 |
| --- | --- |
| `*_unresolved` 归零且同类 `*_no_hash` 同步上涨 | 上游删掉了查不到文本的 hash 字段（如星铁 4.7.0 台词 `text_unresolved` 23→0、`text_no_hash` 114→137），缺口仍在、只是换了形态 |
| `*_unresolved` 下降、`*_no_hash` 不变、查询数不变（仅换上游） | 上游补上了缺失文本 |
| `*_unresolved` 下降、`*_no_hash` 不变、查询数下降（仅改代码） | 解析代码可能丢了行，优先排查 |
| 跨版本升级（新内容使查询数上涨） | `*_unresolved` 下降时分不清是补文本还是丢行，直接去上游核那几条 hash 还在不在 |

---

> 备选路线调研（若所有社区上游失效时的自解包链路评估，暂不实施）见[历史记录·备选路线：自己解包](dev-records.md#备选路线自己解包记录在案暂不实施)。
