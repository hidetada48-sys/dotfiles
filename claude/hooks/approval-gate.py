# -*- coding: utf-8 -*-
"""承認の無い書き換えを止める関門（PreToolUse・2026-10-05 専務承認）。

何のためか：
  専務の決まり「変更前に何をするか説明し、承認を得てから実行する」を、私（Claude）が何度も破った
  （2026-10-05 朝、「直してくれ」を承認と取り違え、日報アプリを書き換えてサーバーへ置いた）。
  そこで、仕組みのファイルの書き換えと日報アプリの組み立て・配置を、専務の直前のご発言に
  承認の言葉が無いかぎり機械で止める。

止めるもの：
  - Edit / Write / NotebookEdit で、仕組みのファイル（PROTECTED）を書き換える
  - Bash で、日報アプリの組み立て・配置（PyInstaller・deploy.py）を行う
  - Bash で、仕組みのファイルの場所を含み、かつ書き込み・消去・差し戻しの操作をする
止めないもの：
  定例業務で作るもの（残作業一覧・レポート・データ・案件台帳・記録）、記憶、読む・調べる・測る作業、一時的な下書き
承認とみなす言葉（専務の直前のご発言1つだけを見る＝次のご発言で切れる）：
  「承認」（「承認を得て」「承認なし」などの言い回しは除く）「進めて」「それでやって」「お願いします」「ok」（2026-10-06 追加）
  「進めろ」（2026-10-17 専務承認で追加。「進めてよろしいでしょうか」への専務のお返事が止められたため）
  「直せ」（2026-10-21 専務指示「直せも承認だ」。「直せる」「直せない」「直せば」は除く）
  「直してくれ」「〜しろ」「やってくれ」だけの依頼は承認とみなさない
会話の流れでの承認（2026-10-29 専務承認・控え帳 10/28「承認という言葉に拘り過ぎている」）：
  私の直前の発言が伺い（「？」「よろしいですか」「ください」「いただければ」など）で終わっていれば、
  そのお返事に受け入れる言い方（はい・いい・それで・直して・消せ・並べろ・〜にしろ など）があれば承認とみなす。
  打ち消し（いや・違う・ではない・だめ・待て・やめ など）・問い返し（「？」で終わる・なぜ）があれば承認としない。
  伺いの無いところでの「直してくれ」「〜しろ」だけの依頼は、今までどおり承認とみなさない（10/5 の再発防止）
噛み砕きの合図（2026-11-07 専務承認）：専務が「/噛み砕き」を打ったら、資料を作るプログラム（各参謀の scripts）の書き換えは通す
  （合図そのものが作り直しの承認。仕組みのファイルは今までどおり伺う。正典＝mino-sakura-hq の docs/噛み砕きの物差し.md）
止めたら exit 2 で理由を私に返し、記録（~/.claude/logs/approval-gate.log）に残す。
"""
import datetime as dt
import json
import os
import re
import sys

HOME = os.path.expanduser("~").replace("\\", "/")

# 仕組みのファイル（パスに含まれていれば対象）。区切りは / にそろえて比べる
PROTECTED = [
    "mino-sakura-hq/apps/", "mino-sakura-hq/tools/", "mino-sakura-hq/lib/", "mino-sakura-hq/.claude/",
    "mino-sakura-hq/CLAUDE.md",
    "/dotfiles/",                                  # ~/.claude/hooks・scripts・settings.json・CLAUDE.md の実体
    "/.claude/hooks/", "/.claude/scripts/", "/.claude/settings", "/.claude/CLAUDE.md", "/.claude/skills/",
]
PROTECTED_RE = [re.compile(r"mino-sakura-hq/[^/]+/scripts/")]   # 各参謀の scripts（sales/scripts など）
# 対象から外すもの（記憶・下書き）
EXEMPT = ["/.claude/projects/", "/AppData/Local/Temp/", "/scratchpad/"]

# Bash で必ず止める操作（日報アプリの組み立て・配置）
ALWAYS_BASH = re.compile(r"PyInstaller|deploy\.py", re.I)
# Bash の書き込み・消去・差し戻しの操作
WRITE_BASH = re.compile(r"(^|[\s;&|(])(tee|sed\s+-i|cp|mv|rm|rmdir|del|copy|move|mkdir|touch|truncate|ln|"
                        r"git\s+(checkout|restore|reset|apply|stash|mv|rm)|Set-Content|Out-File|Remove-Item|Copy-Item|Move-Item)\b", re.I)
