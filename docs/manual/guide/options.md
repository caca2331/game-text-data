# 命令行选项、语种、压缩与磁盘管理

命令统一格式为：

```bash
uv run gametext <游戏> <阶段> [选项]
```

其中 `<游戏>` 是 `genshin`、`starrail` 或 `zzz`。

---

## 子命令一览

| 子命令 | 作用 | 是否联网 |
| --- | --- | --- |
| `all` | 一次跑完全部阶段：`snapshot` → 解析阶段 → `emit`（含写 `manifest.json`），成功后按 `--purge` 清理 | 默认联网（加 `--no-fetch` 离线） |
| `snapshot` | 只拉取或增量更新上游快照，记录版本与完整性检查结果 | 默认联网（加 `--no-fetch` 只读本地） |
| `index` | 只跑索引 / 结构推断阶段（写入 `build/<游戏>/`） | 离线 |
| `assemble` | 只跑组装阶段（仅 `genshin` 与 `starrail` 有此阶段；`zzz` 无此阶段） | 离线 |
| `emit` | 展开多语言文本、逐行校验契约、写 `report.json` 与 `manifest.json` | 离线 |
| `manifest` | 只从现有 `corpus/<游戏>/` 重算 `manifest.json`，不重跑解析 | 离线 |
| `bundle` | 重算清单并打包成单文件 zip 到 `out/` | 离线 |
| `purge` | 单独执行清理快照（必须显式传 `--purge git` 或 `--purge all`） | 离线 |

> 另有 `release` 子命令，仅供维护者登记 `releases/<游戏>/fingerprints.tsv` 与分布基线时使用，普通用户打包请用 `bundle`。

---

## 语种选择（`--langs`）

默认提取**简体中文、英文、日文**三语。可以用 `--langs` 用逗号指定语种（大小写不敏感）：

```bash
uv run gametext genshin all --langs chs,en,jp          # 原神默认
uv run gametext starrail all --langs chs               # 只要简体中文
uv run gametext zzz all --langs chs,en,ja,ko           # 绝区零：中英日韩
```

### 各游戏可用语种表

| 游戏 | 默认语种 | 全部可选语种 | 特别注意 |
| --- | --- | --- | --- |
| 原神（`genshin`） | `CHS, EN, JP` | `CHS, CHT, DE, EN, ES, FR, ID, IT, JP, KR, PT, RU, TH, TR, VI`（15 种） | 日文是 **`JP`**，韩文是 **`KR`** |
| 崩坏：星穹铁道（`starrail`） | `CHS, EN, JP` | `CHS, CHT, DE, EN, ES, FR, ID, JP, KR, PT, RU, TH, VI`（13 种） | 日文是 **`JP`**，韩文是 **`KR`** |
| 绝区零（`zzz`） | `CHS, EN, JA` | `CHS, CHT, DE, EN, ES, FR, ID, JA, KO, PT, RU, TH, VI`（13 种） | 日文是 **`JA`**，韩文是 **`KO`** |

### 使用须知

- **基准语种 `CHS` 永远自动在列**：即使命令行只写 `--langs en,jp`，也会自动带上 `CHS`（少了基准语种就无法区分"上游缺译"和"上游根本没这条记录"）。
- **语种同时决定下载体积**：上游的 `TextMap` 装着十几个语种，`snapshot` 会按你选的语种用 sparse-checkout 逐文件挑取，默认三语比全量省约 80% 流量与磁盘（如原神 TextMap 从 1235 MB 降到 219 MB）。
- **增减语种的生效方式**：已有快照**增加新语种**时，需要不带 `--no-fetch` 联网跑一次，让程序更新 sparse 规则并拉取新语种的 TextMap（注意联网会把该快照目录推进到上游最新提交，切勿对固定在旧版本的独立快照目录直接运行）；**收窄语种**在下次联网更新时会把不再需要的语种文件从工作区移除，但已拉取过的 blob 仍留在 `.git` 对象库中，若要彻底回收 `.git` 空间需 `--purge all` 后重新拉取。

---

## 压缩与读取（`--compress`）

产物是 UTF-8 编码的 JSONL（每行一个 JSON 对象，中文不转义）。

