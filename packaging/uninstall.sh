#!/bin/sh
# Remove SharkX11 (Flatpak and/or portable), its udev rules and launchers.
set -eu

APP_ID=io.github.carlos.SharkX11
PURGE=0
for arg in "$@"; do
    case "$arg" in
        --purge) PURGE=1 ;;
        -h|--help) echo "Usage: $0 [--purge]"; exit 0 ;;
        *) echo "unknown option: $arg" >&2; exit 2 ;;
    esac
done

echo "==> Removing udev rules (sudo)"
for rule in 70-sharkx11-hidraw.rules 70-sharkx11-input.rules; do
    sudo rm -f "/etc/udev/rules.d/$rule"
done
sudo udevadm control --reload-rules || true
sudo udevadm trigger || true

echo "==> Removing Flatpak"
flatpak uninstall --user -y "$APP_ID" 2>/dev/null || true

echo "==> Removing launchers and autostart"
rm -f "$HOME/.local/bin/sharkx11" "$HOME/.local/bin/sharkx11ctl"
rm -f "$HOME/.local/share/applications/$APP_ID.desktop"
rm -f "$HOME/.config/autostart/$APP_ID.desktop"

echo "==> Removing portable environment"
rm -rf "$HOME/.local/share/sharkx11"

if [ "$PURGE" -eq 1 ]; then
    echo "==> Removing profiles, backups and settings"
    rm -rf "$HOME/.config/sharkx11" "$HOME/.local/share/sharkx11"
    rm -rf "$HOME/.var/app/$APP_ID"
fi

echo "Done."
