#!/bin/sh
set -eu
umask 077
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
export PYTHONDONTWRITEBYTECODE=1
# The host selects its execution context. No network transfer or remote login.
case "${PHOTOBOOK_CLIENT:-mac}" in
  ios|android|mobile) runtime=${PHOTOBOOK_RUNTIME:-cloud} ;;
  mac|desktop) runtime=${PHOTOBOOK_RUNTIME:-mac} ;;
  *) echo "未知入口" >&2; exit 2 ;;
esac
case "$runtime" in
  cloud)
    for arg in "$@"; do
      case "$arg" in --phone|--pho|--phon|--ph|--p) echo "云端只读取当前任务附件，不支持 USB" >&2; exit 2;; esac
    done
    ;;
  mac)
    [ "$(uname -s)" = Darwin ] || { echo "本地入口仅支持 Mac" >&2; exit 2; }
    ;;
  *) echo "未知执行环境" >&2; exit 2 ;;
esac
export PHOTOBOOK_RUNTIME="$runtime"
rt="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies"
if [ "$runtime" = mac ] && ! command -v node >/dev/null && [ -x "$rt/node/bin/node" ]; then
  export PATH="$rt/node/bin:$PATH"
fi
py="${PHOTOBOOK_PYTHON:-}"
if [ -z "$py" ]; then
  for candidate in "$HOME/.venvs/moments-book/bin/python3" "$HOME/.venvs/photobook/bin/python3" python3 "$rt/python/bin/python3"; do
    if [ "$runtime" = cloud ] && [ "$candidate" != python3 ]; then continue; fi
    if "$candidate" -c 'import sys,PIL,numpy,pypdf,pypdfium2,reportlab; assert sys.version_info >= (3,11)' >/dev/null 2>&1; then py="$candidate"; break; fi
  done
fi
[ -n "$py" ] || { echo "请由执行端配置 Python 3.11+ 及 requirements.txt 依赖" >&2; exit 2; }
case "${1:-}" in
  film) shift; entry=film/movie.py ;;
  board) shift; entry=film/board.py ;;
  demo) shift; entry=demo.py ;;
  doctor) shift; entry=runtime_info.py ;;
  *) entry=book.py ;;
esac
if [ -z "${FF:-}" ] && ! command -v ffmpeg >/dev/null; then
  ff=$("$py" -c 'import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())' 2>/dev/null || true)
  if [ -n "$ff" ]; then export FF="$ff"; fi
fi
exec "$py" "$here/$entry" "$@"
