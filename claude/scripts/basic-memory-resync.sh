#!/bin/bash
# basic-memory のDB同期ズレを自動修復する（記憶共有システムの安定化）
#
# 背景:
#   gdrive-download 後にノートファイルの mtime が変わることがある。
#   MCP の watch がその変化を拾えていないと、DB と実ファイルがズレ、
#   最新の記憶が検索に出てこなくなる（手動 reindex するまで直らない）。
#   これをセッション開始時に自動で検出し、ズレていれば reindex で直す。
#
# フリーズ防止（最優先ルール）:
#   basic-memory CLI の起動も reindex も数秒かかるため、全処理を
#   バックグラウンドに回し、セッション開始を一切ブロックしない。
#
# マルチ環境対応:
#   basic-memory が無い環境（Windows機など未導入時）は静かにスキップする。

LOG_FILE="/tmp/basic-memory-resync.log"
LOCK_DIR="/tmp/basic-memory-resync.lock"   # 多重実行を防ぐ鍵（ディレクトリ）
STALE_SEC=600                              # 10分以上古い鍵は残骸とみなして奪う

# basic-memory の版は、接続の設定（~/.claude.json の mcpServers）と必ず同じにする（2026-12-09 専務「案1で直せ」）。
#   版を固定せずに動かすとその日の最新版が使われ、索引（~/.basic-memory/memory.db）を新しい形に作り替える。
#   そうなると接続側の固定の版が索引を読めず、記憶がつながらなくなる（10/23 は 0042、12/9 は 1.1.0 の 0045 で発生）。
#   版を上げるときは、ここと ~/.claude.json の両方を同じ版にする。
BM_VERSION="0.24.1"

# basic-memory コマンドを解決（版を固定した uvx > 直接インストール の順）。無ければ空文字。
#   litellm<1.92 は Windows で litellm 1.92 の組み立てに失敗するための上限（2026-07-13）。
resolve_bm() {
  if command -v uvx >/dev/null 2>&1; then
    echo "uvx --with litellm<1.92 basic-memory==$BM_VERSION"
  elif command -v basic-memory >/dev/null 2>&1; then
    echo "basic-memory"
  else
    echo ""
  fi
}

# 実処理はすべてバックグラウンドで実行し、セッション開始を止めない
(
  # --- 多重実行の防止（2026-09-12 追加） ---
  # SessionStart が1回の起動で複数回発火することがあり、reindex が3本同時に走って
  # SQLite を奪い合い、MCP の起動が60秒タイムアウトする原因になっていた。
  # mkdir は「既にあれば必ず失敗する」アトミックな操作なので、これを鍵として使う。
  # （flock は Git Bash に無いため使わない＝Windows/Linux 共通で動く）
  if [ -d "$LOCK_DIR" ]; then
    LOCK_MTIME=$(stat -c %Y "$LOCK_DIR" 2>/dev/null || echo 0)
    if [ $(( $(date +%s) - LOCK_MTIME )) -gt "$STALE_SEC" ]; then
      rmdir "$LOCK_DIR" 2>/dev/null   # 前回が異常終了して残った鍵を掃除
    fi
  fi
  mkdir "$LOCK_DIR" 2>/dev/null || exit 0   # 鍵を取れない＝他が実行中。黙って降りる
  trap 'rmdir "$LOCK_DIR" 2>/dev/null' EXIT

  BM=$(resolve_bm)
  [ -z "$BM" ] && exit 0   # 未導入環境（Windows等）はスキップ

  echo "[$(date '+%Y-%m-%d %H:%M:%S')] resync判定開始" >> "$LOG_FILE"

  # 同期状態を取得（出力に "No changes" があればズレ無し）
  STATUS=$($BM status 2>/dev/null)
  if printf '%s' "$STATUS" | grep -q "No changes"; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ズレなし。reindex不要" >> "$LOG_FILE"
    exit 0
  fi

  # ズレ検出 → 差分だけ取り込む（incremental reindex は変更分のみで軽い）
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] 同期ズレ検出 → reindex実行" >> "$LOG_FILE"
  $BM reindex --project main >> "$LOG_FILE" 2>&1
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] reindex完了" >> "$LOG_FILE"
) >/dev/null 2>&1 &

# バックグラウンドジョブを親から切り離してフックを即終了（セッションを止めない）
disown 2>/dev/null
exit 0
