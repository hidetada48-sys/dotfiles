# -*- coding: utf-8 -*-
"""直しの件・作業の状況のレポートの型の点検（2026-12-23 専務「直せ」・控え帳 2026-12-22 14:38）。

型＝上から いまの状態（日時）→ 残っている課題（「直ったか」の列）→ 直った物 → 説明 → ここから下は過去の経緯。
precheck-answer.py（--report で止める）と mino-sakura-hq の tools/report_html.py（[違反] で知らせる）の両方が読み込む。
対象かどうかは題名の言葉（STATUS_TITLE）で決める。漏れた題名があればここに足す。"""
import re as _re
STATUS_TITLE = _re.compile(r"状況|途中|残作業|残っている|課題|原因|直し|修正方針|不具合|進み具合|照合の結果|回の結果|検証.*結果|今の状態|いまの状態|残って|と残り|止まった|動いていな|開かなかった|検証（|検証_\d+月|作業の(振り返り|終わり方|経緯)")
PAST_LINE = _re.compile(r"ここから下は過去の経緯")
PAST_HEAD = _re.compile(r"昨日|一昨日|前回|先週|当時|経緯|いただく前|伺う前|これまで|履歴")
OPEN_STATE = _re.compile(r"直っていない|途中|お返事待ち|まだ|未確認|未着手|待ち")


def _sections(body):
    """## の見出しごとに (見出し, 中の行) を返す（``` の中の # は見出しにしない）"""
    out, fence = [], False
    for l in (body or "").splitlines():
        if l.strip().startswith("```"):
            fence = not fence
        m = None if fence else _re.match(r"^##\s+(.*)$", l)
        if m:
            out.append((m.group(1).strip(), []))
        elif out:
            out[-1][1].append(l)
    return out


def status_layout_issues(title, body):
    """型から外れた点を返す（対象外なら空）"""
    if '<section class="sl"' in (body or "") or not STATUS_TITLE.search(title or ""):
        return []
    secs = _sections(body)
    heads = [h for h, _ in secs]
    past = next((i for i, h in enumerate(heads) if PAST_LINE.search(h)), len(heads))
    now = heads[:past]                                       # 境目より上＝最新の内容
    msgs = []
    if not now or not now[0].startswith("いまの状態"):
        msgs.append("最初の見出しが「いまの状態（日時 時点）」でない")
    elif not _re.search(r"\d+\s*(月|/)\s*\d+", now[0]):
        msgs.append("「いまの状態」の見出しに日付が無い")
    left = next((i for i, h in enumerate(now) if h.startswith("残っている課題")), None)
    done = next((i for i, h in enumerate(now) if "直った物" in h), None)
    if left is None:
        msgs.append("「残っている課題」が無い")
    if done is None:
        msgs.append("「直った物」が無い")
    if left is not None and done is not None and done < left:
        msgs.append("「直った物」が「残っている課題」より上にある")
    for h in now:
        if PAST_HEAD.search(h):
            msgs.append(f"過去の見出し「{h[:30]}」が境目より上にある")
    if left is not None:
        rows = [[c.strip().strip("*") for c in l.strip().strip("|").split("|")]
                for l in secs[left][1] if l.strip().startswith("|")]
        if rows and "直ったか" not in rows[0]:
            msgs.append("「残っている課題」の表に「直ったか」の列が無い")
        elif rows:
            k = rows[0].index("直ったか")
            for r in rows[2:]:
                if len(r) > k and not OPEN_STATE.search(r[k]):
                    msgs.append(f"残っていない行が課題にある「{' '.join(r[:2])[:30]}：{r[k][:12]}」")
        elif not any("なし" in l for l in secs[left][1]):
            msgs.append("「残っている課題」が表でない")
    return msgs
