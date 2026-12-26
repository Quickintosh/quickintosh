#!/bin/sh
# Build with the same Qt as the Quickshell under review.
set -eu
out=${1:?pass a temporary output directory}
src=$(dirname "$0")/ReviewTime.cpp
mkdir -p "$out"
base=${QT_BASE:-$(pkg-config --variable=prefix Qt6Core)}
qml=${QT_DECLARATIVE:-$(pkg-config --variable=prefix Qt6Qml)}
"$base/libexec/moc" -I"$base/include" -I"$qml/include" "$src" -o "$out/ReviewTime.moc"
"${CXX:-c++}" -std=c++17 -fPIC -shared -I"$out" -I"$base/include" -I"$qml/include" \
    -I"$base/include/QtCore" -I"$qml/include/QtQml" "$src" \
    -L"$base/lib" -L"$qml/lib" -lQt6Qml -lQt6Core -o "$out/libreviewtime.so"
printf '%s\n' 'module ReviewClock' 'plugin reviewtime' > "$out/qmldir"
