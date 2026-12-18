#!/bin/sh
# Invoke inside the authorized cloud workspace with the files already attached.
set -eu
export PHOTOBOOK_CLIENT=mobile PHOTOBOOK_RUNTIME=cloud
exec sh "$(dirname "$0")/run.sh" "$@"
