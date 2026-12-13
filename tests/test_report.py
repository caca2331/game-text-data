"""完整性报告的公共部分（gametext.core.report）与 emit 结束时的"与上次产出比"。"""

import json
import types

from gametext.core import cli
from gametext.core.report import gap_changes, gap_lines


def rep(**per_lang):
    return {"upstream": {"version": "1.0", "commit": "abcdef0123456789"}, "per_lang": per_lang,
            "hard_failures": []}


def test_gap_changes_lists_changed_gap_counters_with_their_lookups():
    old = rep(CHS={"text_unresolved": 23, "text_no_hash": 114, "text_lookups": 100, "name_unresolved": 5,
                   "name_lookups": 50},
              EN={"text_unresolved": 23, "text_no_hash": 114, "text_lookups": 100, "name_unresolved": 5,
                  "name_lookups": 50})
    new = rep(CHS={"text_no_hash": 137, "text_lookups": 100, "name_unresolved": 5, "name_lookups": 60},
              EN={"text_no_hash": 137, "text_lookups": 100, "name_unresolved": 5, "name_lookups": 60})
    # 各语种相同的合成一行；消失的计数按 0 算；缺口计数变了的那一类带上 _lookups（不变也列），
    # 缺口没变的那一类（name）即使查询数变了也不列
    assert gap_changes(old, new) == ["text_lookups 100（不变）", "text_no_hash 114 → 137", "text_unresolved 23 → 0"]


def test_gap_changes_deleted_hash_shows_as_lookups_dropping_too():
    # 原神、绝区零遇到空 hash 不计数：上游删了字段，只表现为未解析与查询数一起降
    old = rep(CHS={"dialog_unresolved": 135, "dialog_lookups": 1000})
    new = rep(CHS={"dialog_lookups": 865})
    assert gap_changes(old, new) == ["dialog_lookups 1000 → 865", "dialog_unresolved 135 → 0"]


def test_gap_changes_per_lang_when_langs_differ():
    old = rep(CHS={"title_untranslated": 0}, EN={"title_untranslated": 10}, JP={"title_untranslated": 10})
    new = rep(CHS={"title_untranslated": 0}, EN={"title_untranslated": 12}, JP={"title_untranslated": 10})
    assert gap_changes(old, new) == ["title_untranslated：EN 10 → 12"]


def test_gap_changes_unchanged_lookups_that_differ_by_lang():
    # 原神的 title_alt_lookups 就是各语种不同（CHS 没有这个键）
    old = rep(CHS={"x_unresolved": 1}, EN={"x_unresolved": 1, "x_lookups": 90}, JP={"x_unresolved": 1, "x_lookups": 89})
    new = rep(CHS={"x_unresolved": 0}, EN={"x_unresolved": 0, "x_lookups": 90}, JP={"x_unresolved": 0, "x_lookups": 89})
    assert gap_changes(old, new) == ["x_lookups：各语种不变（CHS 0，EN 90，JP 89）", "x_unresolved 1 → 0"]


def test_gap_changes_ignores_langs_on_one_side():
    old = rep(CHS={"text_unresolved": 1})
    new = rep(CHS={"text_unresolved": 1}, KR={"text_unresolved": 9})
    assert gap_changes(old, new) == []


def test_gap_lines():
    assert "不比" in gap_lines({}, rep(CHS={}))
    assert "读不了" in gap_lines(None, rep(CHS={}))
    assert "没有共同的语种" in gap_lines(rep(EN={"text_unresolved": 1}), rep(CHS={"text_unresolved": 1}))
    assert "相同" in gap_lines(rep(CHS={"text_unresolved": 1}), rep(CHS={"text_unresolved": 1}))
    out = gap_lines(rep(CHS={"text_unresolved": 1}), rep(CHS={"text_unresolved": 0}))
    assert "1.0 @ abcdef0123" in out and "    text_unresolved 1 → 0" in out


def _fake_game(out_dir, new):
    def emit(args, snap, stats):  # 像真的 emit 一样覆盖语料目录里的 report.json
        (out_dir / "report.json").write_text(json.dumps(new), encoding="utf-8")
        return dict(new, hard_failures=["停在清单之前"])
    return types.SimpleNamespace(stages=[], emit=emit, summarize=lambda r: "")


def test_cmd_emit_compares_with_report_before_overwrite(tmp_path, capsys):
    (tmp_path / "report.json").write_text(json.dumps(rep(CHS={"text_unresolved": 23})), encoding="utf-8")
    args = types.SimpleNamespace(build=str(tmp_path / "build"), out=str(tmp_path))
    cli.cmd_emit(_fake_game(tmp_path, rep(CHS={"text_unresolved": 0})), args)
    assert "text_unresolved 23 → 0" in capsys.readouterr().out


def test_cmd_emit_survives_broken_previous_report(tmp_path, capsys):
    (tmp_path / "report.json").write_text('{"per_lang": {', encoding="utf-8")  # 上次写到一半
    args = types.SimpleNamespace(build=str(tmp_path / "build"), out=str(tmp_path))
    cli.cmd_emit(_fake_game(tmp_path, rep(CHS={})), args)
    assert "读不了" in capsys.readouterr().out
