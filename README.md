# SharkX11

[![CI](https://github.com/NArXPE/SharkX11/actions/workflows/ci.yml/badge.svg)](https://github.com/NArXPE/SharkX11/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](pyproject.toml)

Configurador libre para Linux del ratón **Attack Shark X11** (modelo HID `0x55`).
Habla directamente con el receptor 2.4G (`1d57:fa60`) o con el cable
(`1d57:fa55`) por `/dev/hidraw`, sin Wine ni la app oficial de Windows.

- **GUI** en PySide6/QML: DPI, iluminación, polling, botones, macros, energía,
  perfiles, diagnóstico y bandeja del sistema.
- **CLI** `sharkx11ctl` con las mismas operaciones y salida JSON para scripting.
- **Seguro por diseño**: solo se escriben los informes que el X11 usa
  (`0x04`, `0x05`, `0x06`, `0x08`, `0x09`), cada escritura espera ACK y se
  verifica por lectura cuando el firmware lo permite.
- **Backup** automático antes de la primera escritura, export/import JSON y
  reset al estado inicial o a fábrica.

> La app oficial no enumera el cable `fa55`; SharkX11 sí. Probado con el
> receptor 2.4G. En cable el polling máximo es 125 Hz (limitación del firmware).

## Capturas

| Resumen | DPI |
|---|---|
| ![Resumen](docs/screenshots/resumen.png) | ![DPI](docs/screenshots/dpi.png) |
| **Botones** | **Ajustes y diagnóstico** |
| ![Botones](docs/screenshots/botones.png) | ![Ajustes](docs/screenshots/ajustes.png) |

Las capturas se tomaron con el ratón dormido; por eso la app muestra el aviso
de dispositivo. Con el ratón despierto aparecen los valores leídos del equipo.

## Instalación desde Releases

Cada release publica el bundle Flatpak y su checksum:

```bash
# Descarga SharkX11.flatpak y SharkX11.flatpak.sha256 desde la release
sha256sum -c SharkX11.flatpak.sha256
flatpak install --user ./SharkX11.flatpak
```

El bundle solo instala la aplicación. Para abrir `/dev/hidraw` hacen falta las
reglas udev del repositorio; el instalador las copia y crea los lanzadores:

```bash
git clone https://github.com/NArXPE/SharkX11.git
cd SharkX11
./packaging/install.sh
```

También puedes copiar `packaging/udev/70-sharkx11-*.rules` a
`/etc/udev/rules.d/` y ejecutar `sudo udevadm control --reload-rules` y
`sudo udevadm trigger`. Ver [docs/INSTALL.md](docs/INSTALL.md) para requisitos,
desinstalación y recuperación.

## Instalación rápida (Bazzite / Fedora Atomic)

```bash
./packaging/install.sh            # Flatpak + regla udev + lanzador
```

o, sin sandbox:

```bash
./packaging/install.sh --portable
```

Después: `sharkx11` (GUI) y `sharkx11ctl info` (CLI). Ver
[docs/INSTALL.md](docs/INSTALL.md) para requisitos, desinstalación y
reinstalación tras `rpm-ostree upgrade`.

## Uso

```bash
sharkx11ctl list                 # receptores/ratones detectados
sharkx11ctl info                 # modelo, firmware, transporte, batería
sharkx11ctl get                  # ajustes actuales en JSON
sharkx11ctl set polling 1000
sharkx11ctl set dpi 800,1600,2400,3200,5000,22000
sharkx11ctl set light.mode static --dry-run
sharkx11ctl set button.forward volume_up
sharkx11ctl diagnose             # lectura completa, sin escribir
sharkx11ctl backup now
sharkx11ctl profile save daily
sharkx11ctl apply daily
sharkx11ctl macro record --slot 1 --button forward --seconds 8
```

En la GUI cada página tiene **Aplicar** y la barra inferior **Aplicar todo**.
La lectura de verificación se muestra como *verificado* o *error*.

## Permisos

`/dev/hidraw` es de root. El instalador añade
`70-sharkx11.rules` con `uaccess` limitado a:

- receptor 2.4G `1d57:fa60` y cable `1d57:fa55` (hidraw),
- teclado `258a:0190` y receptor `1d57:fa60` (evdev, para grabar macros).

El prefijo `70-` es obligatorio: `uaccess` se aplica en `73-seat-late.rules` y
una regla `99-` llega tarde. Comprueba con `getfacl /dev/hidraw2`.

## Seguridad

- `0x0B` es **solo lectura**: escribirlo desempareja el receptor en unidades
  documentadas.
- `0x10` (bootloader), `0x07`, `0x0A`, `0x0C` y el preámbulo
  `0c 0a 01 fe 01 fe` están bloqueados.
- No se escribe `0x08` sin un clic izquierdo.
- No se escribe si el modelo de `0x03` byte 1 no es `0x55`.
- Si el ratón duerme, la app lo dice y pide moverlo; nunca reanuda a ciegas.

Para reportar una vulnerabilidad, usa el canal privado de
[SECURITY.md](SECURITY.md), no un issue público.

## Documentación

- [docs/PROTOCOL.md](docs/PROTOCOL.md) — protocolo byte a byte y evidencia.
- [docs/HARDWARE.md](docs/HARDWARE.md) — VID/PID, interfaces, descriptor.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — capas e interfaces.
- [docs/INSTALL.md](docs/INSTALL.md) — instalación, actualización y recuperación.
- [docs/VALIDATION.md](docs/VALIDATION.md) — registro de pruebas y hardware.
- [docs/research/Informe_X11_MS4.md](docs/research/Informe_X11_MS4.md) — análisis
  del binario oficial (solo lectura, sin código copiado).

## Desarrollo

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev,gui]"
pytest -q
ruff check src tests tools
mypy
sharkx11ctl --help
```

Las pruebas de hardware están deseleccionadas por defecto; consulta
[CONTRIBUTING.md](CONTRIBUTING.md) para ejecutarlas y para las reglas de
seguridad del protocolo.

## Licencia

MIT. Proyecto independiente, no afiliado a Attack Shark.
