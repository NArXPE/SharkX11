# Protocolo del Attack Shark X11

Documento de referencia de SharkX11. Combina el análisis del binario oficial
(`docs/research/Informe_X11_MS4.md`), la observación de esta unidad
(`1d57:fa60`, X11 modelo `0x55`) y la comparación con implementaciones públicas
MIT citadas al final. Cada afirmación indica su nivel de evidencia:

- **[H]** observado en el binario, la documentación pública o esta unidad.
- **[D]** deducción razonable de varias evidencias.
- **[X]** desconocido o no confirmado en hardware.

## 1. Identificación

| Campo | Valor | Nivel |
|---|---|---|
| VID | `0x1D57` | [H] |
| PID receptor 2.4G | `0xFA60` | [H] |
| PID cable | `0xFA55` | [H] |
| Colección de configuración | interfaz 2, usage page `0x0B`, usage `0` | [H] |
| Colección de eventos | usage page `0x0A`, usage `0` | [H] |
| Modelo X11 | byte 1 de `0x03` = `0x55` | [H] |
| Firmware de esta unidad | `0b 08 01 12 00 00 00 00` → “1.12” | [H] |

El modelo **nunca** se deduce del PID ni del byte 2 de `0x0B`: el byte 2 de
`0x0B` es `0x01` en esta unidad. Solo cuenta el byte 1 de un informe de entrada
`0x03`. Cualquier otro modelo (`0xBE` X11PRO, `0x07` X11SE, …) se rechaza y no
se escribe nada.

## 2. Transporte

Los ajustes viajan como **feature reports** por `HIDIOCSFEATURE` /
`HIDIOCGFEATURE` sobre el nodo hidraw de la interfaz 2. En Linux el buffer
incluye el Report ID en el byte 0. Los eventos llegan por `read()` del mismo
nodo (informe de entrada `0x03`).

Tamaños (incluido el byte de Report ID), leídos del report descriptor real y
contrastados con el binario:

| ID | Bytes | Uso |
|---:|---:|---|
| `0x04` | 56 | DPI, colores por etapa, angle snap, ripple |
| `0x05` | 15 | Iluminación, temporizadores, debounce |
| `0x06` | 9 | Polling |
| `0x08` | 59 | Mapa de botones |
| `0x09` | 64 por paquete | Macro (3 paquetes) |
| `0x0B` | 8 | Versión (solo lectura) |
| `0xA0` | 8 | Handshake de lectura / ACK |

El descriptor real de esta unidad declara además `0x07`, `0x0A`, `0x10`,
`0x22`; el X11 no los usa para configuración y SharkX11 no los escribe.

### 2.1 Escritura

```
[id, len, 0x01, payload..., csum_hi, csum_lo, 0...]
```

- `len` = tamaño total del informe (incluye el ID).
- Checksum = suma de 16 bits de los bytes de datos, **big-endian** (byte alto
  primero). Cada bloque define qué rango suma.
- Tras escribir, el receptor confirma con un informe de entrada
  `03 55 50 00 ...`; `50` es el evento ACK y el siguiente byte es el estado
  (`0` = OK). SharkX11 reintenta hasta 10 veces cada 500 ms.
- En cable no hay ACK de RF: la confirmación es la lectura posterior.
- Mínimo **1 s** entre escrituras; el receptor puede bloquearse con ráfagas.
- Los ajustes se aplican de inmediato; el ratón los guarda en su flash y
  sobreviven a un apagado [H en esta unidad para 0x04/0x05/0x06/0x08].

### 2.2 Lectura (grant)

```
SET_FEATURE  A0 <id> <len> 00 <flag> 00 00 00
GET_FEATURE  A0     -> continuar solo si byte1 == 0x01
GET_FEATURE  <id>   -> <len> bytes
```

- `flag = 0` solo para `0x0B`; `1` para el resto.
- Espera: 500 ms en 2.4G, 100 ms en cable; la implementación reintenta hasta 3
  veces.
- **Un grant por lectura.** No se reutiliza el grant para dos informes.
- El `0x0B` de esta unidad devuelve el byte 1 = longitud solicitada; pedir 64
  devuelve 64 bytes, pedir 8 devuelve 8. Por eso SharkX11 pide siempre el
  tamaño exacto.

### 2.3 Layout de lectura frente a escritura

El software oficial **escribe** `0x04` con un byte fijo `0x01` en el índice 2.
La lectura de esta unidad devuelve ese layout canónico cuando se pide el tamaño
exacto (56 bytes):

