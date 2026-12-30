# -*- coding: utf-8 -*-
"""スライド資料・エクセルの書き込みの前の確認＝クオリティ診断（PreToolUse・2026-10-19 承認・2026-10-21 クオリティ診断を足した）。

クオリティ診断（2026-10-21 専務承認）：
  スライド資料・エクセルを新しく作る・直すときは、私が「クオリティ診断」で ①体裁だけ（A）か ②体裁と中身（A＋B）かを伺い、
  専務のお答えがあるまで書き込みを止める。お答えは対象ごとに mino-sakura-hq の .deck_stamps/診断/ に控え、
  採点（tools/check_deck.py）・エクセルの受付・ページ作りがその控えで①か②か・対象かを見分ける。
  専務の判断の合格印（check_deck.py --decide）は、指摘の一覧をお出ししたあとに専務のお答えが無ければ止める
  （2026-11-16 専務承認。旧 妥協の合格印 --accept＝3回届かなければ理由と妥協案のレポートで伺う、はやめた）。
  エクセルを作るプログラムは、新しく書くときも直すときも対象（定例の作り直し＝プログラムを流すだけは対象外）。


何のためか：
  説明資料（スライド形式）を一発目から見本（抄紙日報の評価と要因）の水準で作るため、
  作り始める前の手順を機械で守らせる（正典＝mino-sakura-hq の docs/説明資料の物差し.md）。
  10/19 の塩化アルミの説明資料は見本も物差しも読まずに作り、4回やり直して約6時間40分かかった。

止める条件（スライド資料の書き込みのとき）：
  0. クオリティ診断（①か②）を伺っていない、または専務のお答えが無い（2026-10-21）
  1. この会話で見本（2026-10-17_抄紙日報の評価と要因_説明資料_見本.md）を読んでいない
  2. この会話で説明資料の手順書（setsumei-shiryo スキル）を使っていない
  3. 新しく作るとき：私が「事前の見立て」か、クオリティ診断を入れた作る伺いをお出ししたあとに、専務の承認のお返事が無い
     （2026-11-04 専務承認：書き換え前の確認と同じく会話の流れで受け取る＝作れ・はい・それで・〜にしろ なども承認）
対象：
  - Edit / Write / MultiEdit で、名前に「説明資料」を含みスライドの形（<section）の md
    （2026-10-21 から日付で外さない＝過去の資料も直すときは対象。名前に「スライド資料」を含む物も対象）
  - Bash で、中身に「説明資料」と「<section」を含む python のプログラムを動かす（資料を作るプログラム）
エクセル（2026-10-20 専務承認・物差しをエクセルへ広げる）：
  - Edit / Write / MultiEdit で、エクセルを作る python のプログラム（中身に openpyxl と .xlsx を含む）を
    新しく書くとき・直すとき（2026-10-21 クオリティ診断で、直すときも対象にした）
  - 止める条件＝上の 0・1・2 に加え、この会話でエクセルの見本（原料仕入分析）の画像を見ていない。新しく書くときは 3 も
  - 定例業務の作り直し（プログラムを流すだけ）は止めない
既にある物の直し・お尋ねの答え（2026-10-23 専務承認）：
  - 既にある資料の md・エクセルを作る既にあるプログラムの直し、書き出す先の資料が既にあるプログラムの実行（"修正"）と、
    中身に「元の資料：<既にある md>」と書いた資料・プログラム（"派生"＝既にある資料へのお尋ねに答える資料）は、
    クオリティ診断・見本・事前の見立てを求めず、元の資料のクオリティのまま作る。手順書を使ったかだけ見る。控えも付けない
1回のお返事で通す（2026-11-09 専務承認・控え帳 11/9 13:41「診断なし」「作れ」の二度手間・案2）：
  - 診断のお答え（診断なし・体裁だけ など）は、書き換え前の確認（approval-gate.py）でも承認と数える
  - 「診断なし」は打ち消し・問い返しのお言葉では数えない。新しく作るときは、診断なしでも作る伺いへのお返事を求める
  - エクセルを作る新しいプログラムでも、中身に「元の資料：<既にある .py か .xlsx>」と書いた物は"派生"（診断を伺わない）
止めたら exit 2 で理由を私に返し（専務の画面には出ない）、記録（~/.claude/logs/deck-gate.log）に残す。
"""
import datetime as dt
import json
import os
import re
import sys

