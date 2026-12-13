# 第一次跑通

三款游戏的命令完全一样，把游戏代号换成 `genshin`（原神）、`starrail`（崩坏：星穹铁道）或 `zzz`（绝区零）即可。

下面以**原神（`genshin`）**为例，在仓库根目录跑完提取和打包。

## 1. 提取语料

```bash
uv run gametext genshin all
```

这一步会按顺序完成三个阶段：

1. **`snapshot`**：稀疏浅克隆上游解包仓库到 `upstream/genshin/`，只拉取解析所需的目录和默认中英日三语的 TextMap（首次下载几百 MB，之后再跑只增量更新）。
2. **解析与组装**（`index`、`assemble`）：离线解析上游文件，中间产物写在 `build/genshin/`。
3. **`emit`**：展开多语言文本、逐行校验内容契约，写出语料、完整性报告和指纹清单到 `corpus/genshin/`。

> 首次克隆后，Windows 上第一遍解析可能需要几分钟（Defender 会扫描新落盘的数万个小文件）；之后重跑通常只需要几十秒。

## 2. 确认结果正常

命令结束后，终端会打印一份简洁的完整性摘要（任务数、台词数、未解析率、硬失败数等）和清单指纹：

- **没有硬失败**、命令退出码为 `0`，且输出中包含 `清单 …manifest.json（sha256:...）`（末尾为本次耗时 `(x.xs)`），就说明提取成功。
- 如果想细看每一项计数和警告，可以打开 `corpus/genshin/report.json`。

此时 `corpus/genshin/` 里会生成多语言对齐的 `.jsonl.zst` 文件、`report.json` 和 `manifest.json`。

## 3. 打成单文件文本包（给 FlowOCR 用）

如果目标是配合 FlowOCR 做游戏录像原文匹配，再跑一条打包命令：

```bash
uv run gametext genshin bundle
```

终端会打印包的绝对路径和 `sha256`：

```text
包 ...\out\genshin-<版本>-<指纹前12位>.zip
  sha256 ...
```

这个 `.zip` 就是自描述文本包，直接放进 FlowOCR 数据目录的 `gametext/` 即可（**不用解压**）。

> 如果只是自己拿 JSONL 语料做分析，可以停在第 2 步，不用跑 `bundle`。

---

**下一步**：[三种常见用法](workflows.md)