```
04 38 01 00 01 3f 20 20 12 1c 38 4b 75 81 01 01 00
00 00 00 00 01 00 00 03 ff 00 00 00 ff 00 00 00 ff
ff ff 00 00 ff ff ff 00 ff ff 40 00 ff ff ff 02 0f
62 00 00 00 00
```

Si se pide un buffer mayor (por ejemplo 65), el mismo bloque llega **sin** el
byte fijo y desplazado un byte a la izquierda:

```
04 38 00 01 3f 20 20 12 1c 38 4b 75 81 01 01 00 00
00 00 00 01 00 00 03 ff ... 02 0f 62
```

La suma de los bytes 2..48 del layout desplazado es `0x0F62`, que coincide con
los bytes 49–50; en el canónico la suma de 3..49 coincide con 50–51. SharkX11
pide siempre el tamaño exacto y, aun así, normaliza ambos layouts comprobando el
checksum en la posición de escritura (50–51) o en la de lectura (49–50) e
inserta el byte fijo cuando hace falta. Así funciona también con receptores que
devuelvan el layout corto.

`0x05` se leyó con el layout canónico (checksum en 11–12) y `0x06` con su layout
de 9 bytes. La normalización también acepta la variante corta (checksum en 10–11
para `0x05`, 8 bytes para `0x06`).

## 3. Informe `0x04` — DPI y colores

| Offset | Contenido |
|---:|---|
| 0 | `0x04` |
| 1 | `0x38` (56) |
| 2 | `0x01` fijo (solo escritura) |
| 3 | angle snap 0/1 |
| 4 | ripple control 0/1 |
| 5 | máscara de etapas activas, bit i = etapa i |
| 6 | máscara “rango alto”, bit i si la etapa supera ~12000 DPI |
| 7 | copia de la máscara alta (igual que la app oficial) |
| 8..15 | código de sensor por etapa (8 etapas) |
| 16..23 | flag bajo por etapa (0/1) |
| 24 | etapa activa, 1-based |
| 25..48 | 8 × RGB (R, G, B) |
| 49 | animación de confirmación (`0x02` en la app oficial) |
| 50,51 | checksum de 3..49, big-endian |
| 52..55 | ceros |

La lectura usa los mismos campos desplazados: 2 = angle, 3 = ripple, 4 =
máscara, 5 = máscara alta, 6 = copia, 7..14 códigos, 15..22 flags, 23 etapa
activa, 24..47 colores, 48 animación, 49..50 checksum de 2..48.

### 3.1 Fórmula DPI

El slider de la app oficial va de 1 a 320:

```
DPI = 50·n          si n ≤ 200     (50..10000, paso 50)
DPI = 100·(n − 100) si n > 200     (10100..22000, paso 100)
```

Codificación (tabla `T[n] ≈ round(50n/42.55)`, extraída de `0x4ec024`):

| n | código | flag bajo | flag alto |
|---:|---:|---:|---:|
| 1..200 | T[n] | 0 | 0 |
| 201..220 | T[n] | 1 | 0 |
| 221..300 | T[n−100] | 0 | 1 |
| 301..320 | round(DPI/(42.55·4)) | 1 | 1 |

Por encima de 20000 DPI el sensor comparte un código entre dos pasos de 100; el
valor más alto gana. SharkX11 lo documenta en la UI y no oculta el redondeo.

Valores de fábrica documentados: 800/1600/2400/3200/5000/22000 DPI, etapa 2
activa, etapas 7–8 desactivadas; colores rojo, verde, azul, amarillo, cian,
magenta, naranja (`ff4000`) y blanco.

## 4. Informe `0x05` — iluminación, energía, debounce

| Offset | Contenido |
|---:|---|
| 0,1,2 | `05 0f 01` |
| 3 | modo << 4 (nibble alto); nibble bajo sin uso |
| 4 | (deep_sleep & 0xF0) \| (9 − velocidad) |
| 5 | ((deep_sleep << 4) & 0xF0) \| brillo |
| 6,7,8 | color global R, G, B |
| 9 | suspensión en minutos (1..60) |
| 10 | debounce en ms (2..25) |
| 11,12 | checksum de 3..10, big-endian |
| 13,14 | ceros |

Modos (nibble alto del byte 3):

| Valor | Modo | Descripción |
|---:|---|---|
| 0 | Apagado | LED off |
| 1 | Estático | color fijo |
| 2 | Respiración | pulso del color global |
| 3 | Neón | arcoíris con fundido |
| 4 | Respiración de color | pulso + ciclo |
| 5 | Color estático | color de la etapa DPI activa |
| 6 | Respiración mixta | pulso del color de etapa |

