# Attack Shark X11 — Análisis de la app oficial (MS_4) para un configurador Linux

**Documento de ingeniería inversa, solo lectura.**  
Artefacto analizado: `AttackShark.exe` (PE32, 32 bits, compilado 2025‑10‑28) y recursos `res/MS/MS_4/*` de la aplicación oficial extraída en:

```
/tmp/opencode/openchamber/8ca25bb8814454ae/extracted/app
```

Convención de evidencia usada en todo el documento:

- **[H] HECHO** — observado directamente en un XML, una cadena o una instrucción concreta. Se cita archivo/línea o VA (dirección virtual) del binario.
- **[D] DEDUCCIÓN** — explicación razonable de varias evidencias, pero no probada de forma aislada.
- **[X] DESCONOCIDO** — no se ha podido determinar con la evidencia disponible; no debe implementarse a ciegas.

> Nota: las direcciones del `.exe` son VA (image base `0x400000`). El desensamblado completo está en `/tmp/opencode/attack_dis.txt`; las cadenas, en `/tmp/opencode/attack_strings_utf16.txt` y `/tmp/opencode/attack_strings_ascii.txt`.

---

## 1. Resumen ejecutivo

1. **El X11 es el índice 3 del firmware/app**: la app lee un *input report* HID con `report[0] == 0x03` y usa `report[1]` como código de modelo; `0x55 → índice 3 → MS_4 → "X11 Mouse"` [H].
2. **La app no habla HID “a pelo” con el ratón**: carga dinámicamente `hiddriver_4.dll` y resuelve `Set_VIDPID`, `Open_DevMonitor`, `Close_DevMonitor`, `Open_FeatureDevice`, `Close_FeatureDevice`, `SetFeature`, `GetFeature` [H]. `hiddriver_4.dll` es idéntico byte a byte a `hiddriver_1..18.dll`; solo `hiddriver_4k_1.dll` difiere [H].
3. **Hay dos transportes**: *feature reports* vía `SetFeature/GetFeature` de `hiddriver_4.dll` (el que activa el X11 si `Open_FeatureDevice` tiene éxito) y *write* directo vía `hidapi.dll` (`_hid_write`/`_hid_read`/`_hid_get_feature_report`) [H/D].
4. **El protocolo de configuración está en el `.exe`, no en la DLL**: los reportes de salida observados son `0x04`, `0x05`, `0x06`, `0x08`, `0x09`, `0x0C` y `0xA0` [H]. `hiddriver_4.dll` solo transporta bytes y monitoriza el *input report* `0x03` [H].
5. **La batería llega por el flujo de eventos** `report[0]=0x03` con el formato `[03, 07, 40, estado, porcentaje]`; el porcentaje es el byte 4 (0–100) y el byte 3 codifica estado/carga [H].
6. **El handshake de escritura es `0x04/0x0C` + `0xA0`**, con ACK en `respuesta[1] == 0x01` y reintentos [H/D].
7. **Los XML no contienen los valores reales del X11**: son plantillas con defaults a veces inválidos (p. ej. `value=3` con `min=4`). El firmware/app rellena rangos y valores en código [D].
8. **`ms_4_lightpage.xml` parece huérfano**: no hay cadena que lo referencie en el binario y `main.xml` solo incluye `ms_4_page.xml`; la UI real de luz es la sección oculta de `ms_4_page.xml` (7 modos visibles, 5 ocultos) [H/D].
9. **La app solo enumera `VID_1D57` con `PID_FA60` y `PID_FA65`** [H]. El X11 cableado del usuario es `1d57:fa55`, que **no aparece** en la app oficial: es una trampa importante para Linux [H/D].

---

## 2. Identificación del dispositivo y del modelo

### 2.1 VID/PID

| Elemento | Evidencia | Nivel |
|---|---|---|
| `VID_1D57`, `PID_FA60`, `PID_FA65` son las cadenas de enumeración de la app | `attack_strings_utf16.txt` líneas 248–250 | [H] |
| El receptor 2.4 GHz del X11 es `1d57:fa60` (contexto del usuario) | dato aportado por el usuario | [H] |
| El X11 cableado es `1d57:fa55` | dato aportado por el usuario | [H] |
| La app **no** incluye `PID_FA55` en sus cadenas de enumeración | búsqueda exhaustiva en `attack_strings_utf16.txt`/`ascii` | [H] |
| Por tanto, el configurador Linux debe soportar explícitamente `fa55` aunque la app oficial Windows no lo haga | consecuencia directa | [D] |

### 2.2 Detección de modelo

Función de detección: **VA `0x4137B0`** [H].

- Abre el dispositivo y hace `_hid_read(handle, buf, 100)` (import `hidapi.dll` en `0x4e4690`).
- Exige `buf[0] == 0x03`.
- Usa `buf[1]` como código de modelo y lo mapea a un índice de página.

Tabla de mapeo en **VA `0x413918`** [H]:

| Código | Índice | Modelo (`res/main.xml`) |
|---:|---:|---|
| `0x85` | 0 | X6 Mouse |
| `0x4D` | 1 | X3 Mouse |
| `0x10` | 2 | R1 Mouse |
| **`0x55`** | **3** | **X11 Mouse** |
| `0x4E` | 4 | X3MAX Mouse |
| `0xB1` | 5 | X1 Mouse |
| `0xBE` | 6 | X11PRO |
| `0x01` | 7 | X3PRO |
| `0x03` | 8 | V5SE |
| `0x07` | 9 | X11SE |
| `0x02` | 10 | X8SE |
| `0x06` | 11 | X8 Plus |
| `0x08` | 12 | X8 PRO |
| `0x04` | 13 | G3 |
| `0x0E` | 14 | G3 PRO |
| `0xE5` | 15 | V3 PRO |
| `0x24` | 16 | V6 |
| `0xEA` | 17 | V3 |

