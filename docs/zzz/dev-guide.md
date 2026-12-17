# 绝区零开发指南

绝区零解析层的日常开发、验证与上游更新做法。三款共用的快照机制、worktree 槽、跨版本回归步骤与发布流程见根[开发指南](../dev-guide.md)。

## 常用命令与工具

解析层无自动化单元测试（`uv run pytest` 只测 `core` 与边界），改代码靠离线重跑与内容指纹回归验证：

```bash
uv run gametext zzz all --no-fetch   # 离线全量重跑（约 23 秒；槽里一律加 --no-fetch）
uv run gametext zzz all              # 带取数（仅在主 checkout 升上游版本时用）
uv run gametext zzz release          # 语料发布（产出变了才 --bump --note）
```

维护工具清单见 [`tools/zzz/README.md`](https://github.com/caca2331/game-text-data/blob/main/tools/zzz/README.md)（`crosscheck.py` 玩家维基交叉校验）。

> **快照磁盘占用**的各款实测见[使用手册·磁盘占用](../manual/guide/options.md#磁盘占用)，`--purge` 清理见同页[磁盘管理](../manual/guide/options.md#磁盘管理--purge)，底层机制见根[开发指南·上游快照](../dev-guide.md#上游快照)。

## 改代码之后

全量仅约 23 秒，改完即跑 `all --no-fetch` 并核对以下清单：

| 检查项 | 预期与关注点 |
| --- | --- |
| 硬失败、未解析率与 `*_no_hash` | 硬失败为 `0`；未解析率突然归零时检查同类 `*_no_hash`（读法见根[内容契约](../architecture.md#内容契约)），同时看 `emit` 末尾缺文本计数变化 |
| FileCfg 三表推断与桥表边数 | Perform / Quest / Message 三表推断正常，桥表边数不应突然跳变 |
| **改了 `index` 必跑确定性检查** | 执行 `uv run python dev_tools/regress.py zzz --seeds 1 2`（换两个 `PYTHONHASHSEED` 比内容指纹，防止槽位等处出现依赖 `set` 遍历顺序的不确定性；3.2.0 实测逐字节相同） |
| 内容指纹与契约 | 改字段先改 `src/gametext/zzz/contract.py`（没声明的键会让 `emit` 硬失败，版本规则见根[内容契约](../architecture.md#内容契约)）；声称"产出没变"时核对 `corpus/zzz/manifest.json` 的 `fingerprint` |
| 访问上游 API | `git.mero.moe` 对默认 UA 的 HTTP API / raw 返回 403，脚本请求须带浏览器 UA（`git clone` 不受影响） |

## 版本更新

主 checkout 执行 `uv run gametext zzz all`：取数是增量的，解析是全量重跑（约 23 秒）。上游托管在个人 Gitea 且天级更新，单点风险高，存活检测阈值设为 30 天。升完版本同步更新 [README](README.md#现状) 状态表与根 README 游戏表。

## 快照完整性（Windows 大小写冲突）

只把 commit 写进输出不够，还得校验工作区确实等于那个 commit（取数原则「上游版本可追溯」）。Windows 文件系统大小写不敏感，3.2.0（`e223d18a17`）树里曾出现 **21 组**仅差大小写的同名文件（20 组内容不同），会导致落盘不确定、`git status` 脏、`git checkout` 切到别的 commit 需加 `-f`，且工作区偏离所记 commit（好在这 21 组都不在 Perform / Quest / Message 具名表里）。

`core.snapshot.check_integrity` 会检测脏工作区与 sparse 检出范围内的大小写冲突，**只报不改**（进 `report.json` 的 `warnings` 与清单 `integrity_checked`）。当前快照 `9989e32a43`（3.4.0）全树仅剩 1 组同 blob 冲突且不在 sparse 检出范围，故 `integrity_checked` 为 `true`。

---

> 绝区零 2.7.0 跨版本回归实测与桥表阈值教训见[历史记录·绝区零 2.7.0 回归与桥表阈值教训](../dev-records.md#绝区零-270-回归与桥表阈值教训)。