El X11 expone **siete** modos; los modos 8–12 de la plantilla XML están ocultos
y no se implementan. La velocidad de la UI va de 4 a 8 y se envía invertida
(`9 − velocidad`, es decir 5..1). El brillo se envía solo en los modos 1 y 5;
en el resto el firmware espera 8. `deep_sleep` se reparte entre los nibbles
altos de los bytes 4 y 5; se reconstruye como
`(b4 & 0xF0) | (b5 >> 4)`.

**Dependencia obligatoria:** el firmware ignora `0x05` si antes no ha recibido
un `0x04`. SharkX11 reenvía el bloque DPI actual antes de cada escritura de
iluminación, aunque el DPI no haya cambiado.

## 5. Informe `0x06` — polling

```
06 09 01 <rate> <~rate> 00 00 00 00
```

| Tasa | Byte | Complemento |
|---:|---:|---:|
| 125 Hz | `0x08` | `0xF7` |
| 250 Hz | `0x04` | `0xFB` |
| 500 Hz | `0x02` | `0xFD` |
| 1000 Hz | `0x01` | `0xFE` |

En cable el firmware limita el polling a 125 Hz; la UI avisa cuando detecta
`1d57:fa55`.

## 6. Informe `0x08` — botones

```
08 3B 01 <18 × 3 bytes> <csum_hi> <csum_lo>
```

Cada entrada son tres bytes `[acción, modificadores, valor]`. Acciones del
firmware confirmadas en la tabla `0x4ec3b8`:

| Acción | Bytes | Acción | Bytes |
|---|---|---|---|
| Off | `01 00 00` | Left | `02 00 00` |
| Right | `03 00 00` | Middle | `04 00 00` |
| Back | `05 00 00` | Forward | `06 00 00` |
| Doble clic | `07 00 00` | Fire | `08 00 00` |
| Scroll up | `09 00 00` | Scroll down | `0A 00 00` |
| Tilt left | `0B 00 00` | Tilt right | `0C 00 00` |
| DPI cycle | `0D 00 00` | DPI up | `0E 00 00` |
| DPI down | `0F 00 00` | Easy aim | `10 00 03` |
| Atajo | `11 <mods> <HID>` | Macro | `12 00 <slot>` |
| Media player | `15 00 00` | Prev track | `16 00 00` |
| Next track | `17 00 00` | Play/Pause | `18 00 00` |
| Stop | `19 00 00` | Mute | `1A 00 00` |
| Vol+ | `1B 00 00` | Vol− | `1C 00 00` |
| Calculator | `1D 00 00` | E-mail | `1E 00 00` |
| Browser forward | `20 00 00` | Browser back | `21 00 00` |
| Browser stop | `22 00 00` | My computer | `23 00 00` |
| Browser refresh | `24 00 00` | Browser home | `25 00 00` |
| Browser search | `26 00 00` | | |

Modificadores del atajo: bit 0 Ctrl, bit 1 Shift, bit 2 Alt, bit 3 Win. El
checksum va en 57–58 sobre 3..56, big-endian.

Ranuras visibles del X11: 0 izquierdo, 1 derecho, 2 rueda, 6 adelante, 7 atrás;
5 es ciclo DPI por defecto y no se edita en la UI. 16/17 son rueda arriba/abajo.
La app y SharkX11 rechazan un mapa sin ningún `Left` (`02 00 00`).

El ratón **no devuelve** este informe; el JSON local es la fuente de verdad.

## 7. Informe `0x09` — macros onboard

Una macro son tres feature reports de 64 bytes:

| Página | Cabecera | Contenido |
|---:|---|---|
| 0 | `09 40 <slot> 00` | modo, RGB del indicador, loops, nombre (20 bytes), nº de acciones, primeras 34 acciones |
| 1 | `09 40 <slot> 01` | 60 bytes de acciones |
| 2 | `09 0C <slot> 02` | últimas 6 acciones + checksum 16 bits big-endian en 10–11 |

Detalle de la página 0:

| Offset | Campo |
|---:|---|
| 4 | modo: 0 bucle fijo, 1 hasta pulsar tecla, 2 mientras se mantiene |
| 5,6,7 | RGB del indicador “gun” |
| 8 | repeticiones (1..255) |
| 9..28 | nombre UTF-8 de 20 bytes, relleno 0 |
| 29 | número de acciones (2 bytes = 1 acción estándar, 4 bytes = 2) |
| 30..63 | acciones |

Codificación de cada evento (máximo 100 bytes de acciones):