Los nombres y el orden están en `res/main.xml` líneas 299–317 (`option_device_1` … `option_device_18`); el X11 es `option_device_4`, texto `"X11 Mouse"` (línea 303) [H].

### 2.3 Recurso de UI asociado

- El X11 se monta con `res/main.xml:234–235`: `virtualwnd="MS_4_Page"` + `Include source="MS/MS_4/ms_4_page.xml"` [H].
- Clase RTTI `.?AVCMS_4_Page@@` y TD/COL en `0x521B90`/`0x516490` [H].
- El objeto de página del índice 3 vive en el bloque `ebx+0x5C0668` (dispatch de mensajes) y en `ebx+0x133B50` (notificación de conexión) [H].

---

## 3. Arquitectura del software oficial

### 3.1 Capa de UI

- UI propietaria **DuiLib** (XML + `DuiLib.dll`), común a todos los modelos. Cada modelo tiene su carpeta `res/MS/MS_N/` y su clase `CMS_N_Page`.
- El X11 usa:
  - `ms_4_page.xml` — página principal (botones, DPI, luz, polling, atributos, energía, perfiles, batería).
  - `ms_4_menu.xml` — menú contextual de acciones de botón.
  - `ms_4_macropage.xml` — gestor/editor de macros.
  - `selectmacro.xml` — selector de macro y modo de bucle.
  - `profilename.xml` — diálogo de nombre de perfil.
  - `ms_4_lightpage.xml` — **no referenciado** por el binario (huérfano) [H].

### 3.2 Capa de transporte

`AttackShark.exe` importa **`hidapi.dll`** de forma estática [H]:

```
_hid_get_feature_report@12   0x4e4684
_hid_send_feature_report@12  0x4e4688
_hid_set_nonblocking@8       0x4e468c
_hid_read@12                 0x4e4690
_hid_write@12                0x4e4694
_hid_init@0                  0x4e4698
_hid_enumerate@8             0x4e469c
_hid_open_path@4             0x4e46a0
_hid_free_enumeration@4     0x4e46a4
```

Además, la página del X11 **carga en tiempo de ejecución** `hiddriver_4.dll` (cadena UTF‑16 en el binario) y resuelve por `GetProcAddress` [H]:

| Export de `hiddriver_4.dll` | Se guarda en | Uso |
|---|---|---|
| `Set_VIDPID` | página `+0x48` | fija VID/PID antes de abrir |
| `Open_DevMonitor` | `+0x30` | abre el canal de *input reports* y registra el mensaje de ventana |
| `Close_DevMonitor` | `+0x34` | cierra el monitor |
| `Open_FeatureDevice` | `+0x38` | abre el canal de *feature reports* |
| `Close_FeatureDevice` | `+0x3C` | cierra el canal de features |
| `SetFeature` | `+0x40` | escritura de feature report |
| `GetFeature` | `+0x44` | lectura de feature report |

Evidencia: **VA `0x49E3CB`** empuja la ruta de `hiddriver_4.dll`, `LoadLibraryW` en `0x49E40B`, y los `GetProcAddress` en `0x49E418–0x49E474` con nombres en `0x4F2FBC … 0x4F3020` [H].

> **Corrección importante:** la hipótesis inicial de que la app solo usaba `hidapi` es incompleta. Para MS_4, la app **usa `hiddriver_4.dll`** cuando `Open_FeatureDevice` funciona; `hidapi` queda como transporte alternativo (modelos con *report device* o *write* directo) [H/D].

### 3.3 Apertura de la página (secuencia real)

En **VA `0x41DE33–0x41DE68`** [H]:

```
Set_VIDPID(vid = [page+0x60], pid = [page+0x64])
Open_DevMonitor(hwnd = [page+0x168], msg1 = 0x6A3, msg2 = 0x6A4)
if (Open_FeatureDevice() != 0) {
    [page+0x400] = 1          // transporte feature activo
    ...
} else {
    [page+0x400] = 0          // transporte alternativo
}
```

- `0x6A3` es el mensaje que `hiddriver_4.dll` envía al `HWND` con los bytes del *input report* `0x03`.
- `0x6A4` se usa para notificar conexión/desconexión.
- El despachador global de mensajes por página está en **VA `0x410BF4`**: el X11 (índice 3) usa la base `0x6A1` y se enruta a `0x424740` [H].
- El flag `[page+0x400]` decide el camino en el despachador de escritura `0x444E80` [H].

### 3.4 Los dos caminos de escritura

**VA `0x444E80`** (despachador genérico) [H]:

