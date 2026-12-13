# 开发指南

全仓库的日常开发做法：上游快照机制、worktree 槽、跨版本回归、发布与文档检查。各款游戏自己的检查项见 `docs/<游戏>/dev-guide.md`；面向使用者的安装、打包与排错见[使用手册](manual/README.md)；历史回归实测与一次性迁移记录见[历史记录与调研台账](dev-records.md)。

---

## 上游快照

每款游戏的 `upstream/<游戏>/` 是嵌套在本仓库内（被 `.gitignore` 忽略）的 git 克隆：

```bash
git clone --depth 50 --filter=blob:none --sparse   # 浅克隆 + 惰性拉 blob + 稀疏检出（non-cone）
```

> 面向使用者的 `--langs` 语种选择、`--compress` 与 `--purge` 磁盘清理用法见[命令行选项、语种、压缩与磁盘管理](manual/guide/options.md)。以下记录开发与维护时必须了解的底层机制与实测陷阱：

- **磁盘占用**：各款实测见[使用手册·磁盘占用](manual/guide/options.md#磁盘占用)；早期全语种快照（工作区 + `.git`）三款合计约 5.95 GB，按语种挑取正是为此。`upstream/`、`build/`、`corpus/`、`out/` 均不入库。
- **按语种 non-cone 稀疏检出**：`TextMap` 全量含十余语种，`snapshot` 用 non-cone 模式按文件只拉所需语种（默认三语省约 80% 体积），且基准语种 `CHS` 永远在列。收窄语种在下次联网更新时会从工作区移除旧语种文件，但已拉过的 blob 仍留在 `.git` 对象库中，需重新克隆才能彻底释放。
- **`.git` pack 膨胀治理**：`--filter=blob:none` 每次 fetch 会新开 pack 且保留旧 blob（zzz 实测曾攒到 56 pack / 638 MB，`git gc --prune=now` 后降到 2 pack / 258 MB）。`snapshot` 更新路径末尾会自动跑 `git gc --auto --prune=now`。
- **Windows 首次扫描耗时**：新克隆或新开 worktree 快照后，第一遍解析会慢几分钟（原神约 301s、星铁约 318s，平常几十秒）。原因是 Windows Defender 对新写入的数万个小文件首次打开逐个扫描（约 4 ms/个），扫过一遍即恢复正常。
- **`--purge git` 与 `has_git()` 陷阱**：删掉快照的 `.git` 后，`git rev-parse HEAD` 会沿目录树向上找到**本仓库自己的 `.git`**，静默把本仓库 commit 当成上游记进输出。因此 `snapshot` 里任何 git 调用之前都必须先做 `has_git()` 判断；无 `.git` 时沿用 `build/<游戏>/snapshot.json` 里的版本记录，并在报告里注明未做完整性检查。

---

## 槽里的快照

并行开发的 worktree 槽（`.worktrees/<槽位>/`）里没有被忽略的 `upstream/`、`build/`、`corpus/`。各槽可能对应不同上游版本，**快照按槽隔离**——给主 checkout 的快照仓库开一个 git worktree，共享对象库而不重新下载：

```bash
git -C <主 checkout>/upstream/<游戏> worktree add --detach <槽的绝对路径>/upstream/<游戏> <commit>
(cd <槽> && uv run gametext <游戏> all --no-fetch)
```

- 主 checkout 路径看 `git worktree list` 第一行；`<槽>` 必须写绝对路径，否则按 `-C` 目录解析会落进快照内部。
- `<commit>` 与主 checkout 相同就取 `git -C upstream/<游戏> rev-parse HEAD`；要旧版本就从指纹表或上游 log 取。
- 槽里第一次 `uv run` 会建自己的 `.venv`；**不要拿主 checkout 的 venv 跑槽里的代码**，路径会解析回主 checkout。
- sparse-checkout 规则会随 worktree 带过去（实测 git 2.44）；槽里所有目录都留在本槽，避免覆盖主 checkout。

四条操作注意点：

| 情况 | 注意事项 |
| --- | --- |
| 槽里运行 `all` | 一律加 `--no-fetch`；带 fetch 会把 worktree 快照 `reset --hard origin/<上游分支>` 并对共享对象库跑 `gc --prune=now` |
| 槽里用 `--purge git` | 不起作用（worktree 快照的 `.git` 是文件而非目录） |
| `--purge all` 或删槽前 | 清理后主快照会留悬空记录，执行 `git -C upstream/<游戏> worktree prune` |
| 移动了主快照或 worktree 快照 | 在主快照执行 `git -C upstream/<游戏> worktree repair <槽绝对路径>/upstream/<游戏>` 修复路径 |

---

## 跨版本回归

**什么时候做**：改了解析代码（推断、判据、归属）后，在上一版上游快照上验证没有破坏旧版本；以及隔一段时间拿更旧的版本验证「认结构不认字段名」。仅升上游版本且未改代码时不需要做（同一代码在旧快照上指纹必然不变），看报告与 `release` 分布对比即可。

**操作步骤**：

1. **取旧上游 commit**：从 `releases/<游戏>/fingerprints.tsv` 最后一行或 `git -C upstream/<游戏> log --oneline` 取目标版本提交。若浅克隆（depth 50）不含该提交，先在主 checkout 执行 `git -C upstream/<游戏> fetch --depth 200 origin`。
2. **开旧快照 worktree**：按[槽里的快照](#槽里的快照)将该 commit 检出到槽内或临时目录。
3. **用旧代码跑基线**：在改动前代码的 checkout 执行（旧代码可用 `git worktree add` 另开一个 checkout，在那里 `uv run`）：
   ```bash
   uv run gametext <游戏> all --no-fetch --upstream <旧快照> --out <基线>/<游戏>
   ```
4. **用新代码对比指纹**：
   ```bash
   uv run python dev_tools/regress.py <游戏…> --upstream-root <旧快照的上一级> --base-root <基线>
   ```
   默认并行 4 个进程；指纹不同时会逐表列出 `content_sha256` 差异，须逐一确认是否符合预期。改动涉及 `core` 时三款全跑。改了受 `set`/`dict` 遍历顺序影响的代码时，加 `--seeds 1 2`（换 `PYTHONHASHSEED` 抓不确定性）。

**两条核心经验**（详细实测数据见[历史记录·跨版本回归实测记录](dev-records.md#跨版本回归实测记录)）：
- **阈值判据要并联不同量纲**：只卡比率的阈值会被版本变化推过线（绝区零 2.7.0 桥表曾因此静默归零且报告全绿），应并联绝对命中数。
- **不仅记 commit，还要验工作区一致性**：Windows 大小写冲突会让工作区偏离所记 commit，`core.snapshot.check_integrity` 会校验 sparse 检出范围并上报。

---

## 发布

语料发布与代码发布是两件独立的事；**都在主 checkout 的 `dev` 分支上、工作区干净且特性分支已合回后执行，且均需 owner 明确要求**。

### 语料发布（`release`）

把当前 `corpus/<游戏>/` 登记到 `releases/<游戏>/fingerprints.tsv`、更新 `profile.json` 并打包到 `out/`（交给下游的包只从 `release` 出，不公开分发）：

1. **前置检查**：`release` 拒绝非当前 `HEAD` 产出的语料，以及提取代码有未提交改动时产出的语料。即使只改了文档，发布前也要先重跑一次 `all`。
2. **多款同发顺序**：先全部重跑并逐个完成 `release`，最后把 `releases/` 一起提交（若先提交一款，`HEAD` 变化会导致后续几款被拒；`release` 只检查提取代码改动，不拦 `releases/` 里的未提交改动）。
3. **版本与分布偏移处理**：
   - 提取行为改了、在同一份上游上产出会不同时，加 `--bump --note "<为什么>"` 递增 `rev`；只因换了上游而产出不同不加（规则见[指纹表与 rev](architecture.md#指纹表与-rev)）。若同时升了上游版本，`release` 护栏无法自动判断提取行为是否变化，由维护者判断，必要时拿旧上游重跑一次确认。
   - `release` 会先打印缺文本计数变化，再与 `releases/<游戏>/profile.json` 比分布（超门槛拦下时也会把缺文本变化附在报错里）。逐条核对确属预期（上游改版或修缺陷）后加 `--accept-drift "<为什么>"` 放行；否则先查解析代码。
4. **冷启动基线**（尚无 `profile.json` 时）：用当前代码在指纹表最后一行对应的上游 commit 跑出临时语料（`--upstream`/`--build`/`--out` 指到临时目录），再执行 `release --baseline-from <临时语料目录>`（只写基线、不发布）。

### 改内容契约

修改各游戏模块的 `contract.py` 后，按[内容契约](architecture.md#内容契约)的版本规则判断是否需要升主版本；升了主版本须同步写入 `CHANGELOG.md` 并通知下游 FlowOCR 跟进。

### 代码发布（`publish.py`）

公开分支 `main` 只由 `dev_tools/publish.py` 从 `dev` 生成（每次一个快照提交，按 `.publish.toml` 剥离私有路径）：

```bash
python dev_tools/publish.py check            # 预演检查（必跑）
python dev_tools/publish.py publish --push   # 先推 ci-gate，CI（uv run pytest）全绿后推上 main
```

---

## 文档检查

改完文档、提交前执行（`uv run pytest` 也会自动运行它）：

```bash
python dev_tools/check_docs.py --public
```

检查内容：相对链接与锚点可落地、公开文档不指向私有路径、私有计划开头有状态块（只检查 git 跟踪文件，不扫 `upstream/`）。它验证链接落地，不代替人工核对内容准确性。
