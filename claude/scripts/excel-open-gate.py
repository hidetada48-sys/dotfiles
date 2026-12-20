# -*- coding: utf-8 -*-
"""エクセルを開く前の点検（PreToolUse / Bash）。2026-09-18 専務指示・2026-10-21 クオリティ診断に改めた。

Claude がエクセルを開くコマンド（start / xdg-open / Invoke-Item / explorer）を出したら、
エクセルの受付（tools/xlsx_opener.py の openable）と同じ判定で、開いてよいかを見る。
- クオリティ診断（①か②）を伺って作った・直したエクセルで、合格前の物 → 開かせない（exit 2）
- 定例の作り直し・過去の分析・原本は止めない（9/18 の「今日作った物は体裁検査の合格印が要る」はやめた）
- tools/xlsx_opener.py を持たないリポジトリのエクセルは対象外
★定例業務のエクセルを作るプログラムを、開かない合図を付けて流す命令も止める（2026-12-21・両OS）
正典：mino-sakura-hq docs/plans/2026-10-21-クオリティ診断の作り方（案）.md
"""
import datetime as dt
import json
import os
import re
import shlex
import sys
import tempfile
from pathlib import Path

# 実際にエクセルを開くコマンドの形だけ（2026-09-18：Pythonの open( に反応して誤って止めたため絞った）
OPEN_WORDS = re.compile(r"(cmd(\.exe)?\s+/+c\s+start\b|\bstart\s+\"\"|xdg-open\s|Invoke-Item\s|explorer(\.exe)?\s)", re.I)


def xlsx_paths(cmd):
    """コマンド文字列からエクセルのパスを取り出す（引用符あり・なし両方）"""
    found = re.findall(r'"([^"]+\.xlsx)"', cmd) + re.findall(r"'([^']+\.xlsx)'", cmd)
    rest = re.sub(r'"[^"]*"|\'[^\']*\'', " ", cmd)
    found += re.findall(r"(\S+\.xlsx)\b", rest)
    return found


# ★定例業務のエクセルを作るプログラム（作ったパソコンで自動で開く＝lib/auto_open.py・2026-11-04 専務承認）
# 2026-12-21 専務「両方直せ」（控え帳 12/21「自動でエクセルが起動しなかった」）：
# Claude が開かない合図（MINO_NO_OPEN・--no-open）を付けて流すと開かなかったため、その命令を止める
TEIREI_PROGRAMS = re.compile(
    r"(nisshi|stock_month_end|freight_calc|freight_profit|juyu_weekly_report|build_genryo_analysis"
    r"|build_chem_cost|fetch_chem_ledger|genryo_zaiko|sludge_monthly|build_sludge_analysis)\.py")
NO_OPEN = re.compile(r"MINO_NO_OPEN|--no-open")
# 例外：試しのコピーに出すとき（一時フォルダ）・専務がその会話で開くなとおっしゃったとき
TRIAL_PLACE = re.compile(r"scratchpad|AppData[\\/]+Local[\\/]+Temp|/tmp/", re.I)
SENMU_NO_OPEN = re.compile(r"開くな|開かない(で|ように|でいい|でよい)|開かなくて(いい|よい)|立ち上げるな|起動するな")


def last_prompt(data):
    """専務の直近のお尋ね（注意書きのフックが会話ごとに控えた物・無ければ全会話で1つの物）"""
    state = Path.home() / ".claude" / "state"
    sid = str(data.get("session_id") or "")
    for f in ([state / "last_prompt" / f"{sid}.txt"] if sid else []) + [state / "last_prompt.txt"]:
        try:
            return f.read_text(encoding="utf-8")
        except Exception:
            continue
    return ""


def no_open_violation(cmd, data):
    """定例業務のエクセルを、開かない合図を付けて作る命令か（例外に当たれば None）"""
    if not (TEIREI_PROGRAMS.search(cmd) and NO_OPEN.search(cmd)):
        return None
    if TRIAL_PLACE.search(cmd) or SENMU_NO_OPEN.search(last_prompt(data)):
        return None
    return ("[定例のエクセル] 定例業務のエクセルは、作ったパソコンで自動で開く決まりです（2026-11-04 専務承認）。\n"
            "  開かない合図（MINO_NO_OPEN=1・--no-open）を外して流してください。\n"
            "  合図を付けてよいのは、試しのコピー（一時フォルダ）に出すときと、専務がその会話で「開くな」とおっしゃったときだけ（2026-12-21）。\n")


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))   # 日本語パスを文字化けさせない
    except Exception:
        return 0
    cmd = (data.get("tool_input") or {}).get("command") or ""
    msg = no_open_violation(cmd, data)
    if msg:
        sys.stderr.write(msg)
        return 2
    if os.name != "nt":
        return 0   # 開く前の関門はWindowsだけ。Linuxでは止めない（専務指示 2026-09-19）
    if ".xlsx" not in cmd or not OPEN_WORDS.search(cmd):
        return 0
    cwd = Path(data.get("cwd") or os.getcwd())
    bad = []
    for raw in xlsx_paths(cmd):
        p = Path(raw.replace("\\\\", "\\"))
        if not p.is_absolute():
            p = cwd / p
        if not p.exists():
            continue
        # 受付を持つリポジトリか（親をたどって tools/xlsx_opener.py を探す）
        repo = next((d for d in [p.parent, *p.parents] if (d / "tools" / "xlsx_opener.py").exists()), None)
        if repo is None:
            continue
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("xlsx_opener", repo / "tools" / "xlsx_opener.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            code, _, msg, _ = mod.openable(os.path.relpath(p, repo).replace("\\", "/"))
        except Exception:
            continue   # 判定のプログラムが読めないときは止めない
        if code != 200:
            bad.append(f"{msg}（python tools/check_deck.py で採点する）")
    if bad:
        sys.stderr.write(
            "[クオリティ診断] このエクセルは合格前のため開けません。\n  "
            + "\n  ".join(bad) + "\n"
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