| Condición | Comportamiento |
|---|---|
| `packet[0] == 0x09 && [page+0x400] == 1` | Construye un reporte de 64 bytes `09 40 index chunk [0x3C bytes]`; dos chunks (stride `0x3C`); `SetFeature` (`[page+0x40]`); espera 200 ms; longitud `0x40`. |
| `[page+0x400] == 1` (resto) | `SetFeature` con el buffer y longitud del llamador; hasta 5 reintentos; 200 ms. |
| `[page+0x410] != 0` y `packet[0] == 0x09` | Subida de macro: 3 chunks de `0x40`; el índice 2 fuerza `byte[1]=0x0C`; `_hid_send_feature_report` con handle `[page+0x11DE2C]`; hasta 10 iteraciones. |
| `[page+0x414]` o `[page+0x418]` y `packet[0] == 0x09` | Reporte `0x04`: `04 40 index [0x3B bytes] cksum_hi cksum_lo`; longitud `0x41`; dos índices; `_hid_write` con `[page+0x11DE34]` o `[page+0x11DE3C]`; espera 1000 ms. Índice 1: `byte[1]=0x39`, checksum sobre 55 bytes. |
| `[page+0x404]` y `packet[0] != 0x06` | Pasa por `0x40ACD0` sobre `[page+0xF82B4]` (procesado/validación). |

> **Para Linux:** no hace falta replicar `hiddriver_N.dll`. Hay que replicar el **contenido** de los reportes y su temporización. El camino feature (`SetFeature`/`GetFeature`) es el que usa el X11 en Windows [H/D].

---

## 4. Inventario funcional del X11 (MS_4)

### 4.1 Botones

`ms_4_page.xml` [H]:

- 18 ranuras `ms_4_btn_key_1..18`.
- **Visibles:** 1, 2, 3, 7, 8 (líneas 13, 17, 21, 25, 29).
- **Ocultas:** 4, 5, 6, 9–18 (contenedores con `visible="false"`, desde la línea 31).
- Iconos: `skins/ms_4/mouse/1.png` … `7.png`.

Acciones del menú (`ms_4_menu.xml`) [H]:

| Acción | ID de texto | Español (`ES.xml`) |
|---|---|---|
| Clic izquierdo | `left_click_text` | Clic Izquierdo |
| Clic derecho | `right_click_text` | Clic Derecho |
| Clic medio | `wheel_click_text` | Clic Medio |
| Adelante | `forward_text` | Adelante |
| Atrás | `backward_text` | Atrás |
| Doble clic | `double_click_text` | Doble Clic |
| Botón de fuego | `fire_button_text` | Botón de Fuego |
| Apuntar fácil | `easy_aim_text` | Apuntar Fácil |
| Bucle de LED | `led_loop_text` | Bucle de LED (**oculto**) |
| Asignar atajo | `assign_shortcut_text` | Asignar un Atajo |
| Seleccionar macro | `select_macro_text` | Seleccionar una Macro |
| Rueda arriba | `scroll_up_text` | Desplazar Arriba |
| Rueda abajo | `scroll_down_text` | Desplazar Abajo |
| Título derecha/izquierda | — | **oculto** |
| Botón apagado | `button_off_text` | — |
| Ciclo DPI / DPI arriba / DPI abajo | `dpi_cycle_text`, `dpi_up_text`, `dpi_down_text` | — |
| Multimedia / navegador / atajos | — | — |

- **No hay** entradas de “ciclo de perfil” en el menú del X11 (a diferencia de MS_10) [H].
- El botón físico 1/2/3/7/8 se corresponde con izquierdo/derecho/rueda/adelante/atrás; los demás son lógicos/ocultos [D].

### 4.2 DPI

`ms_4_page.xml` [H]:

- **8 etapas** `ms_4_ver_dpi_1..8`; visibles 1–6, **ocultas 7–8** (`visible="false"`, líneas 250 y 261).
- Slider por etapa: `min="1" max="320" value="3"`, vertical.
- Etiqueta superior fija `22000`; inferior `50` → rango publicitado **50–22000 DPI** (líneas 178–190).
- Valor por etapa: `ms_4_edit_dpi_N` con `text="10000"`, `maxchar="5"` (10000 es plantilla).
- Color por etapa: `ms_4_btn_dpi_color_1..8`; **1–4 con `visible="false"`** (líneas 192/203/214/225); 5–6 visibles; 7–8 quedan dentro de contenedores ocultos (líneas 250/261), así que el color de etapa no se expone en X11 [H].
- Botones: `ms_4_btn_apply_dpi` visible; `ms_4_btn_reset_dpi` **oculto** [H].
- **HECHO en código:** el reporte `0x04 0x38` recorre **8 etapas**, construye un bitmask de etapas activas y codifica los valores DPI (VA `0x4459D0–0x445DF0`) [H]. Confirma que el firmware soporta 8 etapas aunque la UI solo muestre 6.
- La fórmula exacta slider `1..320` → DPI `50..22000` no está en el XML; el código aplica una transformación con umbral `0x208` (520) y escalado por 100 [D/X]. **No asumir** una interpolación lineal.

### 4.3 Iluminación

**UI real (sección de `ms_4_page.xml`, inicialmente `visible="false"`)** [H]:

- Combo `ms_4_combo_light` con 12 entradas, pero **solo 7 visibles** (`ms_lightmode1..7`); 8–12 con `visible="false"` (líneas 293–304).
- Combo BLE `ms_4_combo_light_ble` **oculto**, con 6 entradas `ms_4_lightmode1..6`.
- Brillo: `min="1" max="8" value="3"`.
- Velocidad de respiración: `min="4" max="8" value="3"` (**default inválido**, el código lo corrige) [H/D].
- Color: `ms_4_btn_light_color` (un solo color).

Modos en español (`res/lan/ES.xml:220–231`) [H]:

