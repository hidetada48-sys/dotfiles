#!/bin/bash
# 販売ソフトの毎日の控え（裏33 1段目）が失敗・止まっていたら、起動時に Claude へ1行知らせる（SessionStart）
# 専務の承認＝2026-12-01「時刻は13:00にしろ　後は承認」（失敗した日だけ、その日の最初の返答の冒頭で1行お知らせ）
# 控えを取るのは専務PCのタスク スケジューラ（tools/db/hanbai_backup.ps1・毎日13時）。結果は ~/.claude/state/hanbai_backup_result.txt
#   1行＝「日時<TAB>RUN（途中）か OK か NG<TAB>内容」。RUN のまま3時間を超えたら途中で止まったと読む（2026-12-01 専務「直せ」）
# うまくいっている日は何も出さない。同じ知らせは1日1回だけ。結果のファイルが無いPC（Linux など）では黙って終わる。
# 配線：settings.json の SessionStart に  bash ~/.claude/scripts/hanbai-backup-alert.sh

set -u
STATE="$HOME/.claude/state/hanbai_backup_result.txt"
MARK="$HOME/.claude/state/hanbai_backup_alerted.txt"
[ -f "$STATE" ] || exit 0

# 1行目を読む（先頭の BOM を外す）
LINE=$(head -n 1 "$STATE" | sed 's/^\xEF\xBB\xBF//' | tr -d '\r')
WHEN=$(printf '%s' "$LINE" | cut -f1)
RES=$(printf '%s' "$LINE" | cut -f2)
MSG=$(printf '%s' "$LINE" | cut -f3-)
TODAY=$(date +%Y-%m-%d)

NOTE=""
NOW=$(date +%s)
STAMP=$(date -d "$WHEN" +%s 2>/dev/null || echo 0)
if [ "$RES" = "RUN" ]; then
  # 始めた記録（RUN）のまま3時間を超えていれば、途中で止まった（2026-12-01 専務「直せ」＝初回 13:03 に途中で止まった件）
  if [ "$STAMP" -gt 0 ] && [ $(( NOW - STAMP )) -ge 10800 ]; then
    NOTE="【販売ソフトの毎日の控え】${WHEN} に始めた控えが途中で止まっています。その日の最初の返答の冒頭で専務に1行お知らせし、サーバーの 12_販売管理ﾊﾞｯｸｱｯﾌﾟ\\毎日の控え を確かめて流し直す（tools/db/hanbai_backup.ps1）。"
  fi
elif [ "$RES" = "NG" ]; then
  NOTE="【販売ソフトの毎日の控え】${WHEN} に失敗しました（${MSG}）。その日の最初の返答の冒頭で専務に1行お知らせし、原因を調べて直す（tools/db/hanbai_backup.ps1・サーバーの 12_販売管理ﾊﾞｯｸｱｯﾌﾟ\\毎日の控え\\_記録.txt）。"
else
  # うまくいった最後の日から2日を超えて動いていなければ知らせる（専務PCは日曜に寝ているが、起きたあとすぐ動く）
  LAST=$(date -d "${WHEN%% *}" +%s 2>/dev/null || echo 0)
  if [ "$LAST" -gt 0 ] && [ $(( (NOW - LAST) / 86400 )) -ge 3 ]; then
    NOTE="【販売ソフトの毎日の控え】最後にうまくいったのが ${WHEN} で、それから動いていません。その日の最初の返答の冒頭で専務に1行お知らせし、タスク スケジューラの「販売ソフトの毎日の控え」を確かめる。"
  fi
fi
[ -n "$NOTE" ] || exit 0

# 同じ日に同じ知らせを2回出さない
KEY="${TODAY} ${LINE}"
if [ -f "$MARK" ] && [ "$(cat "$MARK" 2>/dev/null)" = "$KEY" ]; then exit 0; fi
printf '%s' "$KEY" > "$MARK" 2>/dev/null
echo "$NOTE"
exit 0
