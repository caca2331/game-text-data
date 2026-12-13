# 崩坏：星穹铁道开发指南

星铁解析层的日常开发、验证与上游更新做法。三款共用的快照机制、worktree 槽、跨版本回归步骤与发布流程见根[开发指南](../dev-guide.md)。

## 常用命令与工具

解析层无自动化单元测试（`uv run pytest` 只测 `core` 与边界），改代码靠离线重跑与内容指纹回归验证：

```bash
uv run gametext starrail all --no-fetch   # 离线全量重跑（约 25 秒；槽里一律加 --no-fetch）
uv run gametext starrail all              # 带取数（仅在主 checkout 升上游版本时用）
uv run gametext starrail release          # 语料发布（产出变了才 --bump --note）
```

维护工具清单见 [`tools/starrail/README.md`](https://github.com/caca2331/game-text-data/blob/main/tools/starrail/README.md)（含 `p0_probe.py` 上游结构诊断、`crosscheck.py` 语音数据集交叉校验）。

> **快照磁盘占用**的各款实测见[使用手册·磁盘占用](../manual/guide/options.md#磁盘占用)，`--purge` 清理见同页[磁盘管理](../manual/guide/options.md#磁盘管理--purge)，底层机制见根[开发指南·上游快照](../dev-guide.md#上游快照)。

## 改代码之后

全量仅约 25 秒，改完即跑 `all --no-fetch` 并核对以下清单：

| 检查项 | 预期与关注点 |
| --- | --- |
| 硬失败与未解析率 | 硬失败为 `0`，各语种未解析率一致 |
| `*_no_hash` 与 `location_unresolved` | 4.7.0 起上游删掉了台词、任务、短信表里查不到文本的 hash 字段，这几项未解析率接近 0，缺口转入 `*_no_hash`；`MazePlane` 地点名未删，仍计 `location_unresolved`（4.7.0 为 505）；同时看 `emit` 末尾缺文本计数变化（读法见根[内容契约](../architecture.md#内容契约)） |
| 台词覆盖率与悬空引用 | 不应突然跳变 |
| 内容指纹与契约 | 改字段先改 `src/gametext/starrail/contract.py`（没声明的键会让 `emit` 硬失败，版本规则见根[内容契约](../architecture.md#内容契约)）；声称"产出没变"时核对 `corpus/starrail/manifest.json` 的 `fingerprint` |
| 文档实测数字 | 换了上游快照后核对再改文档数字（可用 `tools/starrail/p0_probe.py` 诊断） |

## 版本更新

主 checkout 执行 `uv run gametext starrail all`：取数是增量的，解析是全量重跑（约 25 秒）。上游活跃度高（几天一更），存活检测按数据提交年龄告警（阈值 40 天）。

---

> 星铁 3.8.0 跨版本回归实测记录见[历史记录·崩坏：星穹铁道 3.8.0 回归](../dev-records.md#崩坏星穹铁道-380-回归)。