| # | Texto |
|---:|---|
| 1 | LED Apagado |
| 2 | Estático |
| 3 | Respiración |
| 4 | Neón |
| 5 | Respiración de Color |
| 6 | Color Estático |
| 7 | Respiración Mixta |
| 8 | Ola Arcoíris *(oculto en X11)* |
| 9 | Relámpago *(oculto)* |
| 10 | Color Estático Mixto *(oculto)* |
| 11 | Marquesina *(oculto)* |
| 12 | Marquesina 2 *(oculto)* |

**`ms_4_lightpage.xml`** (140 líneas) describe 12 modos, 16 colores predefinidos, edición RGB, paleta, brillo `1..8 value=10` y respiración `1..8 value=2`. **No hay ninguna cadena en `AttackShark.exe` que lo referencie** (búsqueda de `lightpage` = 0 resultados) y `main.xml` solo incluye `ms_4_page.xml`; por tanto **no hay evidencia de que sea la UI del X11 en esta versión** (probablemente resto de otra variante MS_4) [H/D]. No usarlo como fuente de comportamiento.

### 4.4 Tasa de sondeo (polling)

`ms_4_page.xml:334–340` [H]:

- 4 opciones: `ms_4_btn_prate_1..4` con imágenes `125_1.png`, `250_1.png`, `500_1.png`, `1000_1.png`.
- Etiquetas (`ES.xml:50–53`): `Ahorro de Energía`, `Oficina`, `Gaming`, `E-sports`.
- El valor por defecto no está marcado con `selected="true"` en el XML (lo fija el código) [D].
- El reporte que transporta polling no está identificado byte a byte; candidatos: nibble `[page+0x948]` en `0x04/0x38`, o campos de `0x05` [D/X]. **No inventar el byte.**

### 4.5 Atributos del ratón

`ms_4_page.xml` [H]:

| Función | Control | Rango/valores | Estado |
|---|---|---|---|
| Distancia de despegue (LOD) | `ms_4_check_lift_of_distance` | 2 opciones | **`visible="false"`** (línea 377) |
| Debounce | `ms_4_slider_key_debounce` | `min=2 max=25 value=1` | visible |
| Ripple control | `ms_4_option_ripple_control_1/2` | Off / On | visible |
| Angle snap | `ms_4_option_angle_snap_1/2` | Off / On | visible |
| Motion sync | `ms_4_check_motion_sync` | 2 opciones | **`visible="false"`** (línea 410) |
| Despertar al mover | `ms_4_check_movemode` | checkbox | **`visible="false"`** |

> El `value=1` del debounce está por debajo de `min=2`: otra prueba de que los defaults del XML son plantillas [H].

### 4.6 Energía

`ms_4_page.xml:342–376` [H]:

- `ms_4_slider_light_off`: apagado de luz, `min=1 max=60` (minutos).
- `ms_4_slider_sleep_timer`: sueño, `min=1 max=60` (minutos).
- `ms_4_check_movemode` (despertar al mover): oculto.
- Textos: `sleep_timer_1_text` … `sleep_timer_4_text`, `sleep_device_text` (“¡Dispositivo en Sueño!”).
- El X11 expone **dos** temporizadores (luz y sueño), no el “sueño profundo” en segundos de otros modelos [D].

### 4.7 Batería

- `ms_4_progress_power`: `Progress` `min=0 max=100 value=100` (línea 124) [H].
- Texto `power_text` → “Batería” (`ES.xml:28`).
- `low_power_text` → “It needs to be charged” (sin traducir) y `charging_text` → “Cargando” [H].
- Actualización en vivo por el flujo de eventos `0x03` (ver §5.4) [H].

### 4.8 Perfiles

`ms_4_page.xml:92–133` [H]:

- Lista `ms_4_list_profile`.
- Botones: añadir, eliminar, renombrar, importar, exportar.
- `ms_4_profile_reset_btn` **oculto** (`visible="false"`, línea 113).
- Botón global `ms_4_btn_reset` visible (línea 133) para reset de fábrica.
- No hay ficheros de perfil locales en `Data/` (solo `CONFIG.ini`); los perfiles viven en el ratón y la importación/exportación usa diálogos de fichero (`COMDLG32.dll`) [H/D].
- El X11 **no** tiene “ciclo de perfil” en el menú de botones [H].

### 4.9 Macros

`ms_4_macropage.xml` + `selectmacro.xml` [H]:

- Gestor con lista, añadir, eliminar, grabar, insertar evento de ratón.
- Lista de acciones: `Tecla | Acción | Retraso (ms)`.
- Modos de retraso: `Grabar Retraso`, `Retraso Predeterminado` (10 ms), `Retraso Mínimo`.
- Editar, subir, bajar, borrar, limpiar.
- Importar/exportar.
- Pestaña `Guardar/Cancelar` **oculta**.
- Nombre de macro: máx. 20 caracteres [H].
- Nombre de perfil: máx. 30 caracteres (`profilename.xml:7`) [H].
- Modos de reproducción (`selectmacro.xml`): “Cualquier Tecla para Detener” y “Presionar y Mantener, Soltar para Detener”; “Veces de Bucle” 1..N [H].

---

## 5. Protocolo HID observado

> Todo lo de esta sección es **[H]** salvo lo marcado como [D]/[X]. Las longitudes y offsets son los del buffer que la app pasa a `SetFeature`/`_hid_write` (incluye el Report ID como byte 0).

