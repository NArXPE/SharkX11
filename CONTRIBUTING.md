# Contribuir a SharkX11

Gracias por querer mejorar SharkX11. El proyecto es pequeño y prefiere cambios
pequeños, probados y fáciles de revisar.

## Antes de empezar

- Lee [`docs/PROTOCOL.md`](docs/PROTOCOL.md) y [`docs/HARDWARE.md`](docs/HARDWARE.md)
  antes de tocar el protocolo. Una escritura equivocada puede desemparejar el
  receptor o dejar el ratón en un estado raro.
- No copies código del binario oficial ni de la app de Windows. La ingeniería
  inversa documentada es de solo lectura; las implementaciones son propias.
- Para fallos de seguridad usa el canal privado de [`SECURITY.md`](SECURITY.md),
  no un issue público.

## Entorno de desarrollo

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev,gui]"
pytest -q
ruff check src tests tools
mypy
```

En Bazzite/Fedora Atomic, `python3 -m venv` y `pip` pueden requerir
`python3-devel` o usar el Python del sistema dentro del contenedor de
desarrollo. La CI usa Python 3.12 en Ubuntu.

## Estructura

| Ruta | Contenido |
|---|---|
| `src/sharkx11/protocol/` | Tramas, checksums y codecs de informes |
| `src/sharkx11/device/` | Descubrimiento sysfs, hidraw, sesión y errores |
| `src/sharkx11/services/` | Aplicación de ajustes, batería, macros, i18n |
| `src/sharkx11/ui/` | GUI PySide6/QML |
| `src/sharkx11/cli/` | `sharkx11ctl` |
| `tests/unit/` | Pruebas sin hardware |
| `tests/hardware/` | Pruebas marcadas que necesitan el ratón real |
| `docs/` | Protocolo, hardware, arquitectura, instalación y validación |

## Pruebas

Las pruebas normales no tocan el hardware:

```bash
pytest -q
```

Las marcadas con `hardware` necesitan el ratón conectado y despierto. Las de
`hardware_write` escriben en el dispositivo y solo deben ejecutarse a mano:

```bash
pytest -m hardware
pytest -m hardware_write   # úsalo con cuidado y restaura los valores después
```

Si añades un codec, incluye una trama capturada o un fixture sintético con
checksum válido. Si añades una escritura, espera ACK y verifica por lectura
cuando el firmware lo permita.

## Reglas de seguridad del protocolo

- `0x0B` es solo lectura: escribirlo puede desemparejar el receptor.
- No escribas `0x07`, `0x0A`, `0x0C`, `0x10` ni el preámbulo `0c 0a 01 fe 01 fe`.
- No escribas `0x08` sin un clic izquierdo.
- Comprueba que el modelo de `0x03` byte 1 es `0x55` antes de escribir.
- Si el ratón duerme, no reanudes a ciegas: informa y espera a que despierte.

## Pull requests

1. Abre un issue o explica el problema en la descripción del PR.
2. Mantén el cambio enfocado; separa refactors de funciones nuevas.
3. Ejecuta `pytest -q`, `ruff check src tests tools` y `mypy`.
4. Actualiza `CHANGELOG.md` si el cambio se nota al usar la app.
5. Rellena la plantilla del PR, sobre todo la parte de pruebas y seguridad.
6. No incluyas `dist/`, `.venv/`, `packaging/build/`, `packaging/repo/` ni
   cachés. El Flatpak va como asset de la release, no en git.

No hace falta firmar un CLA. Al contribuir aceptas que tu aporte se publique
bajo la licencia MIT del proyecto.