# リダイレクト（> や >>）の書き込み先
REDIRECT = re.compile(r"\d?>>?\s*([^\s;&|<>]+)")

# 「了承」も承認（2026-11-30 専務了承・「１，２了承　３止める」を数えず止めた。作る前の確認 deck-gate.py とそろえる）
APPROVE = re.compile(r"了承|承認(する|します|です|だ|で(いい|よい|良い|OK|ok)|。|！|!|\s|$)|^\s*承認|進めて|進めろ|直せ(?![るなばま])|それでやって|お願いします"
                     r"|(?<![A-Za-zＡ-Ｚａ-ｚ])(?:ok|OK|Ok|ｏｋ|ＯＫ|Ｏｋ)(?![A-Za-zＡ-Ｚａ-ｚ])")   # 「ok」も承認（2026-10-06 専務指示）
NOT_APPROVE = re.compile(r"承認を得|承認な[しく]|承認して(から|い?ない)|無承認|承認が(ない|無い)|承認しない"
                         r"|了承しない|了承できない|了承でき(ず|ません)|了承を得")

# 会話の流れでの承認（2026-10-29）：私の直前の発言の最後の行が伺いか
ASK_LINE = re.compile(r"(？|\?|ですか|でしょうか|ますか|ませんか|ください|下さい|お願いします|いただければ|よろしければ)")
# 伺いへのお返事の、受け入れる言い方
YES = re.compile(r"はい|ええ|うん|いい|よい|良い|よし|了解|それで|その(通り|とおり)|頼む|たのむ|どうぞ|お願い|問題ない|構わない|かまわない"
                 r"|[てで](くれ|ください|下さい|ほしい)?(?=[\s。、！!　]|$)"            # 直して・やって・進めてくれ
                 r"|([ろせ]|(?<![そこあど])れ)(?=[\s。、！!　]|$)"                      # 並べろ・消せ・やれ（それ・これ は除く）
                 r"|(?<!だ)[けえ](?=[\s。、！!　]|$)"                                  # 書け・使え（だけ は除く）
                 r"|(?<![ただ])め(?=[\s。、！!　]|$)", re.M)                           # 組み込め・読め・進め（ため・だめ は除く。やめ・止め は打ち消しの NO で止まる）＝2026-12-05 専務承認（「組み込め」を数えず止めた）
# 打ち消し・問い返し
# 控え帳の削除のはっきりした指示（2026-11-03 専務承認・案1）：「控え帳　1件目は削除」のように、
# 控え帳と削除・消す を同じご発言で言われたら、伺わずに控え帳を書き換えてよい（控え帳のファイルに限る）
HIKAECHO = "/hikaecho/"
HIKAECHO_DELETE = re.compile(r"削除|消し|消せ|消して|消す")
NO = re.compile(r"いや|いいえ|違う|違い|ちがう|ではな|じゃな|だめ|ダメ|駄目|待て|待って|まって|やめ|止め|ストップ|まだ"
                r"|不要|いらな|要らな|なぜ|なんで|どうして")
# 噛み砕きの合図（2026-11-07 専務承認・案2）：専務が「/噛み砕き」（または /kamikudaki）を打ったら、分からない所を
#   噛み砕きの物差しで作り直す指示そのもの＝承認。通すのは資料を作るプログラム（各参謀の scripts）の書き換えだけ
#   （仕組みのファイル＝tools・lib・apps・.claude・dotfiles は今までどおり伺う）
SIGNAL = re.compile(r"<command-name>/(?:噛み砕き|kamikudaki)</command-name>")
# クオリティ診断へのお答え（2026-11-09 専務承認・控え帳 11/9 13:41「診断なし」「作れ」の二度手間・案2）：
#   エクセル・スライド資料を作る伺いには同じ文でクオリティ診断を入れる決まり（11/4）なので、診断へのお答えは作る伺いへのお答え＝承認。
#   作る前の確認（deck-gate.py）は「診断なし」で通るのに、この確認は「作れ」などが無いと止め、専務に2回お返事いただいていた
DIAG = re.compile(r"(クオリティ)?診断(は|を)?(あてず|当てず|あてない|当てない|なし|無し|不要|いらない|要らない)"
                  r"|体裁だけ|体裁と中身|A[＋+]B|[①②]")