### 5.1 Resumen de reportes

| ID | Dirección | Longitud típica | Emisor / VA | Función observada | Nivel |
|---:|---|---:|---|---|---|
| `0x03` | IN | 5 | `hiddriver_4.dll` `0x10001A70`; app `0x4137B0` | Modelo + eventos + batería | [H] |
| `0x04` | OUT | `0x41` / `0x40` | `0x444E80`, `0x4479E6` | Blob indexado / preparación `0x0C` / DPI `0x38` | [H/D] |
| `0x05` | OUT | `0x0F` | `0x44577C` / `0x44582A` | “Performance” (DPI/polling/atributos) | [H/D] |
| `0x06` | OUT | `0x09` | `0x445861` / `0x44587B` | Comando corto con checksum negado | [H/D] |
| `0x08` | OUT | `0x3B` | `0x446230` / `0x446273` | Tabla de botones/perfil | [H/D] |
| `0x09` | OUT | `0x3C`×2, `0x40`×3, `0x6F` | `0x444E80`, `0x445E42` | Blob de ajustes / macro | [H] |
| `0x0C` | OUT | `0x0A` | `0x4456E8` | “Aplicar/commit” `0A 01 FE 01 FE` | [H] |
| `0xA0` | OUT/IN | 8 | `0x447A8D` / `0x447880` | Handshake/ejecución con ACK | [H] |

IDs `0x07` y `0x0A`: **no se han encontrado** como cabeceras de reporte en el binario; no usarlos [H/X].

### 5.2 Framing y checksum

- Los reportes llevan el **Report ID en el byte 0**. En varios, el byte 1 actúa como subtipo/longitud lógica (`0x05`→`0x0F`, `0x06`→`0x09`, `0x08`→`0x3B`, `0x09`→`0x6F`); en `0x04` el byte 1 identifica el subtipo (`0x0C`, `0x38`, `0x40`) [H].
- Checksum observado: **suma de 16 bits little‑endian**, almacenada **byte alto y luego byte bajo**:
  - `0x04/0x38`: suma sobre los bytes de datos; `cksum_hi`/`cksum_lo` al final [H].
  - `0x08/0x3B`: suma sobre `0x39` bytes [H].
  - `0x09/0x6F`: suma sobre los datos; al final `hi`, `lo` (VA `0x446145–0x44618F`) [H].
  - `0x04/0x0C`: suma sobre los **primeros 10 bytes** (VA `0x447A00–0x447A29`) [H].
- `0x06` usa **NOT bit a bit** del byte de datos como “checksum” (`not cl`, VA `0x44586D`) [H].
- El chunking `0x09/0x40` **no** lleva checksum; usa `index` + `chunk` + `0x3C` bytes de payload [H].

### 5.3 Secuencia de escritura/commit

1. Se envían los reportes de configuración (`0x04/0x38`, `0x05`, `0x06`, `0x08`, `0x09/0x6F`, …) [H].
2. Se envía `0x0C` = `0C 0A 01 FE 01 FE …` (longitud `0x0A`) como “aplicar” [H].
3. Para comandos que requieren ejecución/confirmación se usa **`0xA0`** [H]:
   - Paquete de 8 bytes: `A0 a b c …` (los 3 argumentos van en bytes 1,2 y 4; el byte 3 se fuerza a 0 en el camino de reintento) [H/D].
   - Se escribe con `SetFeature` (si `[page+0x400]==1`) o `_hid_write` [H].
   - Se lee la respuesta con `GetFeature` / `_hid_get_feature_report` y se considera **ACK si `respuesta[1] == 0x01`** (VA `0x447B06`) [H].
   - Si no hay ACK: se espera 100 ms y se reintenta (hasta 1 vez en el camino observado) [H].
4. Antes del `0xA0`, en el camino no‑feature se escribe `0x04/0x0C` con longitud `0x40` y payload `A0 a b c 00…` + checksum (VA `0x4479E6–0x447A5E`) [H].

### 5.4 Flujo de entrada (`0x03`): modelo, eventos y batería

`hiddriver_4.dll`, bucle de monitor **VA `0x10001A70`** [H]:

- `ReadFile` sobre el handle de monitor.
- Exige `buf[0] == 0x03` y al menos 1 byte.
- Empaqueta:
  - `wParam = buf[1] | (buf[2] << 8)`
  - `lParam = buf[3] | (buf[4] << 8)`
- `PostMessageA(hwnd, msg, wParam, lParam)` con `msg` = el que pasó la app (`0x6A3` para X11).
- Cadena de depuración: `"InputReportBuffer:%x, %x, %x, %x, %x"` (`0x1000E2A8`).

La app combina `wParam << 16 | (lParam & 0xFFFF)` y lo pasa a `0x421C20` (VA `0x42475D–0x42476C`) [H].

Decodificación en `0x421C20` / `0x421E10` [H]:

- Si el word alto es `0x7F00`:
  - `0x7F000001` → dispositivo conectado (abre feature device).
  - `0x7F000002` → dispositivo desconectado (cierra).
  - `0x7F000000` → estado neutro.
