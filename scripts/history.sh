#!/usr/bin/env bash
# 仅使用专用数据分支。主分支保持原样。网络失败不可当作首次运行。
set -euo pipefail
ref=refs/heads/report-data
case "$1" in
  read)
    mkdir -p data
    remote=$(git ls-remote --heads origin "$ref")
    if [[ -n "$remote" ]]; then
      git fetch --no-tags --depth=1 origin "$ref"
      git rev-parse FETCH_HEAD > "$RUNNER_TEMP/report-previous"
      git show FETCH_HEAD:data/state.json > data/state.json
      test -s data/state.json
    else
      test ! -e data/state.json
      printf 'first\n' > "$RUNNER_TEMP/report-previous"
    fi
    ;;
  save)
    test -s data/state.json
    prev=$(cat "$RUNNER_TEMP/report-previous")
    parent=()
    if [[ "$prev" != first ]]; then
      parent=(-p "$prev")
    fi
    export GIT_INDEX_FILE="$RUNNER_TEMP/report-data-index"
    git read-tree --empty
    git add -f -- data/state.json
    tree=$(git write-tree)
    commit=$(git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' commit-tree "$tree" "${parent[@]}" -m "Refresh public coating records")
    git push origin "$commit:$ref"
    ;;
  *) exit 2 ;;
esac
