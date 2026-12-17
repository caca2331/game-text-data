# 变更记录

写给使用本仓库代码或产物包的人：每条说用户看得见的变化，以及要不要做什么。

## 0.3.1（2026-12-16）

- **原神语料跟到 7.3.0**（`rev 3`），新增这一版的任务对话、语音字幕等游戏文本，表和字段不变。上游 7.3.0 把语音字幕（Reminder）和本地化（Localization）两张表的字段名混淆了，提取改按字段值的形状认；7.0.0、7.2.0 的快照上打出的包不变。
  使用原神 7.3.0 录像时请重新打包：上游还停在 7.3.0 时默认取数即可；之后要按[复现已登记的指定版本包](https://github.com/caca2331/game-text-data/blob/v0.3.1/docs/manual/quickstart/workflows.md#路线二复现已登记的指定版本包)钉住 7.3.0 的上游提交，默认三语应得 `genshin-7.3.0-fb08c9ea6d7b.zip`。旧版录像可保留与录像对应的旧包。
- **绝区零语料跟到 3.4.0**（`rev 1`），新增这一版的剧情、任务与短信，表和字段不变。3.4.0 新加的角色试玩任务表里有一个整列同值的字段，恰好等于支线场景「意外的真相」的 id，会把 86 个试玩任务都挂到这个场景上；现在九成以上取同一个值的字段不当引用，那个场景不再挂这些任务。
  英、日缺译变多（EN 89 → 544、JA 80 → 610 条）：上游 3.4.0 重排覆盖表时丢了 EN 458 / JA 532 条 3.3.0 还有的译文，不是提取的问题。
  使用绝区零 3.4.0 录像时请重新打包（同上，默认三语应得 `zzz-3.4.0-dd90d2f1190f.zip`）。
- **原神按字段名读的表，字段被改名时报错**：上游再把别的表的字段名混淆时，症状各表不同，最糟的是任务步骤的 `order` / `fail_cond` 整列静默变成 null，`all` 不报失败；现在记成非预期失败、流水线以硬失败结束，不会悄悄打出坏包。
- 星铁 4.7.0 的语料不变。`releases/<游戏>/fingerprints.tsv` 新记的语料：原神 7.3.0 `rev 3`、绝区零 3.4.0 `rev 1`。

## 0.3.0（2026-12-12）

- **星铁语料跟到 4.7.0**（先后登记 `rev 2`、`rev 3`）：新增 4.7.0 的任务、对话与短信，起名占位候选增 96 个并补上 4.6.0 时 TextMap 里还没有文本的 32 个候选（null 率 19.5% → 7.8%）；上游从 4.7.0 起删掉台词、任务、短信表里查不到文本的 hash 字段，缺口从 `*_unresolved` 转进 `*_no_hash`。原神 7.2.0 与绝区零 3.3.0 的语料不变。
- **星铁的包多两张表**（4.7.0 `rev 3`），其余六张表的内容不变（不读新表的下游不用改）：
  - 过场字幕 `cutscene_captions_*`（契约 `starrail.cutscene_captions/1`）：上游 `Config/CutSceneCaption/` 一段过场一行，`lines` 带每条字幕的起止秒数与文本，另记播放它的视频 / 过场。上游这个目录停在 4.0.0，之后的预渲染过场（4.7.0 时 138 个字幕文件）没有字幕可收。
  - 阅读面板长文本 `readables_*`（契约 `starrail.readables/1`）：和原神的 `readables_*` 同一种形状（`id`、`source`、`text`），现在收书籍正文（`LocalbookConfig`，一卷一行），已在台词或过场字幕里的不收。
  - 取数的 sparse 规则多了 `Config/CutSceneCaption/`：已有的快照要带取数跑一次 `snapshot`，或在快照里 `git sparse-checkout add /Config/CutSceneCaption/`
    （快照是 `--filter=blob:none` 的浅克隆，这个目录的 blob 不在本地时 git 会按需联网拉，约 130 KB），否则 `all --no-fetch` 的报告记一条未解析记录、以硬失败结束。
- **缺文本计数变化对比**：`emit` 结束时打印缺文本计数（`*_unresolved`、`*_no_hash`、`*_missing` 等）与上次产出的变化，`release` 时与上次发布的基线比（只打印，不改语料也不拦流水线）；原神与绝区零报告也同步单计没有 hash / key 的 `*_no_hash`。

## 0.2.1（2026-11-06）

- 原神语料跟到 7.2.0（rev 3），新增这一版的任务对话、语音字幕等游戏文本。表和字段不变，语音字幕 `style` 多了战斗喊话、线索破译等取值。
  使用原神 7.2.0 录像时请按[打包说明](https://github.com/caca2331/game-text-data/blob/v0.2.1/docs/genshin/README.md#打包原神-720)重新打包；使用旧版录像可保留与录像对应的旧包。星铁 4.6.0 和绝区零 3.3.0 的语料不变。

## 0.2.0（2026-10-24）

- 原神任务对话的配音标记 `dialog[].voice` 不再一律 `unknown`：按上游 `BinOutput/Voice/` 的事件映射补标，命中的（7.1.0 约 46% 的对话行）为 `voiced`，
  其余仍是 `unknown`（没映射不等于没配音）；语音字幕 `reminders_*` 的 `voice` 也先看这份映射，再看 `hasAudio`。字段和值域不变。
  取数的 sparse 规则多了 `BinOutput/Voice/`：已有的快照要带取数跑一次 `snapshot`，否则 `all` 报非预期失败。

- 原神的包多一张称谓表 `pronouns_*`（契约 `genshin.pronouns/1`）：台词里 `{PLAYERAVATAR#SEXPRO[…]}` / `{MATEAVATAR#SEXPRO[…]}` 引用的键 → 文本
  （称谓和日文的句尾），方括号里第一个键是那个角色为男时用的。其余三张表的内容不变；不读这张表的下游不用改。

- 原神的包多一张阅读面板长文本表 `readables_*`（契约 `genshin.readables/1`）：上游 `Readable/` 目录的书籍、武器 / 圣遗物故事、
  信件正文，加邮箱信件、教程说明页、活动来信、角色故事的正文，一行一篇全文（`id`、`source`、`text`），已在任务对话或语音字幕里的不收。
  其余表的内容不变。取数的 sparse 规则多了 `Readable/<语种>/`：已有的快照要带取数跑一次 `snapshot` 才有这个目录（约 22 MB），只 `--no-fetch` 会报非预期失败。

- 星铁的包多一张 `textjoins_*`（契约 `starrail.textjoins/1`）：台词里 `{TEXTJOIN#n}`（玩家给宠物、飞船、社团起的名字）的候选与默认项。其余五张表的内容不变。

- 绝区零的上游跟到 3.3.0，表和字段不变。

- `releases/<游戏>/fingerprints.tsv` 新记的语料：原神 7.1.0 `rev` 3（含上面三项）、星铁 4.6.0 `rev` 2（含 `textjoins`）、绝区零 3.3.0 `rev` 1。

## 0.1.0（2026-10-03，首次公开）

- 原神 7.1.0、崩坏：星穹铁道 4.6.0、绝区零 3.2.0 的提取代码，合在一个 Python 包 `gametext` 里：在仓库根 `uv run gametext <游戏> <阶段>`，依赖由根 `pyproject.toml` 管；GPL-3.0-or-later。
- 产物包协议 `gtd-bundle/1`：每款游戏一个自描述的 zip（清单、哈希、内容指纹），见 [docs/architecture.md](https://github.com/caca2331/game-text-data/blob/v0.1.0/docs/architecture.md#产物包协议gtd-bundle1)。
- 产物包清单的 `tables.<表>.contract`（如 `genshin.reminders/1`）记每张表的[内容契约](https://github.com/caca2331/game-text-data/blob/v0.1.0/docs/architecture.md#内容契约)版本：字段的类型、能否为 null、取值写在各游戏模块的 `contract.py` 里，产出方逐行检查，违反就不出包。下游应核对自己要求的契约主版本。
- `releases/<游戏>/fingerprints.tsv` 记发布过的语料：三款都是 `rev` 1，含对白表与短名词表 `terms_*`（FlowOCR 查名牌译名用）。