- Si el word alto está en `0x1000..0x8FFF`, se interpreta como evento. El **byte bajo del word alto** (es decir, `buf[1]`) actúa de subcomando/parámetro y el **word bajo** (`buf[3..4]`) de valor:
  - **`0x10xx`**: cambio de etapa DPI; `xx` = etapa (`1..8`); actualiza combo/etapa.
  - **`0x20xx`**: etapa/color DPI (nibbles); actualiza controles `+0x36C` y `+0x938`.
  - **`0x40xx`**: **batería**; estado y porcentaje van en el word bajo (ver abajo). `xx` = 2 → refresco, 3 → habilitar “aplicar”.
  - **`0x50xx`**: flag interno (`[page+0x424]`).
  - **`0x60xx`**: valor interno (`[page+0x174]`), rango 1..10.
  - **`0x70xx`**: brillo/atributo por nibble (`[+0x950]`).
  - **`0x80xx`**: selección interna, rango 1..5.

**Batería (HECHO):**

Para `0x4000` (VA `0x422188–0x422229`):

```
low  = lParam
estado    = low & 0xFF        // byte 3 del reporte
porcentaje = (low >> 8) & 0xFF // byte 4 del reporte
```

- Si `porcentaje <= 100`: se guarda en `[page+0x174]` y se llama a `0x423690(porcentaje)` para actualizar la barra.
- `estado == 2` y `estado == 3` tienen ramas propias (baja energía / carga) [H/D].
- Por tanto, el reporte completo es:

```
[0] = 0x03   Report ID
[1] = subcomando / parámetro (byte bajo del código de evento)
[2] = clase de evento (0x10, 0x20, 0x40, 0x50, 0x60, 0x70, 0x80)
[3] = estado (batería) / parámetro
[4] = porcentaje 0..100 (batería) / parámetro
```

> El empaquetado real es `wParam = buf[1] | (buf[2]<<8)` y `lParam = buf[3] | (buf[4]<<8)`; la app combina `wParam<<16 | (lParam & 0xFFFF)`. Por eso la “clase” de evento sale en el **byte 2** y el subcomando en el **byte 1** [H].
>
> Atención: la **detección de modelo** lee `buf[1]` como `0x55` en otro canal/consulta, no en este flujo de eventos. Son dos usos distintos del mismo Report ID en colecciones HID distintas [D]. En Linux conviene separar: *feature/control* para modelo, *input* para eventos/batería.

### 5.5 Contenido de los reportes de configuración

- **`0x04 / 0x38`** (VA `0x4459D0`): DPI.
  - `byte0=0x04`, `byte1=0x38`, `byte2=0x01`.
  - `byte3 = (dpi_flag_a << 4) | dpi_flag_b`.
  - `byte4 = (dpi_flag_c << 4) | dpi_flag_d`.
  - `byte5` = bitmask de 8 etapas activas.
  - A continuación, 8 etapas codificadas con umbral `0x208` (520) y escalado (fórmula exacta [X]).
  - [H] estructura; [D] semántica de cada nibble.
- **`0x05 / 0x0F`** (VA `0x445730–0x44582A`): 15 bytes.
  - Fuentes: `[+0x924]`, `[+0x928]`, `[+0x92C]`, `[+0x930]`, `[+0x950]`, `[+0x95C]`, `[+0x960..0x962]`.
  - Checksum al final (suma de los bytes de datos).
  - [H] estructura; [D] “performance/DPI/polling”.
- **`0x06 / 0x09`** (VA `0x445838–0x44587B`): 9 bytes.
  - `byte3 = ((stage_color+1) << 4) | (stage+1)`; `byte4 = ~byte3`.
  - [H] estructura; [D] selección de etapa/color DPI.
- **`0x08 / 0x3B`** (VA `0x446230–0x446379`): tabla de botones/perfil.
  - Construye registros de 3 bytes desde `[page+0x11DE44]` y una tabla global en `0x4E736C` (stride `0x14`).
  - Total hasta `0x3A` (58) bytes; checksum sobre `0x39`.
  - [H] estructura; [D] mapeo tecla/acción.
- **`0x09 / 0x6F`** (VA `0x445E42–0x4461A3`): macro.
  - Marca eventos con `0xF6`, codifica delays y teclas; termina en `0x62`/`0x6D`; checksum `hi`/`lo`.
  - [H] estructura; [D] formato exacto del evento.
- **`0x0C`** (VA `0x4456E8`): `0C 0A 01 FE 01 FE` — “aplicar” [H].
- **`0x04 / 0x0C`** (VA `0x4479E6`): preparación/commit con payload `A0 a b c` y checksum; longitud `0x40` [H].
- **`0xA0`**: control/ejecución con ACK `respuesta[1] == 1` [H].

---

## 6. Valores por defecto y rangos (lo que se sabe y lo que no)

| Función | XML (plantilla) | Rango real | Nivel |
|---|---|---|---|
| Etapas DPI | 8 (6 visibles + 2 ocultas) | 8 | [H] |
| DPI | slider `1..320`; etiquetas `50..22000`; edit `10000` | 50–22000 publicado; fórmula [X] | [H/D/X] |
| Color DPI | 8 botones; 1–4 ocultos | 8 | [H] |
| Modos de luz | 7 visibles (de 12) | 7 en X11 | [H] |
| Brillo | `1..8` | 1–8 | [H] |
| Respiración | `4..8` (default `3` inválido) | 4–8 | [H] |
| Polling | 125/250/500/1000 | 4 valores | [H] |
| Debounce | `2..25` (default `1` inválido) | 2–25 | [H] |
| LOD | 2 opciones | oculto en X11 | [H] |
| Ripple / Angle snap | Off/On | 2 | [H] |
| Motion sync | Off/On | oculto | [H] |
| Apagado de luz | `1..60` | 1–60 min | [H] |
| Sueño | `1..60` | 1–60 min | [H] |
| Batería | `0..100` | 0–100 % | [H] |
| Botones | 18 ranuras, 5 visibles | 5 físicos/lógicos | [H] |
| Nombre de perfil | máx. 30 | 30 | [H] |
| Nombre de macro | máx. 20 | 20 | [H] |

