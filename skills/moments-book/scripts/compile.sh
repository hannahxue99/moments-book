#!/bin/sh
set -eu
sdk=$(xcrun --show-sdk-path)
clangroot=$(dirname "$(xcrun -f swiftc)")/../lib/swift/clang/include
swiftc -swift-version 5 -sdk "$sdk" -Xcc -nostdinc -Xcc -isystem -Xcc "$clangroot" -Xcc -isystem -Xcc "$sdk/usr/include" -F "$sdk/System/Library/Frameworks" -Xcc -iframework -Xcc "$sdk/System/Library/Frameworks" -module-cache-path "$D/mc6" -file-prefix-map "$PWD=Photobook" -file-prefix-map "$D=/tmp" "$@"
