# 安装与环境

跑起 Game Text Data 只需要两样工具：`git` 和 `uv`。不需要显卡，也不需要 ffmpeg。

## 系统要求

| 项目 | 要求与说明 |
| --- | --- |
| 操作系统 | Windows 10 / 11、Linux、macOS 均可运行（完整提取只在 Windows 10/11 上实测过；CI 在 Ubuntu 上只跑 core 测试与文档检查，Linux / macOS 上的完整提取没有实测） |
| Python | 3.11 或更新（项目锁定 3.12，由 `uv` 自动下载管理，不用自己提前装） |
| 外部依赖 | `git`（支持 `--sparse` 与 `--filter=blob:none`，常规新版 Git 均支持）和 `uv` |
| 磁盘空间 | 单款游戏 GB 级（大头是上游快照，三款全跑在 2026-12 约 4 GB）；跑完可用 `--purge` 清理快照，明细见[磁盘占用](../guide/options.md#磁盘占用) |
| 网络 | 首次提取需要能访问社区解包仓库（GitLab / Gitea）；快照拉下来后可完全离线重跑 |

> **Windows 用户的两个小提示**：首次拉完快照后第一遍解析会慢几分钟（Windows Defender 首次扫描数万个小文件，第二遍起恢复几十秒）；若绝区零上游某版本出现仅差大小写的同名文件，报告会如实告警（任何系统都会报，Windows 上还会只落盘其中一个；3.3.0 检出范围内已无冲突）。详情见[常见问题与排错](../guide/faq.md#运行速度与-windows-提示)。

## 1. 安装 Git 和 uv

### Windows

打开 PowerShell，运行下面两条命令（装完后**重开一个终端**，让环境变量生效）：

```powershell
winget install Git.Git
winget install astral-sh.uv
```

### Linux / macOS

先用系统包管理器装好 `git`（如 `sudo apt install git` 或 `brew install git`），再安装 [uv](https://docs.astral.sh/uv/)：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

装完重开终端，确认 `git --version` 和 `uv --version` 都能正常输出。

## 2. 克隆仓库并安装依赖

本工具不发布到 PyPI，直接克隆仓库即可使用：

```bash
git clone https://github.com/caca2331/game-text-data.git
cd game-text-data
uv sync
```

验证是否安装成功：

```bash
uv run gametext --help
```

能正常打印帮助信息并列出 `genshin`、`starrail`、`zzz` 三款游戏，就说明环境准备好了。

> 以后想跟进新版本代码，在仓库目录执行 `git pull && uv sync` 即可。

---

**下一步**：[第一次跑通](first-run.md)