**Defaults reales del firmware:** [X]. El XML no los guarda; hay que leerlos del dispositivo (reportes de estado) o del primer `GetFeature`.

---

## 7. MS_4 frente a otros modelos (solo lo relevante)

- **MS_10** (u otro) tiene entradas de **ciclo de perfil** en el menú; MS_4 **no** [H].
- MS_4 usa **8 etapas DPI**; la UI muestra 6. Otros modelos pueden mostrar más/menos [H/D].
- MS_4 tiene **7 modos de luz** visibles; `ms_4_lightpage.xml` (12 modos) pertenece a otra variante y **no se usa** aquí [H].
- El X11 no expone LOD, motion sync ni despertar al mover; otros modelos sí [H].
- El mismo `hiddriver_N.dll` sirve para todos los modelos: **no contiene lógica de modelo**; solo transporte y monitor [H].
- El código de modelo `0x55` es exclusivo del X11 en esta tabla; no confundir con `0x55` de otros contextos [H].

---

## 8. Riesgos y trampas para el configurador Linux

1. **No reutilizar `hiddriver_4.dll`**: es Windows/`HID.DLL`/`SetupAPI`. En Linux hay que hablar HID directo (`hidraw` o `libusb`), respetando los reportes [H/D].
2. **Distinguir los dos transportes**: el X11 en Windows usa *feature reports* (`SetFeature`/`GetFeature`). En Linux, `HIDIOCSFEATURE`/`HIDIOCGFEATURE` sobre `hidraw` es el equivalente natural; si el dispositivo expone el mismo *usage page*, funcionará [D].
3. **Longitudes exactas**: los buffers incluyen el Report ID. En `hidraw` la longitud debe ser la del reporte (64/65 según endpoint); no reutilizar buffers de 64 sin ajustar [D].
4. **Checksum little‑endian con orden `hi, lo`**: es fácil equivocarse. Verificar con `0x08/0x3B` y `0x09/0x6F` [H].
5. **`0x06` no usa suma, usa NOT** del byte [H].
6. **Temporización**: 200 ms entre chunks, 1000 ms en el camino `0x04/0x40`, 100 ms antes de leer ACK [H]. No enviar en ráfaga.
7. **ACK = `respuesta[1] == 1`**, no `respuesta[0]` [H].
8. **Índice de página**: los reportes/chunks llevan un índice; el X11 es el índice 3. No hardcodear 0 [H].
9. **`0x09` tiene dos modos**: con `[page+0x400]==1` es `09 40 …` (feature, 2 chunks); sin él es `09 6F` (macro). No mezclarlos [H].
10. **Modelo**: leer `0x03`/`buf[1]` en el canal de control y comprobar `0x55`; no confundir con el flujo de eventos (allí `buf[1]` es el subcomando y `buf[2]` la clase) [D].
11. **PID cableado**: la app oficial no enumera `fa55`; el usuario debe poder forzar el dispositivo o el configurador debe aceptar `fa55` [H/D].
12. **Permisos**: regla udev para `1d57:fa55/fa60/fa65`; el acceso a `hidraw` requiere grupo/ACL [D].
13. **BLE**: la app importa `BluetoothApis.dll` y tiene un combo BLE oculto; el X11 de este análisis es 2.4G/cable, pero el mismo firmware puede exponer GATT. No asumir que el protocolo BLE es igual al HID [H/X].
14. **Defaults inválidos en XML**: no copiarlos; hay que leer el estado real [H].
15. **`ms_4_lightpage.xml` es una trampa**: describe 12 modos y una paleta que el X11 no usa en esta versión [H].
16. **Localización**: los IDs `ms_lightmode*` son genéricos y compartidos; los `ms_4_lightmode*` (BLE) no tienen texto en `ES.xml` [H].
17. **Reset**: el reset por perfil está oculto; solo el reset global está visible. Implementar ambos con cuidado (no borrar perfiles sin confirmación) [H].
18. **Perfiles en el dispositivo**: no hay ficheros locales; el configurador debe leer/escribir el blob del ratón y ofrecer import/export como la app [D].

---

## 9. Evidencia concreta (índice de referencias)

### 9.1 Recursos

| Ruta | Líneas clave |
|---|---|
| `res/main.xml` | 234–235 (Include MS_4), 299–317 (nombres de modelo), 303 (`X11 Mouse`) |
| `res/MS/MS_4/ms_4_page.xml` | 13–29 (botones visibles), 31–81 (ocultos), 124 (batería), 178–190 (DPI), 250/261 (etapas 7/8 ocultas), 275/280 (apply/reset DPI), 289–304 (luz), 319/325 (brillo/respiración), 334–340 (polling), 342–376 (energía), 377/410 (LOD/motion sync ocultos) |
| `res/MS/MS_4/ms_4_menu.xml` | 9–74 (acciones) |
| `res/MS/MS_4/ms_4_macropage.xml` | 1–200 (gestor de macros) |
| `res/MS/MS_4/selectmacro.xml` | 1–57 (bucle/reproducción) |
| `res/MS/MS_4/profilename.xml` | 7 (`maxchar=30`) |
| `res/MS/MS_4/ms_4_lightpage.xml` | 1–141 (huérfano; 12 modos) |
| `res/lan/ES.xml` | 28 (Batería), 36–58 (secciones), 50–53 (polling), 220–231 (modos de luz) |

