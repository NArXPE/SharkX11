#!/bin/sh
# SharkX11 installer: udev rules + Flatpak bundle (default) or a portable venv.
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
APP_ID=io.github.carlos.SharkX11
PORTABLE=0
BUNDLE=${BUNDLE:-$ROOT/dist/SharkX11.flatpak}
RULES="70-sharkx11-hidraw.rules 70-sharkx11-input.rules"

usage() {
    cat <<EOF
Usage: $0 [--portable]
  (default)  install the Flatpak bundle from dist/SharkX11.flatpak
  --portable install into ~/.local/share/sharkx11/venv (no sandbox)
EOF
}

for arg in "$@"; do
    case "$arg" in
        --portable) PORTABLE=1 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "unknown option: $arg" >&2; usage; exit 2 ;;
    esac
done

install_rules() {
    echo "==> Installing udev rules (sudo)"
    sudo install -Dm644 "$ROOT/packaging/udev/70-sharkx11-hidraw.rules" /etc/udev/rules.d/70-sharkx11-hidraw.rules
    sudo install -Dm644 "$ROOT/packaging/udev/70-sharkx11-input.rules" /etc/udev/rules.d/70-sharkx11-input.rules
    sudo udevadm control --reload-rules
    sudo udevadm trigger
    echo "    udev rules installed; reconnect the mouse if it was already plugged in."
}

install_autostart() {
    mkdir -p "$HOME/.config/autostart"
    cat > "$HOME/.config/autostart/$APP_ID.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=SharkX11
Comment=Attack Shark X11 configurator
Exec=$1
Icon=$APP_ID
Terminal=false
X-GNOME-Autostart-enabled=true
EOF
}

install_flatpak() {
    if ! command -v flatpak >/dev/null 2>&1; then
        echo "flatpak is required. On Bazzite it is preinstalled." >&2
        exit 1
    fi
    if [ ! -f "$BUNDLE" ]; then
        echo "Bundle not found: $BUNDLE" >&2
        echo "Build it first with: ./packaging/build.sh" >&2
        exit 1
    fi
    echo "==> Installing $BUNDLE"
    flatpak install --user --noninteractive -y "$BUNDLE"
    mkdir -p "$HOME/.local/bin"
    cat > "$HOME/.local/bin/sharkx11" <<'EOF'
#!/bin/sh
exec flatpak run io.github.carlos.SharkX11 "$@"
EOF
    cat > "$HOME/.local/bin/sharkx11ctl" <<'EOF'
#!/bin/sh
exec flatpak run --command=sharkx11ctl io.github.carlos.SharkX11 "$@"
EOF
    chmod 755 "$HOME/.local/bin/sharkx11" "$HOME/.local/bin/sharkx11ctl"
    install_autostart "flatpak run --command=sharkx11 $APP_ID --minimized"
    echo "Done. Run: sharkx11   (or sharkx11ctl info)"
}

install_portable() {
    echo "==> Portable install in $HOME/.local/share/sharkx11"
    command -v python3 >/dev/null 2>&1 || { echo "python3 is required" >&2; exit 1; }
    VENV="$HOME/.local/share/sharkx11/venv"
    python3 -m venv "$VENV"
    "$VENV/bin/pip" install --upgrade pip >/dev/null
    "$VENV/bin/pip" install "$ROOT[gui]"
    mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"
    cat > "$HOME/.local/bin/sharkx11" <<EOF
#!/bin/sh
exec "$VENV/bin/sharkx11" "\$@"
EOF
    cat > "$HOME/.local/bin/sharkx11ctl" <<EOF
#!/bin/sh
exec "$VENV/bin/sharkx11ctl" "\$@"
EOF
    chmod 755 "$HOME/.local/bin/sharkx11" "$HOME/.local/bin/sharkx11ctl"
    sed "s|^Exec=.*|Exec=$HOME/.local/bin/sharkx11|" \
        "$ROOT/packaging/io.github.carlos.SharkX11.desktop" > "$HOME/.local/share/applications/$APP_ID.desktop"
    install_autostart "$HOME/.local/bin/sharkx11 --minimized"
    echo "Done. Make sure ~/.local/bin is in PATH."
}

install_rules
if [ "$PORTABLE" -eq 1 ]; then
    install_portable
else
    install_flatpak
fi

echo
echo "SharkX11 installed. If the mouse does not answer, move it to wake it."
echo "Uninstall with: $ROOT/packaging/uninstall.sh"
