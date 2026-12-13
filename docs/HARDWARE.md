# Hardware: Attack Shark X11 en Linux

## Identidad USB

```
Bus 001 Device 002: ID 1d57:fa60 Xenta 2.4G Wireless Device
```

| Modo | VID:PID | Nombre del kernel | Notas |
|---|---|---|---|
| Receptor 2.4G | `1d57:fa60` | `LXDDZ 2.4G Wireless Device` | ruta principal |
| Cable USB-C | `1d57:fa55` | Xenta USB Gaming Mouse | no lo enumera la app oficial; soportado aquí |
| Bluetooth | — | — | fuera de alcance |

El receptor expone cuatro interfaces HID. En esta unidad:

| Nodo | Uso | Descriptor |
|---|---|---|
| `hidraw0` | teclado del receptor | usage page `0x07` (keyboard) |
| `hidraw1` | ratón | usage page `0x01`/`0x09` (mouse) |
| `hidraw2` | **configuración** | usage pages `0x0A` y `0x0B` |
| `hidraw3` | consumer control | usage page `0x0C` |

SharkX11 no adivina: lee `/sys/class/hidraw/*/device/report_descriptor` y elige
el nodo cuya colección contiene `usage page 0x0B, usage 0`. Si el receptor y el
cable están conectados a la vez, prefiere el receptor salvo `--wired`.

## Descriptor real (hidraw2)

```
05 01 09 80 a1 01 85 01 05 01 19 81 29 83 15 00 25 01 95 03 75 01 81 06
95 01 75 05 81 01 c0 05 0c 09 01 a1 01 85 02 15 00 26 80 03 19 00 2a 80
03 75 10 95 01 81 00 c0 05 0a 09 00 a1 01 85 03 19 a0 29 a0 15 00 25 00
75 08 95 04 81 02 c0 05 0b 09 00 a1 01 85 04 19 01 29 01 95 37 b1 02 ...
```

La colección `0x0B` declara feature reports con estos tamaños de datos (sin el
Report ID):

| ID | Datos | Total con ID |
|---:|---:|---:|
| `0x04` | 55 | 56 |
| `0x05` | 14 | 15 |
| `0x06` | 8 | 9 |
| `0x07` | 7 | 8 |
| `0x08` | 58 | 59 |
| `0x09` | 63 | 64 |
| `0x0A` | 7 | 8 |
| `0x0B` | 7 | 8 |
| `0x0C` | 9 | 10 |
| `0x10` | 7 | 8 |
| `0xA0` | 7 | 8 |
| `0x22` | 63 | 64 |

Los tamaños se leen en tiempo de ejecución; nunca se asume un buffer de 64
bytes. El mismo receptor puede enumerar longitudes distintas.

## Permisos

Sin regla udev, `/dev/hidraw*` es `root:root 0600`. SharkX11 instala dos reglas
con prefijo **`70-`** (por debajo de `73-seat-late.rules`, que aplica
`uaccess`):

- `70-sharkx11-hidraw.rules`: `1d57:fa60` y `1d57:fa55`.
- `70-sharkx11-input.rules`: receptor `1d57:fa60` y teclado `258a:0190`
  (SINO WEALTH Gaming KB) para el grabador de macros.

Comprobación:

```bash
getfacl /dev/hidraw2      # debe mostrar user:carlos:rw-
udevadm info -q property -n /dev/hidraw2 | grep -i tag
```

No se usa el grupo `input` ni `chmod 666`: `uaccess` da acceso solo al usuario
con la sesión activa.

## Sueño y reconexión

- El ratón emite `03 55 40 <estado> <porcentaje>` cada ~2 s despierto.
- Si no llega ningún `0x03` en 6 s, SharkX11 lo considera dormido: cancela la
  lectura, muestra el aviso y pide moverlo. No reintenta a ciegas ni reanuda una
  escritura pendiente.
- Al despertar, el primer `0x03` vuelve a marcar el modelo y el estado online.
- Desconectar/reconectar el receptor cambia el número de `hidraw`; el
  descubrimiento se repite por sysfs, no por ruta fija.

## Batería y carga

| Estado (`byte 3`) | Significado |
|---:|---|
| 1 | descargando |
| 3 | cargando (2.4G) |
| 2 | batería llena (cable) |

Porcentaje = byte 4 (0..100). La app avisa al 20 % y al 10 %.

## Límites conocidos

- **Cable:** el firmware limita el polling a 125 Hz.
- **Bluetooth:** sin soporte; el X11 BLE usa GATT y no expone feature reports
  por hidraw.
- **Perfiles onboard:** el X11 no los usa; `0x0C` solo se lee en diagnóstico.
- **Botones y macros:** no hay read-back fiable; el JSON local manda.
- **Firmware/DFU:** la app oficial del X11 no tiene actualización; SharkX11
  tampoco. No se envía `0x10` (bootloader).
- **Receptor bloqueado:** si se hacen escrituras en ráfaga puede dejar de
  responder. Recuperación: apagar el ratón, encenderlo y mantener el botón DPI
  inferior hasta que el LED del receptor deje de parpadear.

## Esta unidad (2026-12-12)

- Modelo `0x55`, firmware `1.12`.
- Batería observada: 54 %, estado 1 (descargando).
- DPI de fábrica leídos: 800/1200/2400/3200/5000/22000; etapa activa 3,
  angle snap desactivado, ripple activo. Los valores por etapa pueden diferir de
  los “de fábrica” documentados si el usuario ya los cambió con la app oficial.
- El cable `fa55` no estaba conectado durante la captura; la ruta se valida en
  la checklist de `docs/INSTALL.md`.
- Validación de escritura (17:10): se reescribieron DPI, iluminación y polling
  con los valores leídos, uno por sección. Todas las escrituras recibieron ACK
  (`03 55 50 00`) y el read-back coincidió; el estado final fue idéntico al
  inicial. La copia previa está en `~/.local/share/sharkx11/backups/`.
- No se reescribieron botones ni macros en esta unidad: el mapa local no se
  puede leer del ratón y no se quiso arriesgar el mapa del usuario. Esa parte de
  la checklist sigue pendiente de una prueba explícita.