### 9.2 Binario (`AttackShark.exe`)

| VA | Contenido |
|---|---|
| `0x4137B0` | detección de modelo (`_hid_read`, `buf[0]=3`, `buf[1]=modelo`) |
| `0x413918` | tabla de modelos (`0x55 → 3`) |
| `0x41DE33–0x41DE68` | `Set_VIDPID` / `Open_DevMonitor(0x6A3,0x6A4)` / `Open_FeatureDevice` / flag `+0x400` |
| `0x49E3CB–0x49E474` | carga de `hiddriver_4.dll` y `GetProcAddress` |
| `0x410BF4–0x410C08` | dispatch del índice 3 (`0x6A1`) |
| `0x424740` | handler `0x6A3..0x6A7` |
| `0x421C20` | estado `0x7F00` + eventos `0x1000..0x8FFF` |
| `0x421E10` | decodificación de eventos (DPI, batería, etc.) |
| `0x422188–0x422229` | batería (`estado`, `porcentaje`) |
| `0x423690` | actualización de la barra de batería |
| `0x444E80` | despachador de escritura (feature vs hidapi) |
| `0x445610` | constructor de ajustes / `0x0C` / `0x05` / `0x06` |
| `0x4459D0` | `0x04/0x38` (DPI 8 etapas) |
| `0x446230` | `0x08/0x3B` (tabla de botones) |
| `0x445E42` | `0x09/0x6F` (macro) |
| `0x4479E6` | `0x04/0x0C` + handshake |
| `0x447880` | `GetFeature` / ACK |
| `0x447B06` | comprobación `respuesta[1] == 1` |

### 9.3 `hiddriver_4.dll`

| VA | Contenido |
|---|---|
| `0x10001A70` | bucle de monitor (`ReadFile`, `report[0]=3`, empaqueta bytes 1–4, `PostMessageA`) |
| `0x1000E2A8` | cadena `InputReportBuffer:%x, %x, %x, %x, %x` |
| `0x10002150` | `Open_DevMonitor(hwnd, msg, extra)` |
| `0x100023AA` / `0x100023B0` | thunks `GetFeature` / `SetFeature` |
| `0x1000E014` / `0x1000E018` | imports `HidD_GetFeature` / `HidD_SetFeature` |

---

## 10. Qué queda por confirmar (no implementar a ciegas)

1. **Fórmula DPI exacta** slider `1..320` ↔ `50..22000` (código en `0x4459D0–0x445DF0`; falta desensamblar la aritmética completa).
2. **Byte exacto de polling** dentro de `0x05`/`0x04/0x38`.
3. **Semántica byte a byte** de `0x05` (15 bytes) y de los nibbles de `0x04/0x38`.
4. **Formato exacto de los registros de 3 bytes** de `0x08/0x3B` (tabla en `0x4E736C`).
5. **Formato exacto de eventos de macro** (`0x09/0x6F`): marcas `0xF6`, delays y teclas.
6. **Layout completo del input report** en el canal de control (modelo vs eventos): confirmar si el X11 expone dos colecciones HID distintas y sus *report IDs*.
7. **BLE**: si el X11 por Bluetooth usa el mismo protocolo; la app tiene soporte GATT y un combo BLE oculto.
8. **Valores reales de fábrica** (DPI por etapa, polling, luz, tiempos): leerlos del dispositivo.
9. **Respuesta exacta de `0xA0`**: además de `respuesta[1]==1`, qué significan los demás bytes.
10. **`0x07`/`0x0A`**: no aparecen como cabeceras; confirmar que no existen en este firmware.

---

## 11. Conclusión

El X11 (MS_4) es un dispositivo **HID con transporte de feature reports** y un **canal de input reports** para modelo, eventos y batería. La app oficial es una UI DuiLib que delega el transporte en `hiddriver_4.dll` y construye los reportes en `AttackShark.exe`. Para un configurador Linux completo y seguro hay que:

1. Detectar `1d57:fa55` (cableado), `fa60` (receptor) y `fa65`, sin depender de la lista de la app Windows.
2. Leer el modelo por el canal de control (`0x03`/`byte1 == 0x55`) y separar el flujo de eventos (`0x03`, byte 2 = clase, bytes 3–4 = valor).
3. Implementar `SetFeature`/`GetFeature` sobre `hidraw` con los reportes `0x04`, `0x05`, `0x06`, `0x08`, `0x09`, `0x0C`, `0xA0`, respetando longitudes, checksums, chunking, delays y ACK.
4. Modelar 8 etapas DPI, 7 modos de luz, 4 pollings, 5 botones visibles, perfiles en dispositivo y macros.
5. Leer los valores reales del dispositivo antes de escribir; no confiar en los XML.

Con lo marcado como **[H]** se puede implementar la estructura y el framing. Lo marcado como **[D]/[X]** debe validarse contra el dispositivo antes de enviar comandos destructivos (reset, escritura de perfiles/macros).

---

*Fin del informe.*
