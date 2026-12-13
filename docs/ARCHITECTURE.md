# Arquitectura de SharkX11

## Capas

```
┌─────────────────────────────┐      ┌──────────────────────────────┐
│  UI (PySide6 + QML)         │      │  CLI (sharkx11ctl)           │
│  Backend QObject + Worker   │      │  argparse, JSON output       │
└──────────────┬──────────────┘      └──────────────┬───────────────┘
               │                                     │
               └──────────────┬──────────────────────┘
                              ▼
                 ┌──────────────────────────┐
                 │ services/                │
                 │ apply · battery · macros │
                 └────────────┬─────────────┘
                              ▼
                 ┌──────────────────────────┐
                 │ model/                   │
                 │ settings · profiles ·    │
                 │ backup · state           │
                 └────────────┬─────────────┘
                              ▼
                 ┌──────────────────────────┐
                 │ device/                  │
                 │ discovery · transport ·  │
                 │ session · events         │
                 └────────────┬─────────────┘
                              ▼
                 ┌──────────────────────────┐
                 │ protocol/ (sin Qt)       │
                 │ constants · framing ·    │
                 │ descriptor · reports/    │
                 └──────────────────────────┘
```

Regla de dependencias: `protocol` no importa Qt; `device` no conoce la UI;
`services` y la UI/CLI consumen los mismos servicios. El CLI y los tests
funcionan sin PySide6.

## Interfaces clave

### `device.Session`

```python
Session(path=None, prefer_wired=False)
session.read_report(report_id) -> bytes          # grant + GET, normalizado por codec
session.write_report(raw, verify=None)           # ACK + read-back si verify
session.identify() -> dict                       # modelo, versión, transporte, batería
session.raw_read_all() -> dict[int, bytes]       # 0x0B, 0x06, 0x05, 0x04
session.add_listener(callback)                   # eventos 0x03
```

Invariantes:

- Un único lock envuelve lectura/escritura; el hilo de eventos solo lee.
- `write_report` valida ID, longitud, modelo (`0x55`), sueño, separación ≥1 s y
  ACK. Los IDs prohibidos fallan antes de tocar el dispositivo.
- `verify` recibe la lectura de vuelta; los codecs comparan campos semánticos,
  no bytes completos (la animación de `0x04` cambia).
- El `Session` es dueño del hilo `sharkx11-events`; `close()` lo detiene.

### `services.Applier`

```python
applier.read_current() -> Settings
applier.apply_section(section, settings, current=None, force=False) -> bool
applier.apply_all(settings, force_full=False) -> list[str]
```

Orden de escritura: DPI → iluminación → polling → botones → macros.
Iluminación reenvía DPI antes de `0x05` por la dependencia del firmware.
Antes de la primera escritura se guarda el snapshot inicial; cada reset y
restauración guarda además una copia `pre-*`.

### `model`

- `Settings`: dataclass agregada, JSON versionado (`schema: 1`).
- `profiles`: CRUD en `$XDG_CONFIG_HOME/sharkx11/profiles`, diff por sección,
  export/import a `~/Documentos/SharkX11`.
- `state`: mapa de botones y macros local (fuente de verdad cuando no hay
  read-back), escritura atómica.
- `backup`: snapshots con frames crudos y ajustes; `initial` es el primero y no
  se sobrescribe.

### `protocol/reports`

Cada módulo expone `parse(raw) -> Dataclass`, `encode(obj) -> bytes`,
`diff(old, new) -> bool` y normaliza el layout de lectura. Son funciones puras,
probadas con fixtures reales.

## GUI

`ui/app.py` contiene:

- `Backend`: propiedades QML (`settings`, `draft`, `dirty`, `info`, `battery`,
  `profiles`, `backups`, `diagnostics`, `busy`, `connected`), señales y slots.
- `Worker`: vive en un `QThread`; abre `Session` y ejecuta lecturas/escrituras.
  La UI nunca bloquea el hilo gráfico: los botones muestran *Trabajando…* y el
  resultado vuelve por señales.
- `Tray`: `QSystemTrayIcon` con batería, perfil activo, abrir y salir.
- Autostart: escribe `~/.config/autostart/io.github.carlos.SharkX11.desktop`
  (ruta del host también dentro del Flatpak).
- i18n: español como idioma fuente; inglés en
  `resources/translations/en.qm`.

El `draft` es la copia editable; `applySectionNow` / `applyAllNow` envían esa
copia al worker. Tras un `success` se recarga del dispositivo y se limpia
`dirty`.

## Datos en disco

| Ruta | Contenido |
|---|---|
| `$XDG_CONFIG_HOME/sharkx11/profiles/*.json` | perfiles de PC |
| `$XDG_CONFIG_HOME/sharkx11/state.json` | botones y macros locales |
| `$XDG_CONFIG_HOME/sharkx11/active.json` | perfil activo |
| `$XDG_DATA_HOME/sharkx11/backups/*.json` | snapshots y copias pre-escritura |
| `~/.config/autostart/io.github.carlos.SharkX11.desktop` | autostart |

Dentro del Flatpak, `XDG_CONFIG_HOME` apunta a `~/.var/app/io.github.carlos.SharkX11/config`.

## Referencias

- `docs/PROTOCOL.md` — contrato byte a byte.
- `docs/HARDWARE.md` — USB, hidraw, udev y límites.
- `docs/INSTALL.md` — instalación y validación.
- `tests/fixtures/captured-x11.json` — captura real usada por los tests.