START = "2026-10-20"
SAMPLE = "抄紙日報の評価と要因_説明資料_見本"
SKILL = "setsumei-shiryo"
# 説明資料を扱う仕組みのプログラム自身は、資料を作るプログラムとして数えない
EXEMPT_PY = ("check_deck.py", "report_html.py", "precheck-answer.py", "check_links.py", "check_commit.py", "deck-gate.py",
             "check_excel.py", "xlsx_opener.py", "excel_style.py", "print_xlsx.py", "analysis_glossary.py")
EXCEL_SAMPLE = "原料仕入分析"   # エクセルの見本（見せ方と体裁）＝この名前の画像（excel_check/原料仕入分析/…jpg）を見たか

APPROVE = re.compile(r"了承|承認(する|します|です|だ|で(いい|よい|良い|OK|ok)|。|！|!|\s|$)|^\s*承認|進めて|進めろ|それでやって"
                     r"|お願いします|作って|作れ(?![るなばま])|(?<![A-Za-zＡ-Ｚａ-ｚ])(?:ok|OK|Ok|ｏｋ|ＯＫ|Ｏｋ)(?![A-Za-zＡ-Ｚａ-ｚ])")
NOT_APPROVE = re.compile(r"承認を得|承認な[しく]|承認して(から|い?ない)|無承認|承認が(ない|無い)|承認しない|了承しない|了承できない|了承でき(ず|ません)")
# 「診断なし」のお答え（2026-10-22 専務指示）
NO_DIAG = re.compile(r"(クオリティ)?診断(は|を)?(あてず|当てず|あてない|当てない|なし|無し|不要|いらない|要らない)")


def _load_approval_gate():
    """書き換え前の確認（approval-gate.py）の承認の判定を借りる（2026-11-04 専務承認・控え帳 11/4 夜
    「これ直したよな くだらない」＝10/29 に会話の流れで承認を受け取るよう直したのは approval-gate.py だけで、
    このプログラムは決まった言葉の一覧のまま残り「作れ」を数えなかった）。読めないときは None（下の言葉の一覧だけで見る）"""
    try:
        import importlib.util
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "approval-gate.py")
        spec = importlib.util.spec_from_file_location("approval_gate", f)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    except Exception:
        return None


AG = _load_approval_gate()


def is_approval(text, prev=""):
    """専務のお返事が承認か＝書き換え前の確認と同じ判定（決まった言葉、または私の伺いへの受け入れるお返事）"""
    if AG is not None:
        return AG.approved(text, prev) or bool(APPROVE.search(NOT_APPROVE.sub("", text or "")))
    return bool(APPROVE.search(NOT_APPROVE.sub("", text or "")))


def is_refusal(text):
    """打ち消し・問い返し（承認の取り消しとみなす）"""
    t = (text or "").strip()
    if t.endswith(("？", "?")):
        return False   # 問い返しは承認でも取り消しでもない
    return bool(AG.NO.search(t)) if AG is not None else False


def norm(p):
    return (p or "").replace("\\", "/")


def is_deck_name(path):
    name = os.path.basename(norm(path))
    if ("説明資料" not in name and "スライド資料" not in name) or not name.endswith(".md"):
        return False
    return True   # 2026-10-21 クオリティ診断：過去の資料も直すときは対象（日付で外さない）