def norm(p):
    return (p or "").replace("\\", "/")


def protected(path):
    p = norm(path)
    if any(e in p for e in EXEMPT):
        return False
    return any(k in p for k in PROTECTED) or any(r.search(p) for r in PROTECTED_RE)


def last_exchange(transcript):
    """専務の直前のご発言（ツールの結果や仕組みの差し込みは除く）と、その前の私の最後の発言を返す"""
    try:
        lines = open(transcript, encoding="utf-8").read().splitlines()
    except Exception:
        return None, ""
    user = None
    for line in reversed(lines):
        try:
            e = json.loads(line)
        except Exception:
            continue
        c = (e.get("message") or {}).get("content")
        if user is not None:
            # ご発言より前の、私の最後の文（ツールを呼ぶだけの発言は飛ばす）
            if e.get("type") == "assistant" and isinstance(c, list):
                t = "".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
                if t.strip():
                    return user, t
            elif e.get("type") == "user" and not e.get("isMeta") and not e.get("isCompactSummary") and user_text(c):
                return user, ""                                   # 私の発言を挟まずに次のご発言が来た
            continue
        # 2026-12-02：会話の自動要約（引き継ぎのまとめ）は私の文を含むので、専務のお言葉に数えない
        if e.get("type") != "user" or e.get("isMeta") or e.get("isCompactSummary"):
            continue
        user = user_text(c)
        # 2026-12-24：手順書（スキル）を読み込んだときに差し込まれる本文は、専務のお言葉に数えない
        # （専務の「１良い　２良い」のあとに手順書を読み込み、本文を直前のご発言と取り違えて止めた）
        if user and user.lstrip().startswith("Base directory for this skill:"):
            user = None
    return user, ""


def user_text(c):
    """ご発言の文（ツールの結果なら None）"""
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        if any(b.get("type") == "tool_result" for b in c if isinstance(b, dict)):
            return None
        return "".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text") or None
    return None


def asked(prev):
    """私の発言の最後の行が伺いか（飾りの記号は外して見る）"""
    rows = [re.sub(r"[*_`#>]", "", r).strip() for r in (prev or "").splitlines()]
    rows = [r for r in rows if r]
    return bool(rows) and bool(ASK_LINE.search(rows[-1]))


def approved(text, prev=""):
    if not text:
        return False
    # 否定の言い回しを消してから、承認の言葉を探す
    if APPROVE.search(NOT_APPROVE.sub("", text)):
        return True
    # 会話の流れ：私の伺いへの、受け入れるお返事（打ち消し・問い返しは除く）
    if not asked(prev):
        return False
    if diag_answer(text, prev):
        return True
    reply = text.strip()
    if reply.endswith(("？", "?")) or NO.search(reply):
        return False
    return bool(YES.search(reply))


def diag_answer(text, prev):
    """診断を入れた私の伺いへの、クオリティ診断のお答え（診断なし・体裁だけ・体裁と中身・①・②）か。
    打ち消し（「診断なしはだめだ」「いや待て」）・問い返しは除く（2026-11-09 専務承認）"""
    if "診断" not in (prev or ""):
        return False
    t = (text or "").strip()
    if not t or t.endswith(("？", "?")) or not DIAG.search(t):
        return False
    return not NO.search(DIAG.sub("", t))     # 「診断不要」の「不要」を打ち消しと取り違えないよう、お答えの言葉を外して見る


def hikaecho_delete(text):
    """控え帳の削除をはっきり指示されたか（控え帳と、削除・消す が同じご発言にあり、打ち消しが無い）"""
    if not text or "控え帳" not in text:
        return False
    if re.search(r"いや|違う|ではな|じゃな|だめ|ダメ|待て|待って|やめ|消さない|削除しない", text):
        return False
    return bool(HIKAECHO_DELETE.search(text))


def full(w, cwd):
    """相対パスは作業フォルダからの位置にする（~ はホームに置き換える）"""
    # $TEMP などの置き場の名前は実際のフォルダの場所に置き換える（2026-10-05：日報アプリのフォルダで
    # 「$TEMP/sim.py」への書き込みを、日報アプリのファイルの書き換えと取り違えた）
    w = norm(os.path.expandvars(w.strip("\"'"))).replace("~", HOME)
    if cwd and not re.match(r"^([A-Za-z]:)?/", w):
        w = cwd.rstrip("/") + "/" + w
    return w


