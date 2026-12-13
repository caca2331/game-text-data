# 原神开发指南

原神解析层的日常开发、验证与上游更新做法。三款共用的快照机制、worktree 槽、跨版本回归步骤与发布流程见根[开发指南](../dev-guide.md)。

## 常用命令与工具

解析层无自动化单元测试（`uv run pytest` 只测 `core` 与边界），改代码靠离线重跑与内容指纹回归验证：

```bash
uv run gametext genshin all --no-fetch   # 离线全量重跑（约 40 秒；槽里一律加 --no-fetch）
uv run gametext genshin all              # 带取数（仅在主 checkout 升上游版本时用）
uv run gametext genshin index            # 单独重跑某一阶段（snapshot / index / assemble / emit）
uv run gametext genshin release          # 语料发布（产出变了才 --bump --note）
```

维护工具清单见 [`tools/genshin/README.md`](https://github.com/caca2331/game-text-data/blob/main/tools/genshin/README.md)（含 `p0_probe.py` 上游结构诊断、`crosscheck.py` 旧爬虫交叉校验）。

> **快照磁盘占用**的各款实测见[使用手册·磁盘占用](../manual/guide/options.md#磁盘占用)，`--purge` 清理见同页[磁盘管理](../manual/guide/options.md#磁盘管理--purge)，底层机制见根[开发指南·上游快照](../dev-guide.md#上游快照)。

## 改代码之后

全量仅约 40 秒，改完即跑 `all --no-fetch` 并核对以下清单：

| 检查项 | 预期与关注点 |
| --- | --- |
| `failures_unexpected` | 必须为 `0` |
| 对话正文未解析率与 `*_no_hash` | 不应突然飙高；突然归零时检查同类 `*_no_hash` 是否同步上涨（上游删 hash 字段，读法见根[内容契约](../architecture.md#内容契约)），同时看 `emit` 末尾打印的缺文本计数变化 |
| `talk_barren_subdirs` | 原本能出数据的子目录不应突然进入此列表 |
| 内容指纹与契约 | 改字段先改 `src/gametext/genshin/contract.py`（没声明的键会让 `emit` 硬失败，版本规则见根[内容契约](../architecture.md#内容契约)）；声称"产出没变"时核对 `corpus/genshin/manifest.json` 的 `fingerprint` |
| 文档实测数字 | 换了上游快照后重跑 `tools/genshin/p0_probe.py` 核对再改文档数字 |

## 版本更新

主 checkout 执行 `uv run gametext genshin all`：取数是增量的（`git fetch --depth 50`），**解析必须全量重跑**——原神混淆字段名每版本全变，基于旧 schema 做增量解析会静默产出错误。更新后按[改代码之后](#改代码之后)核对清单（版本间 diff 暂未实现）。

**sparse 规则变更时**（如新增 `Readable/<语种>/`）：
- 主 checkout 带取数跑一次 `all` 会自动重设 sparse 规则。
- 老快照直接 `--no-fetch` 会因缺目录记非预期失败、流水线红掉，不会静默少表。
- worktree 槽不带取数，需手动按代码规则重设一次：`gametext.core.snapshot._set_sparse(UPSTREAM, <快照目录>, textmap.LANGS)`（不要在 Git Bash 里手敲 `git sparse-checkout set /Readable/...`，以 `/` 开头会被转义成 Windows 路径）。

### 上游搬过一次家

原仓库 `gitlab.com/Dimbreath/AnimeGameData` 因体积超限已弃用（停在 6.6.0，继续 pull 旧地址不会有任何提示），现用 `gitlab.com/Dimbreath/animegamedata2`（默认分支 `main`，非 `master`）。

`snapshot` 会检查本地 `origin` 是否命中 `legacy_repos` 并自动重建。上游万一被下架：本地快照记着 commit，GitHub 镜像 `DimbreathBot/AnimeGameData`（`main` 分支，与新仓 commit 一致）可作备份；但其 `master` 为旧仓残留，因此也列在 `legacy_repos` 中：**切镜像前必须先改 `__init__.py` 的 `UPSTREAM.repo` 并将其移出 `legacy_repos`**，直接改本地 `origin` 会被 `snapshot` 清空重建。

---

> 原神 6.7.0 / 7.0.0 与 7.1.0 的历史跨版本回归实测记录见[历史记录·原神 6.7.0 与 7.1.0 回归](../dev-records.md#原神-670-与-710-回归)。