def read(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""


def full(w, cwd):
    w = norm(os.path.expandvars(w.strip("\"'"))).replace("~", norm(os.path.expanduser("~")))
    if cwd and not re.match(r"^([A-Za-z]:)?/", w):
        w = cwd.rstrip("/") + "/" + w
    return w


def excel_target(tool, inp, cwd):
    """エクセルを作るプログラムの書き込みなら (説明, 新しく作るか, "excel")"""
    p = inp.get("file_path") or ""
    if tool not in ("Edit", "Write", "MultiEdit") or not p.endswith(".py") or os.path.basename(p) in EXEMPT_PY:
        return None
    exists = os.path.isfile(p)
    body = (inp.get("content") or "") + (inp.get("new_string") or "") + "".join(
        e.get("new_string", "") for e in inp.get("edits") or [] if isinstance(e, dict))
    src = body + (read(p) if exists else "")
    if "openpyxl" not in src or ".xlsx" not in src:
        return None
    root = repo_root(os.path.dirname(norm(p)) or cwd)   # クオリティ診断を持つリポジトリ（mino-sakura-hq）のプログラムだけ
    if not root or not os.path.isfile(root + "/tools/check_deck.py"):
        return None
    return (f"エクセルを作るプログラム {os.path.basename(norm(p))} の書き込み", not exists, "excel")


def derived_from(src, start, exts=("md",)):
    """既にある資料へのお尋ねに答える資料か＝中身に「元の資料：<既にある md>」の印があり、その md が実在する（2026-10-23 専務承認）。
    エクセルを作るプログラムは exts=("py", "xlsx")＝既にあるプログラムかエクセルと同じ作りか（2026-11-09 専務承認）"""
    for m in re.finditer(r"元の資料：\s*([^\s<>\"'）)]+\.(" + "|".join(exts) + r"))(?![A-Za-z0-9_])", src or ""):
        p = norm(m.group(1))
        root = repo_root(start) or repo_root(os.getcwd())
        for c in (p, (root + "/" + p) if root else ""):
            if c and os.path.isfile(c):
                return p
    return ""


def work_list(src):
    """作業用の一覧か＝中身に「作業用の一覧：<マスターの名前>」の印がある（2026-11-17 専務承認・控え帳 11/16 12:03）。
    マスター・台帳・業務DBの中身をそのまま並べる一覧は分析ではないので、作ってよいかもクオリティ診断も伺わない
    （「マスターに登録されているとおりリストアップすればいいだろ　何を質問する必要があるんだ」）"""
    return bool(re.search(r"作業用の一覧：[ \t　]*[^\s]", src or ""))


def target(tool, inp, cwd):
    """対象なら (説明, 新しく作るか, 種類, 修正か派生か) を返す。対象外なら None
    修正か派生か＝既にある資料・プログラムを直す（"修正"）、または既にある資料へのお尋ねに答える資料を作る（"派生"＝「元の資料：」の印）。
    この2つは元の資料のクオリティのまま作ればよいので、クオリティ診断と事前の見立てを求めない（2026-10-23 専務承認
    「すでにある物に対する質問や修正は元のクオリティのまま作ればいいに決まっている　クオリティ診断に対するルールを変えろ」）"""
    if tool in ("Edit", "Write", "MultiEdit"):
        p = inp.get("file_path") or ""
        if not is_deck_name(p):
            hit = excel_target(tool, inp, cwd)
            if not hit:
                return None
            if not hit[1]:
                return hit + ("修正",)
            body0 = (inp.get("content") or "") + (inp.get("new_string") or "") + "".join(
                e.get("new_string", "") for e in inp.get("edits") or [] if isinstance(e, dict))
            if work_list(body0):
                return hit + ("作業用",)
            # 新しく作るプログラムでも、既にある物と同じ作り（中身に「元の資料：<既にある .py か .xlsx>」）なら
            # 元のクオリティのまま作る＝"派生"（2026-11-09 専務承認・控え帳 11/9 13:41 案2。
            # 例＝アイカワ運輸・櫻井商事の照合表は 11/7 に「エスラインと同じ作り」と決まっていた）
            body = (inp.get("content") or "") + (inp.get("new_string") or "") + "".join(
                e.get("new_string", "") for e in inp.get("edits") or [] if isinstance(e, dict))
            return hit + ("派生" if derived_from(body, os.path.dirname(norm(p)) or cwd, ("py", "xlsx")) else "",)
        exists = os.path.isfile(p)
        body = (inp.get("content") or "") + (inp.get("new_string") or "") + "".join(
            e.get("new_string", "") for e in inp.get("edits") or [] if isinstance(e, dict))
        if "<section" not in body and "<section" not in (read(p) if exists else ""):
            return None
        fix = "修正" if exists else ("派生" if derived_from(body, os.path.dirname(norm(p)) or cwd) else "")
        return (f"{os.path.basename(norm(p))} の書き込み", not exists, "deck", fix)
    if tool == "Bash":
        cmd = norm(inp.get("command", ""))
        for w in re.findall(r"[^\s\"'<>|;&]+\.py", cmd):
            if os.path.basename(w) in EXEMPT_PY:
                continue
            prog = full(w, cwd)
            src = read(prog)
            if ("説明資料" in src or "スライド資料" in src) and "<section" in src:
                fix = ""
                if derived_from(src, os.path.dirname(prog) or cwd):
                    fix = "派生"
                else:
                    md = deck_md_in(src)
                    root = repo_root(os.path.dirname(prog)) or repo_root(cwd)   # 一時フォルダのプログラムは作業中のリポジトリで見る
                    if md and root and os.path.isfile(md if re.match(r"^([A-Za-z]:)?/", md) else root + "/" + md):
                        fix = "修正"   # 書き出す先の資料が既にある＝作り直し・直し
                return (f"スライド資料を作るプログラム {os.path.basename(w)} の実行", False, "deck", fix)
    return None


def events(transcript):
    out = []
    try:
        lines = open(transcript, encoding="utf-8").read().splitlines()
    except Exception:
        return out
    for line in lines:
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


def blocks(e):
    c = (e.get("message") or {}).get("content")
    if isinstance(c, str):
        return [{"type": "text", "text": c}]
    return [b for b in c or [] if isinstance(b, dict)]


def read_sample(evs):
    """この会話で見本を読んだか（Read か、見本の名前を含む Bash）"""
    for e in evs:
        if e.get("type") != "assistant":
            continue
        for b in blocks(e):
            if b.get("type") != "tool_use":
                continue
            inp = b.get("input") or {}
            if b.get("name") == "Read" and SAMPLE in norm(inp.get("file_path", "")):
                return True
            if b.get("name") == "Bash" and SAMPLE in inp.get("command", ""):
                return True
    return False


def saw_excel_sample(evs):
    """この会話でエクセルの見本（原料仕入分析）の画像を開いたか"""
    for e in evs:
        if e.get("type") != "assistant":
            continue
        for b in blocks(e):
            if b.get("type") == "tool_use" and b.get("name") == "Read":
                f = norm((b.get("input") or {}).get("file_path", ""))
                if EXCEL_SAMPLE in f and f.lower().endswith((".jpg", ".png")):
                    return True
    return False


def used_skill(evs):
    for e in evs:
        if e.get("type") != "assistant":
            continue
        for b in blocks(e):
            if b.get("type") == "tool_use" and b.get("name") == "Skill" and SKILL in str((b.get("input") or {}).get("skill", "")):
                return True
    return False


def user_text(e):
    """専務のご発言（ツールの結果や仕組みの差し込みは除く）。違えば None"""
    if e.get("type") != "user" or e.get("isMeta"):
        return None
    # 2026-12-02 専務「クオリティ診断実施しろ」：会話の自動要約（引き継ぎのまとめ）は私の文を含むので、専務のお言葉に数えない
    if e.get("isCompactSummary") or e.get("isVisibleInTranscriptOnly"):
        return None
    bs = blocks(e)
    if any(b.get("type") == "tool_result" for b in bs):
        return None
    t = "".join(b.get("text", "") for b in bs if b.get("type") == "text")
    return t or None


def repo_root(start):
    """そのファイル（またはフォルダ）が入っているリポジトリの一番上（.git のある所）。無ければ "" """
    d = norm(start)
    for _ in range(12):
        if d and os.path.isdir(d.rstrip("/") + "/.git"):
            return d.rstrip("/")
        nd = os.path.dirname(d.rstrip("/"))
        if not nd or nd == d:
            break
        d = nd
    return ""


def rel_in(root, path):
    p = norm(path)
    return p[len(root) + 1:] if root and p.startswith(root + "/") else p


def excel_names(src):
    """作るプログラムに書かれたエクセルの名前（{…} は * に置き換える）＝受付がそのエクセルを対象と見分けるために控える"""
    out = []
    for m in re.findall(r"[\"']([^\"'\n]*?\.xlsx)[\"']", src):
        n = re.sub(r"\{[^}]*\}", "*", os.path.basename(norm(m)))
        if n and n != ".xlsx" and n not in out:
            out.append(n)
    return out


def deck_md_in(src):
    """スライド資料を作るプログラムに書かれた md の相対パス（最初の1つ）"""
    found = [norm(m) for m in re.findall(r"[\"']([^\"'\n]*(?:説明資料|スライド資料)[^\"'\n]*\.md)[\"']", src)
             if "見本" not in m]   # 見た目の決まりを読む見本は除く（書き出す先の md を選ぶ）
    return found[0] if found else ""


def diagnosis(evs):
    """私が「クオリティ診断」を伺ったあとの、専務の ①② のお答え。(①|②|なし|"", 専務の言葉)
    専務が「診断はあてずに」「診断なし」と言われた会話は「なし」＝止めず、控えも付けない（2026-10-22 専務指示）"""
    # 2026-11-09 専務承認（控え帳 11/9 13:41・案2）：打ち消し（「診断なしはだめだ」「いや待て」）や問い返しのお言葉は数えない
    for e in evs:
        t = user_text(e)
        if t and NO_DIAG.search(t) and not t.strip().endswith(("？", "?")) and not (
                AG is not None and AG.NO.search(NO_DIAG.sub("", t))):
            return "なし", t.strip()[:80]
    # 2026-11-04 専務承認（案3）：会話の中のいちばん新しいお答えを使う。私が伺う前のお言葉（「クオリティ診断は体裁だけでいいからな」）も数え、
    # 私が後でもう一度「クオリティ診断」と書いても前のお答えを捨てない。①②の記号だけは私が伺ったあとのお返事に限る（ほかの意味の①②と取り違えない）
    asked = False
    found = ("", "")
    prev = ""          # 専務のお返事の直前の私の発言（番号だけのお返事が、診断の伺いへのお答えかを見る）
    for e in evs:
        if e.get("type") == "assistant":
            mine = "".join(b.get("text", "") for b in blocks(e) if b.get("type") == "text")
            if mine.strip():
                prev = mine
            if "クオリティ診断" in mine:
                asked = True
            continue
        t = user_text(e)
        if not t:
            continue
        words = [("体裁だけ", "①"), ("体裁と中身", "②"), ("A＋B", "②"), ("A+B", "②")]
        if asked:
            words += [("①", "①"), ("②", "②")]
        hits = [(t.find(k), v) for k, v in words if k in t]
        # 直前に診断を伺ったときは、番号だけ（１・2番 など）と「両方」（体裁も中身も）のお返事も数える
        # （2026-12-30 専務「直せ」＝「両方」「２」とお答えいただいたのに②と読めず、2回伺い直した）
        if not hits and "クオリティ診断" in prev:
            m = re.fullmatch(r"\s*([1１2２])\s*番?\s*(?:で|に|だ|です|にしろ|でいい|でよい)?[。．.]?\s*", t)
            if m:
                hits = [(0, "①" if m.group(1) in "1１" else "②")]
            elif "両方" in t:
                hits = [(t.find("両方"), "②")]
        if hits:
            found = (min(hits)[1], t.strip()[:80])
    return found


def save_record(root, key, kind, mode, said, src):
    """クオリティ診断の控え（mino-sakura-hq の .deck_stamps/診断/）。同じ診断なら不合格の回数を引き継ぐ"""
    if not root or not os.path.isfile(root + "/tools/check_deck.py"):
        return
    d = root + "/.deck_stamps/診断"
    os.makedirs(d, exist_ok=True)
    f = d + "/" + key.replace("/", "__") + ".json"
    old = {}
    try:
        old = json.loads(read(f) or "{}")
    except ValueError:
        pass
    rec = {"対象": key, "種類": kind, "診断": mode, "専務のお答え": said,
           "日時": f"{dt.datetime.now():%Y-%m-%d %H:%M}",
           "不合格の回数": old.get("不合格の回数", 0) if old.get("診断") == mode else 0}
    if kind == "excel":
        rec["名前"] = sorted(set(old.get("名前", [])) | set(excel_names(src)))
        rec["エクセル"] = old.get("エクセル", [])
    with open(f, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, indent=1) + "\n")


