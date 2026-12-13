"""完整性报告的公共部分：提取代码版本、契约检查结果怎么进报告。

各游戏的 `report.py` 组装自己的报告（判据、阈值、摘要各不相同），用这里的几块拼。
产出必须自带完整性报告（根 AGENTS.md 取数原则 4）；`hard_failures` 非空时 CLI 以
非零退出码结束 —— 静默的数据缺口是本仓库最主要的失败模式，宁可让流水线红掉。
"""

from __future__ import annotations

import subprocess

from .. import paths


def extractor_version(game: str) -> dict:
    """产出这份数据的**提取代码**是哪一版：本仓库 HEAD + 有没有未提交改动。

    `upstream` 只说明取的是哪份上游数据，说明不了是哪版代码取的——同一份上游，
    zzz 改一处槽位逻辑台词就差了 219 条，而产物和报告里都没有痕迹。
    `dirty` 只看会影响这款游戏产出的文件：`core/`、这款游戏的模块、`paths.py`、包的
    `__init__.py`、`pyproject.toml` 与 `uv.lock`（依赖版本也会改变产出）；别的游戏的模块有改动不算。
    已跟踪文件的改动之外**也算没跟踪的新文件**——新加一个源文件还没 `git add` 就跑，产物同样
    不是 HEAD 那版代码产的（下游项目的一次审计查出来的）；`__pycache__` 已被 .gitignore 挡掉。"""
    scope = ["src/gametext/core", "src/gametext/" + game, "src/gametext/paths.py",
             "src/gametext/__init__.py", "pyproject.toml", "uv.lock"]
    try:
        def git(*args):
            return subprocess.run(["git", *args], cwd=paths.ROOT, check=True, text=True,
                                  capture_output=True).stdout.strip()
        return {"git_head": git("rev-parse", "HEAD"),
                "dirty": bool(git("status", "--porcelain", "--untracked-files=normal", "--", *scope))}
    except Exception as exc:  # 不在 git 仓库里（被拷走了）也照样出报告，只是记不上
        return {"git_head": None, "error": str(exc)}


def contract_findings(contracts, checked: dict, base_lang: str):
    """emit 的契约检查摘要（{表: {语种: Checker.summary()}}）→ (硬失败, 告警)。

    违反是硬失败（下游据契约读，越界的值会被悄悄归错类）；开放枚举的新值只告警。
    新值各语种一样（枚举不随语种变），只报基准语种那份。"""
    hard, warnings = [], []
    for table, per in checked.items():
        label = contracts.label(table)
        for lang, s in per.items():
            for what, n in s["violations"].items():
                hard.append("契约 %s（%s）：%s，%d 处，例 %s"
                            % (label, lang, what, n, s["violation_samples"][what]))
        for path, vals in (per.get(base_lang) or {}).get("new_values", {}).items():
            warnings.append("契约 %s 的开放枚举 %s 出现新值：%s（确认含义后加进 contract.py）"
                            % (label, path, vals))
    return hard, warnings


def contract_section(contracts, checked: dict) -> dict:
    """report.json 的 `contract` 一节：每张表的契约版本与各语种的检查摘要。"""
    return {t: {"label": contracts.label(t), "langs": per} for t, per in checked.items()}


GAP_SUFFIXES = ("_unresolved", "_no_hash", "_absent_upstream", "_untranslated", "_missing")
"""`per_lang` 里记"缺文本"的计数后缀：各游戏 emit 查文本时按这套命名记（`terms_missing` 等也算）。"""


def _common_langs(old: dict, new: dict) -> list:
    o = old.get("per_lang") or {}
    return [lang for lang in new.get("per_lang") or {} if lang in o]


def gap_changes(old: dict, new: dict) -> list:
    """两份 report.json 之间，`per_lang` 里缺文本计数的变化，一个计数一行。

    缺口的形态会随上游换：星铁 4.7.0 起上游把查不到文本的 hash 字段整个删掉，
    `*_unresolved` 归零、缺口转进 `*_no_hash`，只看未解析率会以为补齐了。
    所以不判断好坏，只把变了的计数都列出来给人看；只打印，不进报告和语料。
    哪一类（`text`、`dialog`…）的缺口计数变了，同一类的 `_lookups` 也列上（不变也列），
    给"未解析降了是补齐还是删掉"多一个对照。各语种相同时合成一行，不同时逐语种列出变了的那几个。"""
    o, n = old.get("per_lang") or {}, new.get("per_lang") or {}
    langs = _common_langs(old, new)

    def pairs(k):
        return {lang: (o[lang].get(k, 0), n[lang].get(k, 0)) for lang in langs}

    gap_keys = {k for lang in langs for side in (o[lang], n[lang]) for k in side if k.endswith(GAP_SUFFIXES)}
    changed = {k for k in gap_keys if any(a != b for a, b in pairs(k).values())}
    kinds = {k[:-len(s)] for k in changed for s in GAP_SUFFIXES if k.endswith(s)}
    lookups = {k + "_lookups" for k in kinds
               if any(k + "_lookups" in side for lang in langs for side in (o[lang], n[lang]))}
    out = []
    for k in sorted(changed | lookups):
        ps = pairs(k)
        if len(set(ps.values())) == 1:
            a, b = next(iter(ps.values()))
            out.append("%s %d（不变）" % (k, a) if a == b else "%s %d → %d" % (k, a, b))
        elif any(a != b for a, b in ps.values()):
            out.append("%s：%s" % (k, "，".join("%s %d → %d" % (lang, *p) for lang, p in ps.items() if p[0] != p[1])))
        else:  # 只有 _lookups 会走到这里：各语种取值不同但都没变
            out.append("%s：各语种不变（%s）" % (k, "，".join("%s %d" % (lang, p[0]) for lang, p in ps.items())))
    return out


def gap_counters(report: dict) -> dict:
    """report.json → {语种: 缺文本计数与查询数}：`gap_changes` 要的那部分 `per_lang`，存进发布基线用。"""
    return {lang: {k: v for k, v in sorted(c.items()) if k.endswith(GAP_SUFFIXES) or k.endswith("_lookups")}
            for lang, c in (report.get("per_lang") or {}).items()}


def gap_lines(old: dict | None, new: dict, since: str = "上次产出",
              missing: str = "语料目录里没有上次的报告") -> str:
    """打印的"缺文本计数与 `since` 比"一节。emit 结束时 `old` 是同一语料目录里上一次的
    report.json（没有就是空 dict，读不了——上次写到一半被打断——是 None）；release 时是
    分布基线里存的那份（`since="上次发布"`）。"""
    if old is None:
        return "  缺文本计数：上次的报告读不了，不比"
    if not old:
        return "  缺文本计数：%s，不比" % missing
    if not _common_langs(old, new):
        return "  缺文本计数：与%s没有共同的语种，不比" % since
    up = old.get("upstream") or {}
    where = "%s（上游 %s @ %s）" % (since, up.get("version") or "?", (up.get("commit") or "?")[:10])
    changes = gap_changes(old, new)
    if not changes:
        return "  缺文本计数：与%s相同" % where
    return ("  缺文本计数与%s相比变了（不判好坏；怎么读见根架构说明的「内容契约」）：\n%s"
            % (where, "\n".join("    " + c for c in changes)))


def contract_line(report: dict) -> str:
    con = report.get("contract") or {}
    return ("  内容契约: %s；违反 %d 处"
            % ("、".join(c["label"] for c in con.values()) or "未检查",
               sum(n for c in con.values() for s in c["langs"].values() for n in s["violations"].values())))
