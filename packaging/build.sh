#!/bin/sh
# Build dist/SharkX11.flatpak. Uses flatpak-builder when present, otherwise the
# org.flatpak.Builder Flatpak app (install it with: flatpak install flathub org.flatpak.Builder).
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
REPO="$ROOT/packaging/repo"
BUILD="$ROOT/packaging/build"
OUT="$ROOT/dist"
MANIFEST="$ROOT/packaging/io.github.carlos.SharkX11.yml"

mkdir -p "$OUT"

if command -v flatpak-builder >/dev/null 2>&1; then
    BUILDER="flatpak-builder"
elif flatpak info org.flatpak.Builder >/dev/null 2>&1; then
    BUILDER="flatpak run --command=flatpak-builder org.flatpak.Builder"
else
    echo "flatpak-builder is not available." >&2
    echo "Install it with: flatpak install --user flathub org.flatpak.Builder" >&2
    exit 1
fi

echo "==> Checking runtimes"
flatpak install --user --noninteractive -y flathub \
    org.kde.Platform/x86_64/6.11 \
    org.kde.Sdk/x86_64/6.11 \
    io.qt.PySide.BaseApp/x86_64/6.11 2>/dev/null || true

echo "==> Building (this can take several minutes the first time)"
# shellcheck disable=SC2086
$BUILDER --user --force-clean --repo="$REPO" "$BUILD" "$MANIFEST"

echo "==> Exporting bundle"
flatpak build-bundle "$REPO" "$OUT/SharkX11.flatpak" io.github.carlos.SharkX11 --runtime-repo=https://flathub.org/repo/flathub.flatpakrepo

echo "Bundle: $OUT/SharkX11.flatpak"