def agreed_after(evs, *words):
    """私が words のどれかを含む文をお出ししたあとに、専務の承認のお返事があるか（2026-11-04 専務承認・案3）。
    承認の判定は書き換え前の確認と同じ（決まった言葉、または私の伺いへの受け入れるお返事＝作れ・はい・それで・〜にしろ など）。
    最初にお出ししたあとの専務のお返事のうち、いちばん新しい「承認」か「打ち消し」で決める（問い返しは数えない）"""
    first = next((i for i, e in enumerate(evs) if e.get("type") == "assistant" and any(
        b.get("type") == "text" and any(w in b.get("text", "") for w in words) for b in blocks(e))), -1)
    if first < 0:
        return False
    prev, state = "", False
    for e in evs[first:]:
        if e.get("type") == "assistant":
            t = "".join(b.get("text", "") for b in blocks(e) if b.get("type") == "text")
            if t.strip():
                prev = t          # 専務のお返事の直前の私の発言（伺いで終わっているかを見る）
            continue
        t = user_text(e)
        if not t:
            continue
        if is_approval(t, prev):
            state = True
        elif is_refusal(t):
            state = False
    return state


def answered_after(evs, word):
    """私が word を含む文を最後にお出ししたあとに、専務のお答え（打ち消し・問い返し以外）があるか（2026-11-16 専務承認・案4）。
    指摘の一覧へのお答えは「1と3を直せ」「全部このまま」などで、承認の言葉とは限らないため、お答えがあれば数える。
    最後にお出しした一覧で見る＝仕組みの説明で「指摘の一覧」と書いた前のお返事を、一覧へのお答えと取り違えない"""
    first = max((i for i, e in enumerate(evs) if e.get("type") == "assistant" and any(
        b.get("type") == "text" and word in b.get("text", "") for b in blocks(e))), default=-1)
    if first < 0:
        return False
    state = False
    for e in evs[first:]:
        t = user_text(e)
        if not t or t.strip().endswith(("？", "?")):
            continue
        state = not is_refusal(t)
    return state