def target(tool, inp, cwd=""):
    """止める対象なら、何をしようとしているかの説明を返す（対象外なら空）"""
    if tool in ("Edit", "Write", "NotebookEdit", "MultiEdit"):
        p = inp.get("file_path") or inp.get("notebook_path") or ""
        return f"{p} の書き換え" if protected(p) else ""
    if tool == "Bash":
        cmd = norm(inp.get("command", ""))
        if ALWAYS_BASH.search(cmd):
            return "日報アプリの組み立て・サーバーへの配置"
        for dst in REDIRECT.findall(cmd):
            if protected(full(dst, cwd)):
                return f"{dst} への書き込み（Bash）"
        if WRITE_BASH.search(cmd):
            words = re.findall(r"[^\s\"'<>|;&]+", cmd)
            hit = [w for w in words if not w.startswith("-") and protected(full(w, cwd))]
            if hit:
                hit.sort(key=lambda w: not ("/" in w or "." in w))     # 説明にはファイルらしい語を出す（「sed」などの命令名を出さない）
                return f"{hit[0]} への書き込み・消去・差し戻し（Bash）"
    return ""


def signal_ok(tool, inp, text):
    """噛み砕きの合図のあとで、資料を作るプログラム（各参謀の scripts）を Edit・Write で書き換えるときだけ通す"""
    if not text or not SIGNAL.search(text) or tool not in ("Edit", "Write", "MultiEdit"):
        return False
    p = norm(inp.get("file_path") or "")
    return any(r.search(p) for r in PROTECTED_RE) and not any(k in p for k in PROTECTED)


# 作業用の一覧（2026-11-17 専務承認・控え帳 11/16 12:03）：「リストアップして」「一覧にして」のご依頼そのものを承認と数える。
#   通すのは、中身に「作業用の一覧：<マスターの名前>」の印がある資料を作るプログラム（各参謀の scripts）の Edit・Write だけ
#   （マスター・台帳・業務DBの中身をそのまま並べる一覧は分析ではないので、作ってよいかを伺わない）
LIST_REQ = re.compile(r"リストアップ|一覧に(して|しろ|しておけ)|リストに(して|しろ)|書き出して|書き出せ")


def work_list_ok(tool, inp, text):
    if not text or not LIST_REQ.search(text) or NO.search(text) or tool not in ("Edit", "Write", "MultiEdit"):
        return False
    p = norm(inp.get("file_path") or "")
    if not any(r.search(p) for r in PROTECTED_RE) or any(k in p for k in PROTECTED):
        return False
    body = (inp.get("content") or "") + (inp.get("new_string") or "") + "".join(
        e.get("new_string", "") for e in inp.get("edits") or [] if isinstance(e, dict))
    try:
        body += open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    except Exception:
        pass
    return bool(re.search(r"作業用の一覧：[ \t　]*[^\s]", body))


def log(msg):
    try:
        d = os.path.join(os.path.expanduser("~"), ".claude", "logs")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "approval-gate.log"), "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}\t{msg}\n")
    except Exception:
        pass


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    what = target(data.get("tool_name", ""), data.get("tool_input") or {}, norm(data.get("cwd", "")))
    if not what:
        return 0
    text, prev = last_exchange(data.get("transcript_path", ""))
    if HIKAECHO in what and hikaecho_delete(text):
        log(f"通した（控え帳の削除のご指示）\t{what}")
        return 0
    if signal_ok(data.get("tool_name", ""), data.get("tool_input") or {}, text):
        log(f"通した（噛み砕きの合図）\t{what}")
        return 0
    if work_list_ok(data.get("tool_name", ""), data.get("tool_input") or {}, text):
        log(f"通した（作業用の一覧のご依頼）\t{what}")
        return 0
    if approved(text, prev):
        log(f"通した\t{what}")
        return 0
    log(f"止めた\t{what}")
    sys.stderr.write(
        f"[承認の関門] {what} は、専務の承認が無いため止めました。\n"
        "何をするか（どのファイルをどう直すか・サーバーへ置くか）を専務に示し、"
        "伺ったあとの受け入れるお返事（承認・はい・直して・消せ・〜にしろ など）をいただいてから実行してください。"
        "伺う前の「直してくれ」だけの依頼は承認ではありません。伺いで「承認とお返事ください」と言葉を指定しないでください。\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
