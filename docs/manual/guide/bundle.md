# 产物包、指纹核对与复现历史版本

提取完语料后，可以把整个语料目录打成一个自描述的单文件 `.zip` 产物包（协议 `gtd-bundle/1`），方便交给 [FlowOCR](https://github.com/caca2331/FlowOCR) 读取或个人备份。

> **版权与使用边界**：产物包包含游戏文本，版权归原权利人所有。本仓库从不公开分发语料或产物包；自行打包的 zip 仅限个人研究使用或私下传递，不得公开再分发（包内自带 `NOTICE.txt` 写明此条）。

---

## 1. 打包并接入 FlowOCR

在仓库根目录执行提取与打包（把 `genshin` 换成 `starrail` 或 `zzz` 对应另外两款游戏）：

```bash
uv run gametext genshin all
uv run gametext genshin bundle
```

打包结果写在仓库根的 `out/` 目录，文件名形如：

```text
out/genshin-7.2.0-c95edd4bc412.zip
```

- 包内目录结构为 `<游戏名>/`，包含 `manifest.json`（清单与哈希）、`report.json`（完整性报告）、各表数据文件（`.jsonl.zst` 或 `.jsonl`）和 `NOTICE.txt`。
- 同一份语料两次打包逐字节完全相同；打新包时会自动删掉 `out/` 里同一款游戏的旧包。
- 给 FlowOCR 使用时，把 `.zip` 直接放进 FlowOCR 数据目录的 `gametext/` 即可，**不用解压**。同一款游戏只保留要用的一个版本。

> 如果已经跑过 `all`，只想从现有的 `corpus/<游戏>/` 重算清单或重新打包，可以单独跑 `uv run gametext <游戏> manifest` 或 `uv run gametext <游戏> bundle`，不会联网也不会重跑解析。

---

## 2. 核对指纹与 `rev`

`corpus/<游戏>/manifest.json`（也在 zip 包内）记录了这份语料的完整身份：

- **`fingerprint`**（内容指纹）：只由所有数据表解压后的内容哈希 `content_sha256` 算出。换压缩方式（`zstd` / `none`）、改文件名或报告多了一条警告，都不会改变内容指纹。它用来回答"两份包是不是同一份语料"。
- **`rev`**（提取行为版本）：
  - 只要内容指纹已在打包时那份代码的指纹表 `fingerprints.tsv` 里登记过（无论是维护者 `release` 还是你在本地按指定版本 `bundle` 复现），清单里的 `rev` 都是对应的整数（如 `3`）。
  - 内容指纹未在指纹表里登记过（如新上游提交或本地改动），`rev` 会标成 `3+0a1b2c3d`（上次登记的 `rev` + 指纹前 8 位）。

包自带的文件 `sha256` 只证明"文件没拷坏、包和它自己的清单一致"。如果想确认手上的包**和仓库登记的某次发布一模一样**，对比 `manifest.json` 里的 `fingerprint` 和对应游戏的指纹表即可：

- [原神指纹表 `releases/genshin/fingerprints.tsv`](https://github.com/caca2331/game-text-data/blob/main/releases/genshin/fingerprints.tsv)
- [崩坏：星穹铁道指纹表 `releases/starrail/fingerprints.tsv`](https://github.com/caca2331/game-text-data/blob/main/releases/starrail/fingerprints.tsv)
- [绝区零指纹表 `releases/zzz/fingerprints.tsv`](https://github.com/caca2331/game-text-data/blob/main/releases/zzz/fingerprints.tsv)

---

## 3. 复现指定历史版本

当你要处理的游戏录像对应的是**旧版游戏**（不是上游当前最新提交），可以按指纹表里的记录复现该版本的包，同时不覆盖默认目录里的最新版本。

### 通用步骤

1. 在上面对应的 `fingerprints.tsv` 中找到目标版本那一行，记下 `upstream_commit`、`langs` 和 `fingerprint`。
2. 看目标行的 `rev` 与当前代码的 `rev`（当前指纹表里这款游戏最大的 `rev`）是否相同：相同就先用当前代码；不同就要换旧代码——在 [GitHub Releases](https://github.com/caca2331/game-text-data/releases) 的发布标签里找一个那时指纹表里这款游戏最大 `rev` 正好等于目标的（`git show <标签>:releases/<游戏>/fingerprints.tsv` 可查），检出它（如 `git checkout v0.2.1`）。没有这样的标签时，那一版在公开仓库里复现不了。做完要回到最新代码：`git switch main`。
3. 使用独立的 `--upstream`、`--build`、`--out`、`--bundle-dir` 目录拉取快照、切到目标 `upstream_commit`，再离线提取并打包。

### 示例：复现原神 7.2.0（rev 3）

```bash
# 1. 拉取快照到独立目录
uv run gametext genshin snapshot --upstream upstream/genshin-7.2.0 --build build/genshin-7.2.0

# 2. 切到指纹表登记的上游 commit
git -C upstream/genshin-7.2.0 switch --detach d54f6f0d423ded9d055bb740a3e5f3aa8f2667f1

# 3. 离线提取语料（不联网）
uv run gametext genshin all --no-fetch --upstream upstream/genshin-7.2.0 --build build/genshin-7.2.0 --out corpus/genshin-7.2.0

# 4. 打包到独立输出目录
uv run gametext genshin bundle --out corpus/genshin-7.2.0 --bundle-dir out/genshin-7.2.0
```

默认中英日三语会生成 `out/genshin-7.2.0/genshin-7.2.0-c95edd4bc412.zip`，指纹前 12 位 `c95edd4bc412` 与指纹表 7.2.0 那一行一致。**判断复现成功只看这一点**：清单里的 `fingerprint` 与 `main` 上指纹表那一行相同。`rev` 不作数：它查的是检出的那份代码里的指纹表，在旧标签下、而目标行是之后才登记的，成功复现也会显示带 `+` 的 `rev`。指纹不同就是代码版本不对（例如 `main` 上有还没登记新 `rev` 的提取改动），换下一个候选标签再试。

> **如果 `git switch --detach` 报找不到这个 commit**：默认快照是深度 50 的浅克隆，太旧的提交还没拉下来。先加深历史再切：
> ```bash
> git -C upstream/genshin-7.2.0 fetch --depth 200 origin
> ```
> 若仍不够深，把 `200` 调大即可。

---

## 4. 内容契约版本

`manifest.json` 里每张表都带一个 `contract` 字段（例如 `genshin.reminders/1`、`starrail.cutscene_captions/1`），表示这张表的字段结构和语义版本：

- 只有发生不兼容变更（删字段、改字段名或类型、改含义、原本不为空的字段变得可为空等）时，主版本号才会加 1，并记录在[更新日志](https://github.com/caca2331/game-text-data/blob/main/CHANGELOG.md)中。
- 新增表或新增可选字段不升主版本，不读新表的下游不用修改。
- 如果 FlowOCR 读包时报错提示契约主版本不匹配，把 FlowOCR 和 Game Text Data 都更新到最新再重新打包即可。

> 协议字段的完整技术定义见[架构说明·产物包协议](../../architecture.md#产物包协议gtd-bundle1)。