def senmu_said_same(evs):
    """専務がこの会話で「○○と同じ作りで」のようにおっしゃったか（2026-11-30 専務了承・控え帳 11/28 17:27）。
    新しいエクセルのプログラムで「元の資料：」を書いても、専務のこのお言葉が無ければ診断を伺う
    （11/28 に、専務の「資材リストのサンプルを作って」を私が一覧へのお尋ねの答えとみなし、新しい計算のエクセル2本を伺わずに作った）。
    手順書の差し込み・仕組みの文は専務のお言葉に数えない"""
    for e in evs:
        t = user_text(e)
        if not t or t.lstrip().startswith(("Base directory for this skill", "<")):
            continue
        if re.search(r"と同じ(作り|形|ように|様に|書式|体裁|中身|で|物|もの)|同様(の|に)(もの|物|作|形|エクセル|スライド|資料)", t) and not re.search(r"と同じ(では|じゃ)な", t):
            return True
    return False


def agreed_after_plan(evs):
    """作る伺いへの専務の承認があるか。伺いと一緒にお出しする作りの説明を事前の見立てとする（2026-11-04 専務承認・案3＝
    「作ってよいか」の伺いにクオリティ診断を同じ文で入れるので、「クオリティ診断」を書いた伺いのあとの承認も数える）"""
    # 2026-11-09 専務承認（控え帳 11/9 13:41・案2）：「診断」を書いた伺い（診断なしかを伺った文）のあとのお答えも数える。
    # お答え（診断なし・体裁だけ など）を承認と数えるのは書き換え前の確認（approval-gate.py の diag_answer）と同じ判定
    return agreed_after(evs, "事前の見立て", "クオリティ診断", "診断")


