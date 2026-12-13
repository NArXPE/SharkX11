# Seguridad

## Versiones soportadas

La rama `main` y la última release `0.1.x` reciben correcciones de seguridad.
Si usas una copia modificada o un Flatpak antiguo, actualiza antes de reportar.

## Cómo reportar

No abras un issue público para un fallo de seguridad. Usa
[GitHub Security Advisories](https://github.com/carlos/SharkX11/security/advisories/new)
para enviar el reporte en privado.

Incluye, si puedes:

- versión de SharkX11 y método de instalación (Flatpak, portable o código);
- distribución, kernel y versión de Flatpak;
- modelo y transporte del ratón (receptor `1d57:fa60` o cable `1d57:fa55`);
- pasos para reproducirlo y el impacto que ves;
- una prueba de concepto mínima, sin datos personales.

Recibirás una confirmación cuando el reporte se pueda revisar. Si el fallo
afecta a la seguridad física del receptor o del ratón, dilo explícitamente.

## Alcance

Entran en el alcance:

- escrituras peligrosas o no verificadas en `/dev/hidraw`;
- bypass de las comprobaciones de modelo, ACK, clic izquierdo o informe `0x0B`;
- reglas udev demasiado amplias o permisos del Flatpak;
- ejecución de comandos, rutas o JSON manipulados por un tercero;
- exposición de datos locales en perfiles, backups, logs o diagnósticos.

Quedan fuera del alcance, salvo que permitan algo de lo anterior:

- fallos del firmware del ratón o del receptor;
- problemas de KDE, Wayland, Flatpak o del kernel que no dependan de SharkX11;
- ingeniería inversa del binario oficial de Windows;
- falta de soporte de Bluetooth, DFU u otros modelos, que es una limitación
  conocida y documentada.

## Buenas prácticas para usuarios

- Instala el Flatpak desde la release oficial y comprueba el `.sha256`.
- No ejecutes `0x0B`, `0x07`, `0x0A`, `0x0C` ni `0x10` con herramientas externas.
- Revisa los perfiles y backups antes de importarlos: son JSON editables.
- Mantén la regla udev con el prefijo `70-` y limita `uaccess` a los VID/PID
  documentados.