```bash
uv run gametext genshin all --compress zstd   # 默认，输出 *.jsonl.zst
uv run gametext genshin all --compress none   # 不压缩，输出原始 *.jsonl
```

- 默认使用 zstd level 3 压缩，约为原始大小的 14%；各款语料的实际体积见下面的[磁盘占用](#磁盘占用)。
- 在 `zstd` 与 `none` 之间切换时，程序会自动清理另一种后缀的旧文件，避免目录里新旧产物混在一起。
- 切换压缩选项**不改变** `manifest.json` 里的 `fingerprint`（指纹按解压后内容计算）。

在自己的 Python 脚本里读取 `.jsonl.zst`（仓库虚拟环境已自带 `zstandard`）：

```python
import io
import json
import zstandard

def iter_jsonl_zst(path: str):
    with open(path, "rb") as raw:
        with zstandard.ZstdDecompressor().stream_reader(raw) as stream:
            for line in io.TextIOWrapper(stream, encoding="utf-8"):
                if line.strip():
                    yield json.loads(line)
```

如果直接在仓库环境下写脚本，也可以用 `gametext.core.jsonl.iter_rows(path)` 逐行取对象，压缩与否都能读。注意 `path` 要写**不带 `.zst`** 的名字（如 `corpus/genshin/quests_chs.jsonl`）：它先找 `path + ".zst"`，再找 `path` 本身。

---

## 离线重跑与目录重定向

所有子命令都支持以下常用选项：

| 选项 | 默认值 | 说明 |
| --- | --- | --- |
| `--no-fetch` | 关闭 | `snapshot` 阶段跳过联网，只读取本地已有快照的版本信息 |
| `--upstream <目录>` | `upstream/<游戏>` | 指定上游快照目录 |
| `--build <目录>` | `build/<游戏>` | 指定中间产物目录 |
| `--out <目录>` | `corpus/<游戏>` | 指定语料输出目录 |
| `--bundle-dir <目录>` | `out` | 指定 `bundle` 写出 zip 的目录 |

常见组合：已经拉过快照、只想换 `--compress none` 重出语料时，加 `--no-fetch` 即可离线重跑（几十秒）：

```bash
uv run gametext starrail all --no-fetch --compress none
```

---

## 磁盘管理（`--purge`）

### 磁盘占用

默认中英日三语、zstd 压缩，2026-12 实测（原神 7.2.0、星铁 4.7.0、绝区零 3.3.0；随游戏版本增长）：

| 游戏 | 快照工作区 | 快照 `.git` | 中间产物 `build/` | 语料 `corpus/` | 合计 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 原神 | 1.2 GB | 0.4 GB | 0.18 GB | 63 MB | 约 1.8 GB |
| 星铁 | 0.9 GB | 0.24 GB | 0.17 GB | 72 MB | 约 1.4 GB |
| 绝区零 | 0.36 GB | 0.19 GB | 0.06 GB | 45 MB | 约 0.65 GB |

大头是上游快照，`.git` 会随增量取数慢慢变大（`snapshot` 更新时会自动 `git gc`）。

### 用 `--purge` 清理快照

如果提取完想省磁盘，可以用 `--purge`：

```bash
uv run gametext zzz all --purge git       # 跑完后删掉上游快照的 .git
uv run gametext zzz all --purge all       # 跑完后删掉整个 upstream/zzz/
uv run gametext zzz purge --purge all     # 单独执行清理（不重跑提取）
```

| 档位 | 删什么 | 优点 | 代价 |
| --- | --- | --- | --- |
| `none`（默认） | 不删 | 下次更新是增量拉取，随时可离线重跑 | 占用最多磁盘 |
| `git` | 只删 `upstream/<游戏>/.git` | 省掉 git 对象库，仍可 `--no-fetch` 离线重跑 | 下次联网更新会全量重克隆；报告会注明未做完整性检查 |
| `all` | 删整个 `upstream/<游戏>/` | 最省空间 | 之后重跑必须重新下载上游快照 |

- `all --purge ...` **只在整条流水线成功时才会清理**，中途失败会保留快照方便排查。
- 即使删掉了 `.git`，上游 commit 与版本号已经保存在 `build/<游戏>/snapshot.json` 里，离线重跑仍能保留版本溯源。