def log(msg):
    try:
        d = os.path.join(os.path.expanduser("~"), ".claude", "logs")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "deck-gate.log"), "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}\t{msg}\n")
    except Exception:
        pass


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    tool, inp, cwd = data.get("tool_name", ""), data.get("tool_input") or {}, norm(data.get("cwd", ""))
    evs = None
    # 専務の判断の合格印（2026-11-16 専務承認・案4。旧 妥協の合格印 --accept の代わり）は、
    # 指摘の一覧をお出ししたあとの専務のお答え（直す番号・全部このまま など）が無ければ止める
    if tool == "Bash" and re.search(r"python3?(\.exe)?\s+\S*check_deck\.py\s+--decide\b", inp.get("command", "")):
        evs = events(data.get("transcript_path", ""))
        if not answered_after(evs, "指摘の一覧"):
            log("止めた\t専務の判断の合格印\t指摘の一覧へのお答えが無い")
            sys.stderr.write("[クオリティ診断] 専務の判断の合格印を止めました。指摘の一覧をお出しし、"
                             "直す番号のお答えをいただいてから付けてください。\n")
            return 2
        log("通した\t専務の判断の合格印")
        return 0
    hit = target(tool, inp, cwd)
    if not hit:
        return 0
    what, is_new, kind, fix = hit
    evs = evs or events(data.get("transcript_path", ""))
    if fix == "作業用":
        # 作業用の一覧＝伺わずにすぐ作る。診断・見本・見立て・手順書を求めず、控えも付けない（2026-11-17 専務承認）
        log(f"通した\t{what}\t作業用の一覧（伺わずに作る）")
        return 0
    if fix == "派生" and kind == "excel" and is_new and not senmu_said_same(evs):
        # 新しいエクセルのプログラムで「元の資料：」を書いただけでは伺いを飛ばせない（2026-11-30 専務了承）。
        # 専務が「○○と同じ作りで」とおっしゃっていなければ、新しく作る物としてクオリティ診断を伺う
        log(f"派生を認めない\t{what}\t専務の「と同じ作り」のお言葉が無い")
        fix = ""
    if fix:
        # 既にある物の直し・既にある資料へのお尋ねの答え＝元のクオリティのまま作る。診断・見本・見立てを求めず、控えも付けない
        # （控えが無い＝採点・受付・ページ作りの対象外＝いつでも開ける）。手順書（図で答える形）を使ったかだけ見る
        if not used_skill(evs):
            log(f"止めた\t{what}\t{fix}・手順書を使っていない")
            sys.stderr.write(f"[クオリティ診断] {what} を止めました（{fix}＝診断は不要）。\n"
                             "  ・スライド資料・エクセルの手順書（setsumei-shiryo スキル）をこの会話で使っていない\n")
            return 2
        log(f"通した\t{what}\t{fix}（診断なし・元のクオリティのまま）")
        return 0
    lack = []
    mode, said = diagnosis(evs)
    if mode == "なし":
        # 専務が診断をあてないと言われた＝見本・手順書を求めず、控えも付けない（受付も採点も求めない）。
        # ただし新しく作るときは、作る伺いへの専務のお返事を求める（2026-11-09 専務承認・案2＝書き換え前の確認と判定をそろえる。
        # 伺いの無い所の「診断なし」だけで作り始めない）
        if is_new and not agreed_after_plan(evs):
            log(f"止めた\t{what}\t診断なし・作る伺いへのお返事が無い")
            sys.stderr.write(f"[クオリティ診断] {what} を止めました（診断なし）。\n"
                             "  ・作ってよいかの伺いへの専務のお返事が無い\n" + ASK_HELP)
            return 2
        log(f"通した\t{what}\t診断なし（{said}）")
        return 0
    if not mode:
        lack.append("クオリティ診断（①体裁だけ＝A／②体裁と中身＝A＋B）を専務に伺っていない、またはお答えが無い")
    if not read_sample(evs):
        lack.append("見本（production/やりとり/2026-10-17_抄紙日報の評価と要因_説明資料_見本.md）をこの会話で読んでいない")
    if kind == "excel" and not saw_excel_sample(evs):
        lack.append("エクセルの見本（原料仕入分析）の画像をこの会話で見ていない（tools/check_excel.py で書き出した excel_check/原料仕入分析/ の画像）")
    if not used_skill(evs):
        lack.append("スライド資料・エクセルの手順書（setsumei-shiryo スキル）をこの会話で使っていない")
    if is_new and not agreed_after_plan(evs):
        lack.append("「事前の見立て」をお出ししたあとの専務の了承が無い")
    if not lack:
        # 診断の控えを付ける（採点・受付・ページ作りがこれで①か②かと対象かを見分ける）
        try:
            if tool == "Bash":
                cmd = norm(inp.get("command", ""))
                prog = next((full(w, cwd) for w in re.findall(r"[^\s\"'<>|;&]+\.py", cmd)
                             if os.path.basename(w) not in EXEMPT_PY), "")
                root = repo_root(os.path.dirname(prog) or cwd)
                md = deck_md_in(read(prog))
                if md:
                    save_record(root, rel_in(root, md if re.match(r"^([A-Za-z]:)?/", md) else root + "/" + md), "deck", mode, said, "")
            else:
                p = full(inp.get("file_path", ""), cwd)
                root = repo_root(os.path.dirname(p))
                src = (inp.get("content") or "") + (inp.get("new_string") or "") + read(p)
                save_record(root, rel_in(root, p), kind, mode, said, src)
        except Exception as ex:
            log(f"控えを付けられなかった\t{what}\t{type(ex).__name__}")
        log(f"通した\t{what}\t診断{mode}")
        return 0
    log(f"止めた\t{what}\t{'／'.join(lack)}")
    sys.stderr.write(
        f"[クオリティ診断] {what} を止めました。\n"
        + "".join(f"  ・{x}\n" for x in lack)
        + "手順書（setsumei-shiryo）を使い、クオリティ診断で①か②を専務に伺い、見本と物差し（docs/説明資料の物差し.md）を読み、"
          "新しく作るときは事前の見立てをお出しして了承をいただいてから作ってください。\n"
        + "見本・手順書を読むのは私の仕事です（専務にお返事をいただく項目ではありません）。\n" + ASK_HELP)
    return 2


# 止めたときの、伺い方の決まり（2026-11-09 専務承認・控え帳 11/9 13:41 案2）
ASK_HELP = ("伺い方：作ってよいかと、クオリティ診断（①体裁だけ／②体裁と中身／診断なし）を同じ文で1回だけ伺う。"
            "お返事の言葉を指定しない（「『診断なし』とだけお返事ください」と書かない）。"
            "お答え（診断なし・体裁だけ・作れ など）は、書き換え前の確認でも承認と数えます。\n"
            "既にある物と同じ作りで新しく作るプログラムは、専務がこの会話で「○○と同じ作りで」とおっしゃったときだけ、"
            "中身に「元の資料：<既にあるプログラムかエクセル>」と書けば診断は要りません（2026-11-30。私の判断だけで書かない）。\n")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
