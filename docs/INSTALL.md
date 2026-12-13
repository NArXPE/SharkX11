# Instalación, actualización y recuperación

Guía para Bazzite 45 / Fedora Atomic (KDE Wayland), y para cualquier Linux con
Flatpak o Python 3.12+.

## Requisitos

- Attack Shark X11 con receptor 2.4G (`1d57:fa60`) o cable (`1d57:fa55`).
- Flatpak 1.15.6 o superior (Bazzite trae 1.18).
- `sudo` para instalar la regla udev.
- Para la ruta portable: Python 3.12+, `python3-venv`, `pip`.

## Instalación Flatpak (recomendada)

```bash
# 1. Construir el bundle (solo la primera vez o tras cambiar el código)
./packaging/build.sh

# 2. Instalar app, udev, lanzadores y autostart
./packaging/install.sh
```

El instalador:

1. copia `70-sharkx11-hidraw.rules` y `70-sharkx11-input.rules` a
   `/etc/udev/rules.d/`, recarga udev y hace `trigger`;
2. instala `dist/SharkX11.flatpak` con `flatpak install --user`;
3. crea `~/.local/bin/sharkx11` y `~/.local/bin/sharkx11ctl`;
4. crea el autostart minimizado en `~/.config/autostart/`.

Comprueba:

```bash
sharkx11ctl list        # /dev/hidrawN  2.4G  ...
sharkx11ctl info        # modelo 0x55, firmware, batería
sharkx11                # GUI
```

Si el ratón está dormido, muévelo y repite. El receptor sigue enumerado aunque
el ratón duerma, así que `list` funciona siempre.

## Instalación portable (sin sandbox)

```bash
./packaging/install.sh --portable
```

Crea `~/.local/share/sharkx11/venv`, instala el paquete con PySide6 desde PyPI,
deja los lanzadores en `~/.local/bin` y la misma regla udev. Útil si el Flatpak
no puede abrir `/dev/hidraw` en tu configuración.

## Autostart

El instalador y la página *Ajustes* escriben:

```ini
[Desktop Entry]
Type=Application
Name=SharkX11
Exec=flatpak run --command=sharkx11 io.github.carlos.SharkX11 --minimized
Icon=io.github.carlos.SharkX11
X-GNOME-Autostart-enabled=true
```

En KDE, la app arranca minimizada en la bandeja (StatusNotifierItem). Cerrar la
ventana la oculta; para terminar usa *Salir* en la bandeja o en *Ajustes*.

## Actualizar el sistema (Bazzite inmutable)

```bash
sudo rpm-ostree upgrade
# reinicia
flatpak update --user
sharkx11ctl info
```

El Flatpak y la regla udev viven fuera de la imagen ostree, así que sobreviven a
la actualización. Si cambia el kernel y el receptor recibe otro número de
hidraw, no hay nada que ajustar: el descubrimiento es por sysfs.

## Desinstalar

```bash
./packaging/uninstall.sh            # conserva perfiles y backups
./packaging/uninstall.sh --purge    # borra también ~/.config/sharkx11 y ~/.var/app/...
```

## Recuperación

### El receptor deja de responder

1. Apaga el ratón con el interruptor inferior.
2. Enciéndelo.
3. Mantén el botón DPI inferior hasta que el LED del receptor deje de
   parpadear.
4. Reconecta el receptor si hace falta.

No hay daño permanente. Si tienes el cable, conecta el ratón por cable y
trabaja con `--wired` mientras recuperas el 2.4G.

### El ratón está dormido

La app muestra *El ratón está dormido* y no escribe. Muévelo y pulsa
*Actualizar*. No se reanuda una escritura a ciegas.

### El cursor de KDE se agranda al mover el ratón

No es SharkX11: es la función **Sacudir el cursor** de KDE Plasma, activada por
defecto en KWin 6.8. Agranda el puntero ×3 cuando lo mueves rápido de un lado a
otro. Con un DPI alto se dispara con más facilidad.

Desactívala en *Preferencias del sistema → Accesibilidad → Cursor* o con:

```bash
kwriteconfig6 --file kwinrc --group Plugins --key shakecursorEnabled false
gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure
```

Para volver a activarla, pon `true` en la misma clave.

### Flatpak no ve el dispositivo

```bash
flatpak run --command=sharkx11ctl io.github.carlos.SharkX11 diagnose
```

- Si `list` está vacío: revisa `lsusb` y el cable/receptor.
- Si da *Permission denied*: falta la regla udev o no se recargó.
  `getfacl /dev/hidraw2` debe mostrar tu usuario.
- Si el sandbox no expone hidraw, usa `--portable`; es el fallback documentado.

### Valores raros tras un experimento

```bash
sharkx11ctl backup list
sharkx11ctl restore <ruta>
sharkx11ctl reset initial --yes
sharkx11ctl reset factory --yes
```

Cada reset guarda una copia `pre-reset` antes de escribir.

## Checklist de validación en hardware

Marca cada punto en la unidad real. Las pruebas automáticas de hardware están
marcadas con `@pytest.mark.hardware` y `@pytest.mark.hardware_write`.

- [ ] `sharkx11ctl list` muestra el receptor.
- [ ] `sharkx11ctl info`: modelo `0x55`, firmware, batería.
- [ ] `sharkx11ctl diagnose`: `0x04`, `0x05`, `0x06`, `0x0B` con checksum válido.
- [ ] `set polling 500` → ACK + read-back 500; repetir con 1000.
- [ ] `set dpi 800,1600,2400,3200,5000,22000` → read-back correcto.
- [ ] `set light.mode static`, color rojo → LED rojo; read-back correcto.
- [ ] Cambiar Forward a Volume+ y probarlo; volver a Forward.
- [ ] Grabar macro de 3 teclas, asignarla a Forward, escribirla y probarla
      tras desconectar/reconectar.
- [ ] `backup now`, cambiar algo, `restore` y comprobar.
- [ ] Reset a fábrica y repetir `info`.
- [ ] Cerrar la app y comprobar que la bandeja sigue; reabrir.
- [ ] Autostart minimizado tras cerrar sesión.
- [ ] Cambiar a inglés y volver a español.
- [ ] Probar con cable `fa55` (polling máximo 125 Hz).
- [ ] Suspender/reanudar el equipo y comprobar reconexión.
- [ ] `rpm-ostree upgrade` y reinstalar/actualizar Flatpak.
