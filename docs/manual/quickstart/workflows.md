# 三种常见用法

跑通第一款游戏之后，按你的实际目标选对应路线就行。

---

## 路线一：给 FlowOCR 生成文本包

如果你在用 [FlowOCR](https://github.com/caca2331/FlowOCR) 处理当前最新版本的游戏录像，只需要默认中英日三语，两步就能出包：

```bash
# 把 genshin 换成 starrail 或 zzz 即对应另外两款游戏
uv run gametext genshin all
uv run gametext genshin bundle
```

生成的 `out/<游戏>-<版本>-<指纹前12位>.zip` 直接放进 FlowOCR 数据目录的 `gametext/` 即可，**不用解压**。

需要注意两点：

- 同一款游戏在 `gametext/` 里只保留要用的那个版本；具体放置路径与匹配用法以 [FlowOCR 使用手册](https://github.com/caca2331/FlowOCR/blob/main/docs/manual/README.md) 为准。
- 以后游戏出新版本时，重新跑一遍上面的两条命令，把新 zip 替换进去即可（`bundle` 会自动清理 `out/` 里同一款游戏的旧包）。

> 想核对手上的包是不是正式发布的那份，或了解契约版本与 FlowOCR 配合细节，见[产物包、指纹核对与复现历史版本](../guide/bundle.md)。

---

## 路线二：复现已登记的指定版本包

如果你要处理的录像对应的是**旧版游戏**（不是上游当前最新版本），可以按仓库里登记的指纹表精确复现那个版本的包。

1. 打开对应游戏的指纹表（[原神](https://github.com/caca2331/game-text-data/blob/main/releases/genshin/fingerprints.tsv) / [星穹铁道](https://github.com/caca2331/game-text-data/blob/main/releases/starrail/fingerprints.tsv) / [绝区零](https://github.com/caca2331/game-text-data/blob/main/releases/zzz/fingerprints.tsv)），找到目标版本那一行，记下 `upstream_commit` 和 `fingerprint`。
2. 用独立目录拉取快照、切到那个 commit，再离线提取并打包（不会覆盖默认目录）：

```bash
# 以原神 7.2.0 为例
uv run gametext genshin snapshot --upstream upstream/genshin-7.2.0 --build build/genshin-7.2.0
git -C upstream/genshin-7.2.0 switch --detach d54f6f0d423ded9d055bb740a3e5f3aa8f2667f1
uv run gametext genshin all --no-fetch --upstream upstream/genshin-7.2.0 --build build/genshin-7.2.0 --out corpus/genshin-7.2.0
uv run gametext genshin bundle --out corpus/genshin-7.2.0 --bundle-dir out/genshin-7.2.0
```

> 如果浅克隆里找不到太旧的 commit，或者需要检出对应的发布标签来复现旧版提取行为，完整步骤见[复现指定历史版本](../guide/bundle.md#3-复现指定历史版本)。

---

## 路线三：导出多语言 JSONL 语料供自己分析

如果你要直接读文本数据做检索、翻译研究或脚本分析：

- **按需选语种**：用 `--langs` 指定（基准语种 `CHS` 永远自动在列；已有快照新增语种时需联网运行，不要加 `--no-fetch`，且注意联网会把该快照目录推进到上游最新提交，勿对固定旧版本的目录直接运行）：
  ```bash
  uv run gametext genshin all --langs chs,en,jp,kr
  uv run gametext zzz all --langs chs,en,ja,ko     # 注意绝区零日文是 ja、韩文是 ko
  ```
- **导出未压缩的纯 `.jsonl`**：加上 `--compress none`，方便用普通文本编辑器或 `jq` 直接查看：
  ```bash
  uv run gametext starrail all --no-fetch --compress none
  ```
- **用 Python 直接流式读取默认的 `.jsonl.zst`**：

```python
import io, json, zstandard

with open("corpus/genshin/quests_chs.jsonl.zst", "rb") as raw:
    with zstandard.ZstdDecompressor().stream_reader(raw) as stream:
        for line in io.TextIOWrapper(stream, encoding="utf-8"):
            row = json.loads(line)
            print(row["id"], row["name"])
            break
```

> 完整的子命令、全部可选语种列表和 `--purge` 省磁盘做法见[命令行选项、语种、压缩与磁盘管理](../guide/options.md)；各款游戏包含哪些表见[支持的游戏与语料总览](../guide/games.md)。