- Dirección: prensado `0x00`, liberado `0x80`.
- Retardo ≤ 1270 ms: `[dirección | (ms/10), código]`.
- Retardo > 1270 ms: `[dirección | ((ms%200)/10), código, ms/200, 0x03]`.
- Códigos de teclado: HID usage estándar.
- Botones del ratón: `0xF1` izquierdo, `0xF2` derecho, `0xF3` medio, `0xF4`
  atrás, `0xF5` adelante.

Checksum de escritura: suma de `P0[4..63] + P1[4..63] + P2[4..8]`, big-endian
en `P2[10..11]`. La lectura de 131 bytes usa el checksum little-endian en
129–130 sobre 3..128; SharkX11 solo la usa para diagnóstico, nunca para
confirmar una escritura.

La macro se asigna a un botón con una entrada `12 00 <slot>` en `0x08`. El X11
no confirma el contenido de la macro; la única confirmación es el ACK del
firmware. Por eso el backup es obligatorio y una verificación fallida no se
presenta como éxito.

## 8. Informe `0x03` — eventos y batería

```
[0] 03  [1] modelo  [2] clase  [3] valor0  [4] valor1
```

| Clase | Significado |
|---:|---|
| `0x10` | cambio de etapa DPI (valor0 = etapa) |
| `0x20` | cambio de etapa/color |
| `0x40` | batería: valor0 = estado, valor1 = porcentaje 0..100 |
| `0x50` | ACK de escritura: valor0 = estado (0 OK) |
| `0x70` | cambio de modo de luz |

Captura real de esta unidad con el ratón despierto:

```
03 55 40 01 36   -> modelo 0x55, batería 0x36 = 54 %, estado 1
```

En 2.4G el estado 3 indica carga; en cable el estado 2 indica batería llena.
El latido de batería llega cada ~2 s mientras el ratón está despierto. Si no
llega ningún `0x03` en 6 s, SharkX11 considera el ratón dormido y no escribe.

## 9. Informe `0x0B` — versión

Solo lectura. En esta unidad:

```
0b 08 01 12 00 00 00 00  -> firmware “1.12”
```

El byte 2 es `0x01`, no el modelo. **No escribir `0x0B`**: en al menos una
unidad documentada provocó el desemparejamiento del receptor 2.4G.

## 10. `0x0C`, `0x07`, `0x0A`, `0x10`, `0x22`

`0x0C` se lee solo en diagnóstico para saber qué expone el firmware; el X11 no
usa perfiles onboard (los perfiles son del PC). `0x07` y `0x0A` no aparecen como
cabeceras en la app oficial. `0x10` es el bootloader y `0x22` no se usa. Todos
están bloqueados para escritura.

## 11. Lista negra y reglas de seguridad

SharkX11 bloquea antes de tocar el dispositivo:

1. Cualquier escritura con un ID que no sea `0x04`, `0x05`, `0x06`, `0x08` o
   `0x09`.
2. `0x0B`, `0x0C`, `0x07`, `0x0A`, `0x10`, `0x22` y el preámbulo
   `0c 0a 01 fe 01 fe`.
3. Longitud distinta de la declarada, checksum mal formado o modelo distinto de
   `0x55`.
4. `0x08` sin ningún clic izquierdo.
5. Escrituras a menos de 1 s de la anterior.
6. Cualquier escritura con el ratón dormido, sin moverlo y reintentar.

## 12. Evidencia y referencias

- `docs/research/Informe_X11_MS4.md`: análisis del binario oficial, VAs y
  recursos XML.
- Captura de esta unidad (2026-12-12 17:10):
  `tests/fixtures/captured-x11-live.json` y `tests/fixtures/captured-x11.json`
  — `0x04`, `0x0B`, `0x06`, `0x05`, evento de batería.
- Validación en hardware: se reescribieron los bloques DPI, iluminación y
  polling con los valores leídos; cada escritura recibió ACK y el read-back
  coincidió. El informe completo está en `tests/fixtures/hardware-write-validation.json`
  durante esta sesión y la copia inicial en
  `~/.local/share/sharkx11/backups/*initial.json`.
- Implementaciones públicas consultadas solo como contraste de hechos:
  `MiguelSanzBr/attackshark-x11-linux` (MIT) y
  `clevim/OpenSharkX11` (MIT), y la documentación de
  `HarukaYamamoto0/attack-shark-x11-driver` sobre el formato de macro.
- Lo marcado como pendiente de hardware se resuelve con la checklist de
  `docs/INSTALL.md` y las pruebas marcadas `hardware`.
